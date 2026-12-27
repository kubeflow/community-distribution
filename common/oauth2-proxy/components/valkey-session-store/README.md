# Keep the OAuth2 Proxy sessions in Valkey

By default, OAuth2 Proxy keeps the whole session, including the Dex ID token and refresh token, in the encrypted browser cookie. This optional component keeps the sessions in [Valkey](https://valkey.io) instead. The cookie then only names the session and holds the key that decrypts it. It is not enabled by default, so the default installation does not change.

## What it changes

| | Cookie session store (default) | Valkey session store |
| --- | --- | --- |
| Session cookie | Holds the tokens, several kilobytes, split into numbered parts above 4 KB | Holds a ticket of a few hundred bytes |
| Refresh | Every request that arrives after the ID token expired refreshes on its own; Dex accepts the previous refresh token for 60 seconds | OAuth2 Proxy locks the session in Valkey, so one request refreshes it and the others use the result |
| A client that keeps the cookie from the login, such as `kfp.Client(cookies=...)` | Refused about one minute after the first refresh | Keeps working, because the refresh changes the session in Valkey, not the cookie |
| Sign-out (`/oauth2/sign_out`) | Clears the cookie in that browser only; a copy keeps working | Deletes the session, so every copy of the cookie is refused at once |
| Restart of all Valkey pods | Not applicable | Every user logs in again |

Sign-out deletes the session in OAuth2 Proxy, but it does not revoke the Dex refresh token. Nobody can use that token any more, because only the deleted session held it. Revoking it in Dex as well is the subject of [#3690](https://github.com/kubeflow/community-distribution/issues/3690).

## How it works

The component adds the StatefulSet `oauth2-proxy-valkey` in the `oauth2-proxy` namespace. Each of its three pods runs a Valkey server and a [Valkey Sentinel](https://valkey.io/topics/sentinel/). One server is the primary and the two others replicate it. Valkey keeps the sessions in memory only, without persistence: losing every pod means only that users log in again.

When the primary stops, the Sentinels agree that it is down after five seconds and promote a replica. OAuth2 Proxy asks the Sentinels for the primary and follows the new one. Sentinel needs a majority, two of the three pods, to fail over. That is why the component runs three pods: with two, a single remaining Sentinel could never fail over.

A Valkey server without persistence starts empty. If a recreated pod became the primary again, the replicas would copy its empty data set and every session would be lost. `valkey.sh` therefore asks the Sentinels of the other pods for the primary before it starts. While they still name the recreated pod, it waits for the failover, then joins the new primary as a replica. Only when no other Sentinel answers, after a new installation or when every pod was restarted, does the first pod start as the primary.

The pods meet the `restricted` Pod Security Standard, need no service account token and are spread over the nodes where possible. A PodDisruptionBudget lets a node drain evict only one of them at a time. Valkey may use 96 MB of memory; when that is full, it evicts the least recently used sessions, whose users then log in again.

The component patches the OAuth2 Proxy Deployment with these arguments, which take precedence over `oauth2_proxy.cfg`:

```text
--session-store-type=redis
--redis-use-sentinel=true
--redis-sentinel-master-name=kubeflow-sessions
--redis-sentinel-connection-urls=redis://oauth2-proxy-valkey-0.oauth2-proxy-valkey.oauth2-proxy.svc:26379,...
```

## Installation

Add the component to a kustomization that builds OAuth2 Proxy, such as `example/kustomization.yaml`:

```yaml
components:
- ../common/oauth2-proxy/components/valkey-session-store
```

Replace the example password in `kustomization.yaml` first. Valkey and Sentinel read it from the `oauth2-proxy-valkey` Secret and write it into their configuration, so use letters, digits and `._~+/=-` only, for example from `openssl rand -hex 32`.

Apply the component, wait for Valkey, then for OAuth2 Proxy, which reports ready only once it reaches Valkey:

```bash
kubectl -n oauth2-proxy rollout status statefulset/oauth2-proxy-valkey
kubectl -n oauth2-proxy rollout status deployment/oauth2-proxy
```

Existing cookie sessions are not moved: every user logs in again once. Removing the component later has the same effect.

With Helm, set `sessionStore.valkey.enabled=true` and `credentials.valkeyPassword` in the OAuth2 Proxy chart.

## Tests

`tests/oauth2_proxy_valkey_session_store_test.py` checks that the chart with `sessionStore.valkey.enabled` renders the same resources and OAuth2 Proxy arguments as this component. The [Dex and OAuth2 Proxy workflow](../../../../.github/workflows/dex_oauth2-proxy_test.yaml) applies the component and verifies with `tests/oauth2_proxy_valkey_session_store_failover_test.py` that the cookie only names the session in Valkey, that the cookie from the login keeps working after a refresh, that the session survives the deletion of the Valkey primary and that sign-out refuses a copy of the cookie.
