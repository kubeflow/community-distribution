#!/bin/bash
set -e

echo "Installing oauth2-proxy..."
cd common/
kustomize build oauth2-proxy/overlays/m2m-dex-and-kind/ | kubectl apply -f -

echo "Waiting for oauth2-proxy and cluster-jwks-proxy to become ready..."
# rollout status waits for the Deployment to create its pods and for them to be
# Ready. kubectl wait pod -l exits at once with "no matching resources found" when
# it runs before the ReplicaSet has created the pods.
kubectl -n oauth2-proxy rollout status deployment/oauth2-proxy --timeout=180s
kubectl -n istio-system rollout status deployment/cluster-jwks-proxy --timeout=180s
kubectl wait --for=condition=Ready pods --all --all-namespaces --timeout=180s '--field-selector=status.phase!=Succeeded'
