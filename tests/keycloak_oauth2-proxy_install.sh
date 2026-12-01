#!/bin/bash
set -euxo pipefail

echo "Installing oauth2-proxy connected directly to Keycloak ..."
kustomize build tests/keycloak/oauth2-proxy | kubectl apply -f -

kubectl -n oauth2-proxy rollout status deployment/oauth2-proxy --timeout=180s
kubectl -n istio-system rollout status deployment/cluster-jwks-proxy --timeout=180s
