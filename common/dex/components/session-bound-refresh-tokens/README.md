# Revoke the Dex refresh token at sign-out

By default, signing out of Kubeflow (`/oauth2/sign_out`) clears the OAuth2 Proxy cookie in that browser only. A copy of the cookie taken before sign-out keeps refreshing the session until the 168-hour absolute lifetime of the Dex refresh token; see "Session lifetime" in [the OAuth2 Proxy README](../../../oauth2-proxy/README.md).

This optional component makes sign-out revoke that refresh token. It is not enabled by default, because it depends on Dex sessions, which Dex v2.46.1 offers only behind the experimental `DEX_SESSIONS_ENABLED` feature flag, and because it changes how Dex refreshes sessions from upstream identity providers (see [Trade-offs](#trade-offs)).

## What it changes

| Resource | Change |
| --- | --- |
| Dex Deployment | Sets `DEX_SESSIONS_ENABLED=true`. |
| Dex ConfigMap | Adds a `sessions` block with `absoluteLifetime` and `validIfNotUsedFor` of 168 hours and `rememberMeCheckedByDefault: true`, and sets `refreshTokenLifetime: session` on the OAuth2 Proxy client. |
| OAuth2 Proxy Deployment | Adds `--prompt=` and `--approval-prompt=auto`. |
| Dashboard Deployment | Sets `LOGOUT_URL` to `/oauth2/sign_out?rd=%2Fdex%2Flogout`. |

With sessions enabled, Dex records every browser login as a session, kept in the `dex_session` cookie (path `/dex`). `refreshTokenLifetime: session` binds the refresh tokens of the OAuth2 Proxy client to that session: Dex deletes them when the session ends at `/dex/logout`, and refuses them afterwards.

The dashboard logout button then opens `/oauth2/sign_out`, which clears the OAuth2 Proxy cookie and redirects the browser to `/dex/logout`. The browser sends the `dex_session` cookie there, which tells Dex whose session to end. Dex asks the user to confirm, because OAuth2 Proxy cannot send an `id_token_hint`, and then shows its own "Logged Out" page. A request from OAuth2 Proxy itself, such as `backend_logout_url`, carries no `dex_session` cookie and therefore cannot end the session.

The session limits match the refresh token lifetime, because a refresh does not count as use of the Dex session: OAuth2 Proxy refreshes from the server, without the browser cookie. With the Dex default `validIfNotUsedFor: 1h`, every Kubeflow login would end after one hour.

`oauth2_proxy.cfg` sets `prompt = "none"`, so that Dex does not show its approval screen at every login. With sessions enabled, Dex answers `prompt=none` with `login_required` when the browser has no Dex session yet, so nobody could log in. The two OAuth2 Proxy arguments take precedence over the configuration file and send `approval_prompt=auto` instead, which Dex ignores.

## Installation

The component patches Dex, OAuth2 Proxy and the dashboard, so add it to a kustomization that builds all three, such as `example/kustomization.yaml`:

```yaml
components:
- ../common/dex/components/session-bound-refresh-tokens
```

The component replaces the whole Dex configuration, because the configuration is a single string in the `dex` ConfigMap. It contains the configuration of `common/dex/overlays/oauth2-proxy`; if you changed that configuration, for example to add a connector, apply the same change to `config-map.yaml` in this component.

Dex and OAuth2 Proxy read their configuration once at start. After you apply the component to a running installation, restart both: `kubectl -n auth rollout restart deployment/dex` and `kubectl -n oauth2-proxy rollout restart deployment/oauth2-proxy`. Sessions from before the change have no Dex session, so users must log in again before sign-out can revoke their refresh tokens.

With Helm, set `sessions.enabled=true` in the Dex chart, `session.dexSessionsEnabled=true` in the OAuth2 Proxy chart, and `centralDashboard.logoutUrl=/oauth2/sign_out?rd=%2Fdex%2Flogout` in the dashboard chart.

## Trade-offs

- With sessions enabled, Dex refreshes from the claims it stored at the last login instead of asking the connector. Static passwords are not affected. For an upstream identity provider such as Keycloak or Microsoft Entra ID, a group removed upstream stays in the token until the next login, up to 168 hours, instead of until the next hourly refresh.
- Dex can also end the session at the upstream identity provider, but it sends the provider back to `<issuer>/logout/callback`, and the issuer in this installation is the in-cluster address `http://dex.auth.svc.cluster.local:5556/dex`, which a browser cannot reach.
- Sign-out finds the session only through the `dex_session` cookie. `rememberMeCheckedByDefault: true` keeps that cookie for the session lifetime. A user who clears "Remember me" at the static password login and restarts the browser can no longer revoke the refresh token by signing out.
- Sign-out ends with the Dex "Logged Out" page instead of returning to Kubeflow, because Dex redirects after logout only with an `id_token_hint`.
- Refresh tokens of other clients, such as a `kubectl` OIDC login, are not bound to the browser session and are not revoked.

The [Dex and OAuth2 Proxy workflow](../../../../.github/workflows/dex_oauth2-proxy_test.yaml) applies this component and verifies with `tests/dex_sign_out_test.py` that a session cookie copied before sign-out is refused at its next refresh.
