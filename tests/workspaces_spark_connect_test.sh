#!/bin/bash
set -euxo pipefail

# The Kubeflow SDK is pinned in tests/requirements.txt (updated via Dependabot), so
# this test runs against a known-compatible release. Spark support in the SDK is new
# and its API is still settling, so an unpinned SDK release can break this test with
# no change in this repository.
on_failure() {
  echo "::error::Spark Connect from Workspace test failed. If this started without a" \
    "related change here, a new Kubeflow SDK release may have changed the Spark API." \
    "Please open an issue and assign @vikas-saxena02 for triage."
}
trap on_failure ERR

KF_PROFILE="kubeflow-user-example-com"

kubectl apply -f tests/workspacekind.spark.test.yaml
kubectl apply -f tests/workspace.spark.test.kubeflow-user-example-com.yaml
kubectl wait --for=jsonpath='{.status.state}'=Running \
  workspace/spark-test -n "${KF_PROFILE}" \
  --timeout=600s

WORKSPACE_POD="$(kubectl -n "${KF_PROFILE}" get pods \
  -l workspaces.kubeflow.org/workspace-name=spark-test \
  -o jsonpath='{.items[0].metadata.name}')"

# The Workspace ServiceAccount is granted kubeflow-spark-edit by the WorkspaceKind,
# so it can create SparkConnect resources. Assert that before running the session,
# so an RBAC regression fails here with a clear message rather than inside Spark.
WORKSPACE_SERVICE_ACCOUNT="$(kubectl -n "${KF_PROFILE}" get workspace spark-test \
  -o jsonpath='{.status.podTemplatePod.serviceAccountName}')"
kubectl auth can-i create sparkconnects \
  --as="system:serviceaccount:${KF_PROFILE}:${WORKSPACE_SERVICE_ACCOUNT}" \
  -n "${KF_PROFILE}" | grep -qx yes

# Install the Kubeflow SDK with its "spark" extra from tests/requirements.txt, rather
# than the older copy the Workspace image ships. The resolver reports protobuf conflicts
# against the pre-installed kfp packages; they do not affect Spark.
kubectl -n "${KF_PROFILE}" cp \
  ./tests/requirements.txt \
  "${WORKSPACE_POD}:/home/jovyan/requirements.txt"
kubectl -n "${KF_PROFILE}" exec "${WORKSPACE_POD}" -- \
  python -m pip install --quiet --upgrade -r /home/jovyan/requirements.txt

# Pin the Spark Connect client to the server version the SDK will provision. The spark
# extra and constants.DEFAULT_SPARK_VERSION can disagree -- in SDK 0.5.0 the extra pins
# pyspark-connect 4.2.0 while the constant is 4.0.4 -- so derive the client version from
# the constant rather than trusting the extra. If a future SDK changes either value, the
# test fails here, which is the right place to find out.
SPARK_VERSION="$(kubectl -n "${KF_PROFILE}" exec "${WORKSPACE_POD}" -- python -c \
  'from kubeflow.spark.backends.kubernetes import constants; print(constants.DEFAULT_SPARK_VERSION)')"
echo "SDK default Spark version: ${SPARK_VERSION}"

kubectl -n "${KF_PROFILE}" exec "${WORKSPACE_POD}" -- \
  python -m pip install --quiet "pyspark-connect==${SPARK_VERSION}"

kubectl -n "${KF_PROFILE}" cp \
  ./tests/spark_connect_session.py \
  "${WORKSPACE_POD}:/home/jovyan/spark_connect_session.py"

kubectl -n "${KF_PROFILE}" exec "${WORKSPACE_POD}" -- \
  env KF_PROFILE="${KF_PROFILE}" \
  python /home/jovyan/spark_connect_session.py
