#!/bin/bash
set -euxo pipefail

echo "Allowing Istio to return the refreshed OAuth2 Proxy session cookie ..."
kustomize build tests/keycloak/istio | kubectl apply -f -
kubectl -n istio-system rollout status deployment/istiod --timeout=180s

echo "Installing oauth2-proxy connected directly to Keycloak ..."
kustomize build tests/keycloak/oauth2-proxy | kubectl apply -f -

# rollout status waits for the Deployment to create its pods and for them to be
# Ready. kubectl wait pod -l exits at once with "no matching resources found" when
# it runs before the ReplicaSet has created the pods.
kubectl -n oauth2-proxy rollout status deployment/oauth2-proxy --timeout=180s
kubectl -n istio-system rollout status deployment/cluster-jwks-proxy --timeout=180s
