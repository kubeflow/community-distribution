#!/bin/bash
set -euxo pipefail

POD_NAME="${1:?A pod name is required}"
KF_PROFILE="${2:-kubeflow-user-example-com}"

kubectl -n "${KF_PROFILE}" exec "${POD_NAME}" -- \
  python -m pip install "kfp==2.18.2" "kfp-kubernetes==2.18.2"

kubectl -n "${KF_PROFILE}" cp \
  ./tests/pipeline_run_and_wait_kubeflow.py \
  "${POD_NAME}:/home/jovyan/pipeline_run_and_wait_kubeflow.py"

kubectl -n "${KF_PROFILE}" exec "${POD_NAME}" -- \
  env KF_PROFILE="${KF_PROFILE}" python /home/jovyan/pipeline_run_and_wait_kubeflow.py
