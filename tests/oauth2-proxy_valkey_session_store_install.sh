#!/bin/bash
set -euxo pipefail

echo "Installing the Valkey session store component ..."
kustomize build tests/oauth2-proxy-valkey-session-store | kubectl apply -f -
kubectl -n oauth2-proxy rollout status statefulset/oauth2-proxy-valkey --timeout=180s
# OAuth2 Proxy reports ready only once it reaches Valkey. The 30 second refresh of
# the session refresh test is kept for tests/oauth2_proxy_valkey_session_store_failover_test.py.
kubectl -n oauth2-proxy set env deployment/oauth2-proxy OAUTH2_PROXY_COOKIE_REFRESH=30s
kubectl -n oauth2-proxy rollout status deployment/oauth2-proxy --timeout=180s

# The ID tokens keep the one minute lifetime of the session refresh test, but the
# absolute lifetime returns to 168 hours, so that the login outlasts the test.
dex_configuration=$(kubectl -n auth get configmap dex -o jsonpath='{.data.config\.yaml}' \
  | sed 's/absoluteLifetime: "4m"/absoluteLifetime: "168h"/')
grep -q 'idTokens: "1m"' <<< "$dex_configuration"
grep -q 'absoluteLifetime: "168h"' <<< "$dex_configuration"
kubectl -n auth patch configmap dex --type merge \
  --patch "$(jq -n --arg configuration "$dex_configuration" '{data: {"config.yaml": $configuration}}')"
kubectl -n auth rollout restart deployment/dex
kubectl -n auth rollout status deployment/dex --timeout=180s
