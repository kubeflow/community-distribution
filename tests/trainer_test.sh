#!/bin/bash
set -euxo pipefail
KF_PROFILE=${1:-kubeflow-user-example-com}

kubectl get crd jobsets.jobset.x-k8s.io
kubectl get service jobset-webhook-service -n kubeflow-system
kubectl get mutatingwebhookconfiguration jobset-mutating-webhook-configuration
kubectl get validatingwebhookconfiguration jobset-validating-webhook-configuration

kubectl wait --for=condition=Available deployment/jobset-controller-manager -n kubeflow-system --timeout=120s
kubectl wait --for=condition=Ready pod -l control-plane=controller-manager -n kubeflow-system --timeout=60s

# Trainer 2.4 disables the status server by default. Trainer 2.5 enables it, so remove
# TrainJobStatus with that update. The training function in trainer_test.py reports to the status
# server. OptimizationJob is an alpha feature and disabled by default.
kubectl patch deployment kubeflow-trainer-controller-manager -n kubeflow-system --type=json \
    --patch='[{"op": "add", "path": "/spec/template/spec/containers/0/args/-", "value": "--feature-gates=TrainJobStatus=true,OptimizationJob=true"}]'
kubectl rollout status deployment/kubeflow-trainer-controller-manager -n kubeflow-system --timeout=120s

sleep 10
kubectl get endpoints jobset-webhook-service -n kubeflow-system

kubectl get deployment kubeflow-trainer-controller-manager -n kubeflow-system
kubectl get pods -n kubeflow-system -l app.kubernetes.io/name=trainer
kubectl get clustertrainingruntimes torch-distributed

# The Kubeflow SDK depends on kubeflow-trainer-api with a lower bound only, so the
# generated API package must be pinned to the Trainer version installed above.
pip install kubeflow kubeflow-trainer-api==2.4.0
python3 tests/trainer_test.py "$KF_PROFILE"

# The Trainer controller must reach the search algorithm pod in the profile namespace through Istio,
# and other service accounts must not. The probe runs in the kubeflow namespace, because the
# authorization policy of the profile admits every caller from the profile namespace.
kubectl run search-probe -n kubeflow --image=python:3.12-slim --restart=Never --overrides='{"spec": {
    "securityContext": {"runAsNonRoot": true, "runAsUser": 1000, "seccompProfile": {"type": "RuntimeDefault"}},
    "containers": [{"name": "search-probe", "image": "python:3.12-slim", "command": ["sleep", "600"],
        "securityContext": {"allowPrivilegeEscalation": false, "capabilities": {"drop": ["ALL"]}}}]}}'
OPTIMIZATION_JOB=""
trap 'kubectl delete pod/search-probe -n kubeflow --ignore-not-found --wait=false
    [ -z "$OPTIMIZATION_JOB" ] || kubectl delete "$OPTIMIZATION_JOB" -n "$KF_PROFILE" --ignore-not-found --wait=false' EXIT
kubectl wait --for=condition=Ready pod/search-probe -n kubeflow --timeout=180s

# A new OptimizationJob on every run, so that the Complete condition of an earlier run cannot pass.
OPTIMIZATION_JOB=$(sed "s/^  namespace: kubeflow-user-example-com$/  namespace: ${KF_PROFILE}/" tests/trainer_optimizationjob_test.yaml | kubectl create -f - -o name)
SEARCH_ALGORITHM="${OPTIMIZATION_JOB#*/}-search-algorithm"
timeout 120s bash -c "until kubectl get deployment/${SEARCH_ALGORITHM} -n ${KF_PROFILE}; do sleep 2; done"
kubectl wait --for=condition=Available "deployment/${SEARCH_ALGORITHM}" -n "$KF_PROFILE" --timeout=180s
RESPONSE=$(kubectl exec search-probe -n kubeflow -- python3 -c '
import sys, urllib.error, urllib.request
try:
    urllib.request.urlopen(sys.argv[1], timeout=10)
except urllib.error.HTTPError as error:
    print(error.code, error.read().decode())
' "http://${SEARCH_ALGORITHM}.${KF_PROFILE}.svc:6789")
[ "$RESPONSE" = "403 RBAC: access denied" ]

if ! kubectl wait --for=condition=Complete "$OPTIMIZATION_JOB" -n "$KF_PROFILE" --timeout=300s; then
    kubectl get "$OPTIMIZATION_JOB" -n "$KF_PROFILE" -o yaml
    kubectl get trainjobs,pods -n "$KF_PROFILE"
    kubectl logs deployment/kubeflow-trainer-controller-manager -n kubeflow-system -c manager --tail=50
    exit 1
fi
