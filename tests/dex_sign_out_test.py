#!/usr/bin/env python3
# Signs out of Kubeflow the way the dashboard logout button does and verifies
# that Dex revokes the refresh token: a copy of the session cookie taken before
# the sign-out is refused at its next refresh. A login that does not sign out is
# checked first and keeps refreshing, so the refusal comes from the sign-out.
# Setup: the step "Bind the Dex refresh tokens to the Dex session" in
# .github/workflows/dex_oauth2-proxy_test.yaml, which applies
# common/dex/components/session-bound-refresh-tokens.

import sys
import time
from urllib.parse import urljoin, urlsplit

import requests

from dex_login_test import DexSessionManager

KUBEFLOW_URL = "http://localhost:8080"
# cookie_name in common/oauth2-proxy/base/oauth2_proxy.cfg. OAuth2 Proxy splits a
# large session cookie into numbered parts with this prefix.
OAUTH2_PROXY_COOKIE_NAME = "oauth2_proxy_kubeflow"
# Dex keeps its browser session in this cookie, with the path /dex.
DEX_SESSION_COOKIE_NAME = "dex_session"
DEX_USERNAME = "user@example.com"
DEX_PASSWORD = "12341234"
# expiry.idTokens, shortened from one hour by the workflow step. When a refresh
# fails, OAuth2 Proxy keeps the session until the ID token expires.
ID_TOKEN_LIFETIME_SECONDS = 60
TIMEOUT = 15
# The dashboard answers with the user Istio took from the ID token, and with the
# logout address its logout button opens.
DASHBOARD_ENVIRONMENT_PATH = "/api/workgroup/env-info"


def cookie_header(cookies):
    return "; ".join(f"{name}={value}" for name, value in sorted(cookies.items()))


def login():
    """All cookies of a new login, by name."""
    cookies = DexSessionManager(
        endpoint_url=KUBEFLOW_URL,
        dex_username=DEX_USERNAME,
        dex_password=DEX_PASSWORD,
    ).get_session_cookies()
    cookies = dict(part.split("=", 1) for part in cookies.split("; ") if part)
    if not any(name.startswith(OAUTH2_PROXY_COOKIE_NAME) for name in cookies):
        raise RuntimeError(f"no {OAUTH2_PROXY_COOKIE_NAME} cookie after the login")
    if DEX_SESSION_COOKIE_NAME not in cookies:
        raise RuntimeError(
            f"no {DEX_SESSION_COOKIE_NAME} cookie after the login; "
            "are Dex sessions enabled?"
        )
    print("Logged in through OAuth2 Proxy and Dex, with a Dex session")
    return cookies


def oauth2_proxy_cookie(cookies):
    return {
        name: value
        for name, value in cookies.items()
        if name.startswith(OAUTH2_PROXY_COOKIE_NAME)
    }


def dashboard_environment(cookies):
    """Status and body of the dashboard environment. The cookie is sent as a
    header, because the cookie jar does not match a cookie without a dot in its
    domain against localhost."""
    response = requests.get(
        KUBEFLOW_URL + DASHBOARD_ENVIRONMENT_PATH,
        headers={"Cookie": cookie_header(oauth2_proxy_cookie(cookies))},
        allow_redirects=False,
        timeout=TIMEOUT,
    )
    body = response.json() if response.status_code == 200 else None
    return response.status_code, body


def check_dashboard_user(cookies):
    status, body = dashboard_environment(cookies)
    user = body.get("user") if body else None
    if status != 200 or user != DEX_USERNAME:
        raise RuntimeError(f"dashboard: {status} {user}")
    return body


def wait_for_refresh():
    print(f"Waiting {ID_TOKEN_LIFETIME_SECONDS + 30}s for the ID token to expire ...")
    time.sleep(ID_TOKEN_LIFETIME_SECONDS + 30)


def sign_out(cookies, logout_url):
    """Follows the logout address like a browser: each request carries only the
    cookies whose path matches it, so the Dex session cookie reaches /dex only."""
    response = requests.get(
        urljoin(KUBEFLOW_URL, logout_url),
        headers={"Cookie": cookie_header(oauth2_proxy_cookie(cookies))},
        allow_redirects=False,
        timeout=TIMEOUT,
    )
    location = response.headers.get("Location", "")
    if response.status_code != 302 or urlsplit(location).path != "/dex/logout":
        raise RuntimeError(
            f"OAuth2 Proxy sign-out: {response.status_code}, Location {location!r}; "
            "expected a redirect to /dex/logout"
        )
    print(f"OAuth2 Proxy cleared its cookie and redirected to {location}")

    dex_logout_url = urljoin(KUBEFLOW_URL, location)
    dex_cookie = {DEX_SESSION_COOKIE_NAME: cookies[DEX_SESSION_COOKIE_NAME]}
    # Without id_token_hint Dex asks the user to confirm on GET ...
    response = requests.get(
        dex_logout_url,
        headers={"Cookie": cookie_header(dex_cookie)},
        allow_redirects=False,
        timeout=TIMEOUT,
    )
    if response.status_code != 200 or "Do you want to log out?" not in response.text:
        raise RuntimeError(
            f"Dex logout did not ask for confirmation: {response.status_code}"
        )
    # ... and the confirmation form posts back to the same address.
    response = requests.post(
        dex_logout_url,
        headers={"Cookie": cookie_header(dex_cookie)},
        allow_redirects=False,
        timeout=TIMEOUT,
    )
    if response.status_code != 200 or "successfully logged out" not in response.text:
        raise RuntimeError(
            f"Dex did not end the session: {response.status_code}; "
            "a 'No active session found' page means the dex_session cookie did "
            "not identify a session"
        )
    print("Dex ended the session")


def main():
    # Dex keeps one refresh token per user and client, so a second login of the
    # same user replaces the token of the first. The two logins therefore run
    # one after the other.
    cookies = login()
    check_dashboard_user(cookies)
    wait_for_refresh()
    check_dashboard_user(cookies)
    print("Without a sign-out the session is refreshed past the ID token lifetime")

    cookies = login()
    environment = check_dashboard_user(cookies)
    logout_url = environment["platform"]["logoutUrl"]
    print(f"The dashboard logout button opens {logout_url}")
    sign_out(cookies, logout_url)

    # A copy of the OAuth2 Proxy cookie from before the sign-out still holds the
    # ID token, which stays valid until it expires; after that OAuth2 Proxy must
    # refresh, and Dex has revoked the refresh token.
    wait_for_refresh()
    status, _ = dashboard_environment(cookies)
    if status != 401:
        raise RuntimeError(
            f"the copied session cookie was still refreshed after sign-out: {status}"
        )
    print("The session cookie copied before sign-out is refused at its next refresh")


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(f"Dex sign-out test failed: {error}", file=sys.stderr)
        sys.exit(1)
