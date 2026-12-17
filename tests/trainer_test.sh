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

# The Trainer controller must reach the search algorithm pod in the profile namespace through Istio.
sed "s/^  namespace: kubeflow-user-example-com$/  namespace: ${KF_PROFILE}/" tests/trainer_optimizationjob_test.yaml | kubectl apply -f -
if ! kubectl wait --for=condition=Complete optimizationjob/search -n "$KF_PROFILE" --timeout=300s; then
    kubectl get optimizationjob/search -n "$KF_PROFILE" -o yaml
    kubectl get trainjobs,pods -n "$KF_PROFILE"
    kubectl logs deployment/kubeflow-trainer-controller-manager -n kubeflow-system -c manager --tail=50
    exit 1
fi
