#!/bin/bash
set -euxo pipefail

echo "Installing the session-bound refresh tokens component ..."
kustomize build tests/dex-session-bound-refresh-tokens | kubectl apply -f -

# The component replaces the whole Dex configuration, so the one minute ID token
# lifetime of the session refresh test is set again, for tests/dex_sign_out_test.py.
dex_configuration=$(kubectl -n auth get configmap dex -o jsonpath='{.data.config\.yaml}' \
  | sed 's/idTokens: "1h"/idTokens: "1m"/')
grep -q 'idTokens: "1m"' <<< "$dex_configuration"
grep -q 'refreshTokenLifetime: session' <<< "$dex_configuration"
kubectl -n auth patch configmap dex --type merge \
  --patch "$(jq -n --arg configuration "$dex_configuration" '{data: {"config.yaml": $configuration}}')"

# Dex and OAuth2 Proxy read their configuration once at start.
kubectl -n auth rollout restart deployment/dex
kubectl -n auth rollout status deployment/dex --timeout=180s
kubectl -n oauth2-proxy set env deployment/oauth2-proxy OAUTH2_PROXY_COOKIE_REFRESH=30s
kubectl -n oauth2-proxy rollout status deployment/oauth2-proxy --timeout=180s
kubectl -n kubeflow rollout status deployment/dashboard --timeout=180s
