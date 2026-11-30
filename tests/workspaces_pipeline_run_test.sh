#!/bin/bash
set -euxo pipefail

KF_PROFILE=${1:-kubeflow-user-example-com}

kubectl apply -f tests/workspacekind.test.yaml
kubectl apply -f tests/workspace.test.kubeflow-user-example-com.yaml
kubectl wait --for=jsonpath='{.status.state}'=Running \
  workspace/test -n "${KF_PROFILE}" \
  --timeout=600s

WORKSPACE_POD="$(kubectl -n "${KF_PROFILE}" get pods \
  -l workspaces.kubeflow.org/workspace-name=test \
  -o jsonpath='{.items[0].metadata.name}')"

./tests/pipeline_run_and_wait_kubeflow.sh "${WORKSPACE_POD}" "${KF_PROFILE}"
