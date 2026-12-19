#!/usr/bin/env python3
# Logs in to Kubeflow through OAuth2 Proxy and Dex with the Valkey session store
# and verifies that the session cookie only names the session kept in Valkey,
# that the cookie from the login keeps working after OAuth2 Proxy refreshed the
# session, that the session survives the deletion of the Valkey primary, and
# that signing out deletes the session, so that a copy of the cookie is refused.
# Setup: the step "Keep the sessions in Valkey" in
# .github/workflows/dex_oauth2-proxy_test.yaml

import subprocess
import sys
import time

import requests

from dex_session_refresh_test import (
    COOKIE_NAME,
    DEX_USERNAME,
    ID_TOKEN_LIFETIME_SECONDS,
    KUBEFLOW_URL,
    REFRESH_TOKEN_REUSE_SECONDS,
    TIMEOUT,
    cookie_header,
    dashboard_user,
    login,
)

NAMESPACE = "oauth2-proxy"
STATEFULSET = "oauth2-proxy-valkey"
REPLICAS = 3
# sentinel monitor in common/oauth2-proxy/components/valkey-session-store/valkey.sh
MASTER_NAME = "kubeflow-sessions"
# A session cookie holds the ID, refresh and access tokens; a ticket cookie for
# the Valkey session store holds only the session key and its encryption secret.
MAXIMUM_TICKET_COOKIE_LENGTH = 512
# The Sentinels fail over about ten seconds after the primary stopped. OAuth2
# Proxy answers 401 to the API requests it cannot authenticate meanwhile.
FAILOVER_SECONDS = 90
KUBECTL_TIMEOUT_SECONDS = 120


def kubectl(*arguments):
    return subprocess.run(
        ["kubectl", "--namespace", NAMESPACE, *arguments],
        check=True,
        capture_output=True,
        text=True,
        timeout=KUBECTL_TIMEOUT_SECONDS,
    ).stdout.strip()


def valkey_command_line(pod, container, port, *arguments):
    """Runs valkey-cli in a Valkey pod, with the password from its environment."""
    return kubectl(
        "exec",
        pod,
        "--container",
        container,
        "--",
        "sh",
        "-c",
        f'valkey-cli -p {port} --no-auth-warning -a "$VALKEY_PASSWORD" "$@"',
        "valkey-cli",
        *arguments,
    )


def primary(excluded_pod=None):
    """The pod the Sentinels name as the primary, asked in turn until one answers."""
    for ordinal in range(REPLICAS):
        pod = f"{STATEFULSET}-{ordinal}"
        if pod == excluded_pod:
            continue
        try:
            address = valkey_command_line(
                pod,
                "sentinel",
                26379,
                "sentinel",
                "get-master-addr-by-name",
                MASTER_NAME,
            )
        except subprocess.SubprocessError:
            continue
        if address:
            return address.splitlines()[0].split(".", 1)[0]
    raise RuntimeError("no Sentinel names a primary")


def session_keys(pod):
    keys = valkey_command_line(
        pod, "valkey", 6379, "--scan", "--pattern", f"{COOKIE_NAME}-*"
    )
    return set(keys.splitlines())


def check_dashboard_user(session_cookie, moment):
    status, user, _ = dashboard_user(session_cookie)
    if status != 200 or user != DEX_USERNAME:
        raise RuntimeError(f"dashboard {moment}: {status} {user}")


def check_session_in_valkey():
    keys_before_login = session_keys(primary())
    session_cookie = login()
    check_dashboard_user(session_cookie, "after the login")
    if list(session_cookie) != [COOKIE_NAME]:
        raise RuntimeError(f"the session cookie was split: {sorted(session_cookie)}")
    length = len(session_cookie[COOKIE_NAME])
    if length > MAXIMUM_TICKET_COOKIE_LENGTH:
        raise RuntimeError(f"the session cookie holds the tokens: {length} bytes")
    new_keys = session_keys(primary()) - keys_before_login
    if len(new_keys) != 1:
        raise RuntimeError(f"expected one new session in Valkey, found {new_keys}")
    print(f"The {length} byte session cookie names the session {new_keys.pop()}")
    return session_cookie


def check_refresh_keeps_the_cookie(session_cookie):
    # The first request after the ID token expired makes OAuth2 Proxy refresh
    # the session in Valkey. With the cookie session store, the cookie from the
    # login would be refused once its refresh token left the reuse interval.
    print(f"Waiting {ID_TOKEN_LIFETIME_SECONDS + 30}s for the ID token to expire ...")
    time.sleep(ID_TOKEN_LIFETIME_SECONDS + 30)
    check_dashboard_user(session_cookie, "after the ID token expired")
    print(f"Waiting {REFRESH_TOKEN_REUSE_SECONDS + 5}s for the reuse interval ...")
    time.sleep(REFRESH_TOKEN_REUSE_SECONDS + 5)
    check_dashboard_user(session_cookie, "after the reuse interval")
    print("The cookie from the login keeps working after the session was refreshed")


def check_failover(session_cookie):
    deleted_pod = primary()
    print(f"Deleting the Valkey primary {deleted_pod} ...")
    kubectl("delete", "pod", deleted_pod, "--wait=false")
    deadline = time.monotonic() + FAILOVER_SECONDS
    failed_requests = 0
    while True:
        new_primary = primary(excluded_pod=deleted_pod)
        status, user, _ = dashboard_user(session_cookie)
        if new_primary != deleted_pod and status == 200 and user == DEX_USERNAME:
            break
        failed_requests += status != 200
        if time.monotonic() > deadline:
            raise RuntimeError(
                f"the session did not return within {FAILOVER_SECONDS}s: "
                f"primary {new_primary}, dashboard {status} {user}"
            )
        time.sleep(2)
    print(
        f"{new_primary} is the primary and keeps the session; "
        f"{failed_requests} requests failed during the failover"
    )

    kubectl(
        "rollout",
        "status",
        f"statefulset/{STATEFULSET}",
        f"--timeout={KUBECTL_TIMEOUT_SECONDS}s",
    )
    role = valkey_command_line(deleted_pod, "valkey", 6379, "role").splitlines()
    if role[:2] != ["slave", f"{new_primary}.{STATEFULSET}.{NAMESPACE}.svc"]:
        raise RuntimeError(f"{deleted_pod} did not rejoin as a replica: {role}")
    print(f"The recreated {deleted_pod} replicates {new_primary}")
    check_dashboard_user(session_cookie, "after the recreated pod rejoined")


def check_sign_out(session_cookie):
    copied_cookie = dict(session_cookie)
    keys_before_sign_out = session_keys(primary())
    response = requests.get(
        KUBEFLOW_URL + "/oauth2/sign_out",
        headers={"Cookie": cookie_header(session_cookie)},
        allow_redirects=False,
        timeout=TIMEOUT,
    )
    if response.status_code != 302:
        raise RuntimeError(f"sign-out: {response.status_code}")
    deleted_keys = keys_before_sign_out - session_keys(primary())
    if len(deleted_keys) != 1:
        raise RuntimeError(f"sign-out deleted {deleted_keys} from Valkey")
    status, user, _ = dashboard_user(copied_cookie)
    if status != 401:
        raise RuntimeError(
            f"a copy of the cookie still opens the dashboard: {status} {user}"
        )
    print("Sign-out deleted the session, and a copy of the cookie is refused")


def main():
    session_cookie = check_session_in_valkey()
    check_refresh_keeps_the_cookie(session_cookie)
    check_failover(session_cookie)
    check_sign_out(session_cookie)


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(f"Valkey session store test failed: {error}", file=sys.stderr)
        sys.exit(1)
