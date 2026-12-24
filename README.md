# Kubeflow Community Distribution

![build checks status](https://github.com/kubeflow/community-distribution/actions/workflows/full_kubeflow_integration_test.yaml/badge.svg?branch=master)
[![OpenSSF Best Practices](https://www.bestpractices.dev/projects/9940/badge)](https://www.bestpractices.dev/projects/9940)

This repository helps you install the Kubeflow Platform on popular Kubernetes clusters such as KinD, Minikube, Rancher, EKS, AKS, and GKE. The manifests include all Kubeflow components (Pipelines, KServe, etc.), the **Kubeflow Central Dashboard**, and other applications that comprise the **Kubeflow Platform**. The platform is used and adapted around the world by small and large enterprises with strict legal, security, and multi-tenancy requirements for machine learning platforms. It also helps academic users explore the end-to-end capabilities of the Kubeflow Platform and contribute to it.

For a stable and conservative experience, we recommend using the [latest stable release](https://github.com/kubeflow/community-distribution/releases). However, please consult the more up-to-date documentation in the master branch.
You can also install the master branch of [`kubeflow/community-distribution`](https://github.com/kubeflow/community-distribution) by following the instructions [here](https://github.com/kubeflow/community-distribution?tab=readme-ov-file#installation) and providing us with feedback. Our continuous integration workflow runs end-to-end installation and tests on pull requests and pushes to the `master` branch in the upstream `kubeflow/community-distribution` repository; see the [full Kubeflow integration test workflow](https://github.com/kubeflow/community-distribution/actions/workflows/full_kubeflow_integration_test.yaml) for details.

We plan to publish two releases per year, for example 26.03 and 26.10, before the corresponding KubeCon events in Europe and North America.

As a community, we make a best effort to support each release for six months. There is [commercial support](https://www.kubeflow.org/docs/started/support/#support-from-commercial-providers-in-the-kubeflow-ecosystem) available if needed.

## Table of Contents

<!-- toc -->

- [Overview of the Kubeflow Platform](#overview-of-the-kubeflow-platform)
- [Kubeflow Component Versions](#kubeflow-component-versions)
- [Installation](#installation)
  - [Security Considerations](#security-considerations)
  - [Prerequisites](#prerequisites)
  - [Install with a Single Command](#install-with-a-single-command)
  - [Install Individual Components](#install-individual-components)
  - [Connect to Your Kubeflow Cluster](#connect-to-your-kubeflow-cluster)
  - [Change Default User Name](#change-default-user-name)
  - [Change Default User Password](#change-default-user-password)
- [Upgrading and Extending](#upgrading-and-extending)
  - [Version-Specific Upgrade Notes](#version-specific-upgrade-notes)
- [Release Process](#release-process)
    - [Security](#security)
- [Pre-commit Hooks](#pre-commit-hooks)
- [Architecture](#architecture)
- [Frequently Asked Questions](#frequently-asked-questions)

<!-- tocstop -->

## Overview of the Kubeflow Platform

- This repository is owned by the [Community Distribution Maintainers](https://github.com/kubeflow/community/blob/master/committee-distribution/charter.md).
- You can join the CNCF Slack and access our meetings at the [Kubeflow Community](https://www.kubeflow.org/docs/about/community/) website.
- Our channel on the CNCF Slack is [**#kubeflow-community-distribution**](https://cloud-native.slack.com/archives/C073W572LA2).
- You can also find our [biweekly meetings](https://zoom-lfx.platform.linuxfoundation.org/meeting/92113176338?password=883a2c39-41a9-4395-b9f2-d2bd73e8c39e), including the commentable [Agenda](https://docs.google.com/document/d/1OUWifNf7hZ_QH3m1J3zjSUUk11yKUZnvom1BS2KxrUQ/edit?usp=sharing).
- If you want to contribute, please take a look at the [CONTRIBUTING.md](CONTRIBUTING.md).

The Kubeflow Platform/Manifests repository organizes installation manifests into three main directories:

| Directory | Purpose |
| - | - |
| `applications` | Kubeflow's official components, maintained by the respective Kubeflow WGs |
| `common` | Common services, maintained by the Manifests WG |
| `experimental` | Third-party integrations and platform experiments (e.g., Ray or security improvements) |

All components are deployable with `kustomize`. In addition, experimental Helm charts for selected components are available under [`experimental/helm/`](experimental/helm/). You can choose to deploy the entire Kubeflow platform or individual components.

## Kubeflow Component Versions

### Kubeflow Version: Master

This repository periodically synchronizes all official Kubeflow components from the respective upstream repositories. The following matrix shows the Git revision included for each component and its approximate resource requirements. CPU and memory figures are the maximum of actual usage and configured requests; storage figures reflect PVC requirements:

| Component | Local Manifests Path | Upstream Revision | CPU (millicores) | Memory (Mi) | PVC Storage (GB) |
| - | - | - | - | - | - |
| Trainer | applications/trainer/upstream | [v2.4.0](https://github.com/kubeflow/trainer/tree/v2.4.0/manifests) | 8m | 143Mi | 0GB |
| Kubeflow Notebooks | applications/notebooks-v1/upstream/ | [v1.11.1](https://github.com/kubeflow/notebooks/tree/v1.11.1/) | 43m | 806Mi | 0GB |
| Kubeflow Dashboard | applications/dashboard/upstream/ | [v2.0.1](https://github.com/kubeflow/dashboard/tree/v2.0.1/) | 10m | 302Mi | 0GB |
| Katib | applications/katib/upstream | [v0.19.0](https://github.com/kubeflow/katib/tree/v0.19.0/manifests/v1beta1) | 13m | 476Mi | 10GB |
| KServe UI | applications/kserve/kserve-ui | [v1.1.1](https://github.com/kserve/models-web-app/tree/v1.1.1/manifests/kustomize) | 6m | 259Mi | 0GB |
| KServe | applications/kserve/kserve | [v0.21.0](https://github.com/kserve/kserve/tree/v0.21.0) | 600m | 1200Mi | 0GB |
| Kubeflow Pipelines | applications/pipeline/upstream | [2.18.3](https://github.com/kubeflow/pipelines/tree/2.18.3/manifests/kustomize) | 970m | 3552Mi | 35GB |
| Kubeflow Hub | applications/hub/upstream | [v0.3.18](https://github.com/kubeflow/hub/tree/v0.3.18/manifests/kustomize) | 510m | 2112Mi | 20GB |
| Spark Operator | applications/spark/spark-operator | [2.6.1](https://github.com/kubeflow/spark-operator/tree/v2.6.1) | 9m | 41Mi | 0GB |
| Istio | common/istio | [1.32.1](https://github.com/istio/istio/releases/tag/1.32.1) | 750m | 2364Mi | 0GB |
| Knative | common/knative/knative-serving <br /> common/knative/knative-eventing | [v1.24.1](https://github.com/knative/serving/releases/tag/knative-v1.24.1) <br /> [v1.24.1](https://github.com/knative/eventing/releases/tag/knative-v1.24.1) | 1450m | 1038Mi | 0GB |
| Cert Manager | common/cert-manager | [1.21.3](https://github.com/cert-manager/cert-manager/releases/tag/v1.21.3) | 3m | 128Mi | 0GB |
| Dex | common/dex | [2.46.1](https://github.com/dexidp/dex/releases/tag/v2.46.1) | 3m | 27Mi | 0GB |
| OAuth2-Proxy | common/oauth2-proxy | [7.15.6](https://github.com/oauth2-proxy/oauth2-proxy/releases/tag/v7.15.6) | 3m | 27Mi | 0GB |
| **Total** | | | **4377m** | **12316Mi** | **65GB** |


## Installation

This section covers the installation from scratch. For the in-place upgrade guide, please jump to the [Upgrading and Extending](#upgrading-and-extending) section.

Although our master branch has extended automated tests and is very stable with trunk-based development, please consider using a stable [release tag/branch](https://github.com/kubeflow/community-distribution/releases) for a more conservative experience.

We provide two options for installing the official Kubeflow components and common services with Kustomize. The aim is to simplify installation and help users build Kubeflow distributions by adapting the manifests:

1. Single-command installation of all components under `applications` and `common`
2. Multi-command, individual component installation for `applications` and `common`

The `example` directory contains the Kustomize configuration used by the single-command installation.

### Security Considerations

:warning: For any production Kubeflow deployment, you must take additional steps to ensure a secure setup of your Kubeflow environment. The following list highlights important security measures, but it may not be exhaustive:

- The setup comes with a default email (`user@example.com`) and password (`12341234`). You should change the default password by following [the relevant section](#change-default-user-password).
- Change `OIDC_CLIENT_SECRET` in [Dex](common/dex/base/secret_params.env), set the matching `client-secret` in [OAuth2 Proxy](common/oauth2-proxy/base/kustomization.yaml), and replace the OAuth2 Proxy [`cookie-secret`](common/oauth2-proxy/base/kustomization.yaml).
- Support for [Pod Security Admission is enabled](https://kubernetes.io/docs/concepts/security/pod-security-admission/), so that the Pod Security Standards
 will be enforced [in the user's profile and workloads](applications/dashboard/upstream/profile-controller/overlays/kubeflow-pss/namespace-labels-kubeflow-pss.yaml). This helps prevent container breakouts and cluster privilege escalation.
- Network Policies are included. Ensure that the cluster uses a [network plugin that enforces them](https://kubernetes.io/docs/concepts/services-networking/network-policies/#prerequisites), and verify their enforcement. Without enforcement, users may bypass security controls by communicating with central services.
- Secure the Kubeflow Gateway: Enable HTTPS, make port 80 redirect to HTTPS, and enable `FORCE_HTTPS` in the file [`common/oauth2-proxy/base/kustomization.yaml`](common/oauth2-proxy/base/kustomization.yaml) as described in [`common/oauth2-proxy/components/README.md`](common/oauth2-proxy/components/README.md#using-https).
- Configure [the secure Notebook setup](proposals/20260705-secure-notebook-setup.md). This hosts notebooks on a different subdomain, which helps prevent session hijacking through a malicious notebook.
  - If you do not use ``oauth2-proxy`` for authentication or Istio in ambient mode (since the ``EnvoyFilter`` is not supported there), ensure that you filter all authentication cookies from requests sent to Notebooks (take a look at [``envoy-filter-gateway.yaml``](common/istio/istio-install/overlays/oauth2-proxy/envoy-filter-gateway.yaml) for details).
- Ensure that you [have hardened your Kubernetes cluster](https://kubernetes.io/docs/concepts/security/security-checklist/).
- Ensure you have a proper upgrade/patch management process in place to apply security fixes to images and deployments (or _manifests_) in a timely manner.

Depending on your environment, threat model, and compliance requirements, additional hardening steps may be necessary.

### Prerequisites

- For the specific Kubernetes version per release, consult the [release notes](https://github.com/kubeflow/community-distribution/releases).
- The KinD script below installs the Kubernetes, Kustomize, and kubectl versions tested in continuous integration.
- We use KinD by default but also support Minikube, Rancher, EKS, AKS, and GKE. GKE may require the adjustments documented here; OpenShift is also an option.

### ARM64 / aarch64 note

Kubeflow on ARM64/aarch64 may not be fully supported yet because some OCI images might not be available for `linux/arm64`.
If you hit image pull errors such as “no matching manifest for linux/arm64”, please track/report details in kubeflow/community-distribution#2745 and take a look at the [Google Summer of Code project for Kubeflow on ARM64](https://www.kubeflow.org/events/upcoming-events/gsoc-2026/#project--end-to-end-arm64-support--validation-on-kubeflow).

---
**NOTE**

`kubectl apply` commands may fail on the first try. This is inherent in how Kubernetes and `kubectl` work (e.g., CR must be created after CRD becomes ready). The solution is to simply re-run the command until it succeeds. For the single-line command, we have included a bash one-liner to retry the command.

---

### Install with a Single Command

#### Prerequisites
- 16+ GB of RAM recommended.
- 8 CPU cores recommended.
- You can exclude components from the `example/kustomization.yaml` to fit Kubeflow into 4-8 GB of memory and 2-4 CPU cores.
- `kind`, `kubectl` and `kustomize` from `./tests/install_KinD_create_KinD_cluster_install_kustomize.sh`
- `podman` (better) or `docker` to run the OCI images for the Kind cluster.
- Linux kernel subsystem changes to support many pods:
    - `sudo sysctl fs.inotify.max_user_instances=2280`
    - `sudo sysctl fs.inotify.max_user_watches=1255360`

#### Create Kind Cluster
```sh
./tests/install_KinD_create_KinD_cluster_install_kustomize.sh
```

#### Save Kubeconfig
```sh
kind get kubeconfig --name kubeflow > /tmp/kubeflow-config
export KUBECONFIG=/tmp/kubeflow-config
```

#### Optionally create a Secret based on existing credentials if you run into Docker Hub pull limits
```sh
docker login
kubectl create secret generic regcred \
    --from-file=.dockerconfigjson=$HOME/.docker/config.json \
    --type=kubernetes.io/dockerconfigjson
```

You can install all Kubeflow official components (residing under `applications`) and all common services (residing under `common`) using the following command:

```sh
while ! kustomize build example | kubectl apply --server-side --force-conflicts -f -; do echo "Retrying to apply resources"; sleep 20; done
```

Once everything is installed successfully, you can access the Kubeflow Central Dashboard [by logging in to your cluster](#connect-to-your-kubeflow-cluster).

Congratulations! You can now start experimenting and running your end-to-end ML workflows with Kubeflow.

### Install Individual Components

In this section, we will install each Kubeflow official component (under `applications`) and each common service (under `common`) separately, using just `kubectl` and `kustomize`. This can help you a lot when debugging your installation or if you are encountering installation problems.

Executing all the following commands produces the same result as the single-command installation above. The purpose of this section is to:

- Provide a description of each component and insight on how it gets installed.
- Enable the user or distribution owner to pick and choose only the components he needs.

> **Note:** Many component installation steps below reference scripts from the [`tests/`](tests/) directory. These scripts are the same ones used by our [CI/CD integration test workflow](https://github.com/kubeflow/community-distribution/blob/master/.github/workflows/full_kubeflow_integration_test.yaml), which ensures the documentation is continuously verified. The scripts also provide better error messages and include sanity checks.

#### Kubeflow Namespace

Create the namespaces where the Kubeflow components will reside. We are in the transition from `kubeflow` to `kubeflow-system`.

Install the Kubeflow namespace:

```sh
kustomize build common/kubeflow-namespace/base | kubectl apply -f -
```

#### Cert-manager

Cert-manager is used by many Kubeflow components to provide certificates for admission webhooks.

```sh
./tests/cert_manager_install.sh
```

#### Istio

Istio is used by most Kubeflow components to secure their traffic, enforce network authorization, and implement routing policies. This installation uses Istio CNI, which eliminates the need for privileged init containers and improves compatibility with Pod Security Standards. If you use Cilium CNI on your cluster, you must configure it properly for Istio as shown [here](https://docs.cilium.io/en/latest/network/servicemesh/istio/); otherwise, you will encounter RBAC access denied on the central dashboard.

Install Istio:

```sh
./tests/istio-cni_install.sh
```

For Google Kubernetes Engine (GKE), use the GKE-specific overlay instead:
```sh
kustomize build common/istio/istio-install/overlays/gke | kubectl apply -f -
```

#### Oauth2-proxy

The oauth2-proxy extends your Istio Ingress-Gateway capabilities to function as an OIDC client. It supports user sessions as well as proper token-based machine-to-machine authentication. Authorization which is completely different from authentication is handled via Kubernetes RBAC and Istio authorizationpolicies.

```sh
echo "Installing oauth2-proxy..."

# Only uncomment ONE of the following overlays, as they are mutually exclusive.
# See `common/oauth2-proxy/overlays/` for more options.

# OPTION 1: works on most clusters, does NOT allow K8s service account
#           tokens to be used from outside the cluster via the Istio ingress-gateway.
#
kustomize build common/oauth2-proxy/overlays/m2m-dex-only/ | kubectl apply -f -
kubectl wait --for=condition=Ready pod -l 'app.kubernetes.io/name=oauth2-proxy' --timeout=180s -n oauth2-proxy

# Option 2: works on Kind, K3D, Rancher, GKE, and many other clusters with the proper configuration, and allows K8s service account tokens to be used
#           from outside the cluster via the Istio ingress-gateway. For example, for automation with GitHub Actions.
#           In the end, you need to patch the issuer and jwksUri fields in the request authentication resource in the istio-system namespace
#           as done in /common/oauth2-proxy/overlays/m2m-dex-and-kind/kustomization.yaml.
#           Please follow the guidelines in the section Upgrading and Extending below for patching.
#           curl --insecure -H "Authorization: Bearer `cat /var/run/secrets/kubernetes.io/serviceaccount/token`"  https://kubernetes.default/.well-known/openid-configuration
#           from a pod in the cluster should provide you with the issuer of your cluster.
#
#kustomize build common/oauth2-proxy/overlays/m2m-dex-and-kind/ | kubectl apply -f -
#kubectl wait --for=condition=Ready pod -l 'app.kubernetes.io/name=oauth2-proxy' --timeout=180s -n oauth2-proxy
#kubectl wait --for=condition=Ready pod -l 'app.kubernetes.io/name=cluster-jwks-proxy' --timeout=180s -n istio-system

# OPTION 3: works on most EKS clusters with K8s service account
#           tokens to be used from outside the cluster via the Istio ingress-gateway.
#           You have to adjust AWS_REGION and CLUSTER_ID in common/oauth2-proxy/overlays/m2m-dex-and-eks/ first.
#
#kustomize build common/oauth2-proxy/overlays/m2m-dex-and-eks/ | kubectl apply -f -
#kubectl wait --for=condition=Ready pod -l 'app.kubernetes.io/name=oauth2-proxy' --timeout=180s -n oauth2-proxy
```

If and after you finish the installation with Kubernetes service account token support, you should be able to create and use the tokens:
```sh
kubectl port-forward svc/istio-ingressgateway -n istio-system 8080:80
TOKEN="$(kubectl -n $KF_PROFILE_NAMESPACE create token default-editor)"
client = kfp.Client(host="http://localhost:8080/pipeline", existing_token=token)
curl -v "localhost:8080/jupyter/api/namespaces/${$KF_PROFILE_NAMESPACE}/notebooks" -H "Authorization: Bearer ${TOKEN}"
```

If you want to use OAuth2 Proxy without Dex and connect it directly to your own IDP, you can refer to this [document](common/oauth2-proxy/README.md#change-default-authentication-from-dex--oauth2-proxy-to-oauth2-proxy-only). However, you can also keep Dex and extend it with connectors to your own IDP as explained in the Dex section below.

#### Kubeflow Istio Resources

Create the Kubeflow Gateway `kubeflow-gateway` and ClusterRole `kubeflow-istio-admin`.

Install Kubeflow Istio resources:

```sh
kustomize build common/istio/kubeflow-istio-resources/base | kubectl apply -f -
```

#### Multi-tenancy components (Kubeflow roles)

```sh
./tests/multi_tenancy_install.sh
```

#### Dex

Dex is an OpenID Connect (OIDC) identity provider with multiple authentication backends. In this default installation, it includes a static user with the email `user@example.com`. By default, the user's password is `12341234`. For any production Kubeflow deployment, you should change the default password by following [the relevant section](#change-default-user-password).

Install Dex:

```sh
./tests/dex_install.sh
```

To connect to your desired identity providers (LDAP, GitHub, Google, Microsoft, OIDC, SAML, GitLab), please take a look at <https://dexidp.io/docs/connectors/oidc/>. We recommend using OIDC in general since it is compatible with most providers. For example, Azure in the following example. You need to modify <https://github.com/kubeflow/community-distribution/blob/master/common/dex/overlays/oauth2-proxy/config-map.yaml> and add some environment variables in <https://github.com/kubeflow/community-distribution/blob/master/common/dex/base/deployment.yaml> by adding a patch section in your main Kustomization file. For guidance, please check out [Upgrading and Extending](#upgrading-and-extending).

```yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: dex
data:
  config.yaml: |
    issuer: https://$KUBEFLOW_INGRESS_URL/dex
    storage:
      type: kubernetes
      config:
        inCluster: true
    web:
      http: 0.0.0.0:5556
    logger:
      level: "info"
      format: text
    oauth2:
      skipApprovalScreen: true
    expiry:
      idTokens: "1h"
      refreshTokens:
        absoluteLifetime: "168h"
        reuseInterval: "60s"
    enablePasswordDB: true
    #### WARNING: YOU SHOULD NOT USE THE DEFAULT STATIC PASSWORDS
    #### and patch /common/dex/base/dex-passwords.yaml in a Kustomize overlay or remove it
    staticPasswords:
    - email: user@example.com
      hashFromEnv: DEX_USER_PASSWORD
      username: user
      userID: "15841185641784"
    staticClients:
    # https://github.com/dexidp/dex/pull/1664
    - idEnv: OIDC_CLIENT_ID
      redirectURIs: ["/oauth2/callback"]
      name: 'Dex Login Application'
      secretEnv: OIDC_CLIENT_SECRET
    #### Here come the connectors to OIDC providers such as Azure, GCP, GitHub, GitLab, etc.
    #### Connector config values starting with a "$" will read from the environment.
    connectors:
    - type: oidc
      id: azure
      name: azure
      config:
        issuer: https://login.microsoftonline.com/$TENANT_ID/v2.0
        redirectURI: https://$KUBEFLOW_INGRESS_URL/dex/callback
        clientID: $AZURE_CLIENT_ID
        clientSecret: $AZURE_CLIENT_SECRET
        insecureSkipEmailVerified: true
        # Dex adds prompt=consent to every authorization request once OAuth2 Proxy asks it
        # for offline_access, and Entra ID then shows the consent dialog on every login.
        # An empty promptType makes Dex send no prompt type, so Entra ID asks for consent
        # once and signs in silently afterwards. Use select_account if your tenant rejects
        # the empty value.
        promptType: ""
        scopes:
        - openid
        - profile
        - email
        # Microsoft Entra ID issues a refresh token only when offline_access is requested
        # from it directly; requesting the scope from Dex does not forward it.
        - offline_access
        #- groups # groups might be used in the future
```

The `expiry` block above is the one shipped in `common/dex/overlays/oauth2-proxy/config-map.yaml`. An overlay that replaces the whole `config.yaml`, as this example does, has to carry it, or the session bounds and the concurrent-refresh window are lost: refresh tokens then never expire and a page load that refreshes twice ends the session. The identity provider must issue a refresh token for the login, because OAuth2 Proxy refreshes the session every 59 minutes; see [common/oauth2-proxy/README.md](common/oauth2-proxy/README.md#session-lifetime).

For Keycloak, we have rough guidelines in <https://github.com/kubeflow/community-distribution/blob/master/common/dex/README.md>.


#### Dashboard

```sh
./tests/dashboard_install.sh
```

#### Admission Webhook

The PodDefaults admission webhook is installed by the Dashboard step above.

#### Knative (used by KServe)

```sh
./tests/knative_serving_install.sh
```

Optionally, you can install Knative Eventing, which can be used for inference request logging:

```sh
./tests/knative_eventing_install.sh
```

#### KServe model serving and KServe UI

```sh
./tests/kserve_install.sh
```

The KServe control plane and the KServe Models Web Application are installed in the `kserve` namespace. User `InferenceService` resources remain in the profile namespaces, and the Models Web Application is still reached through the Kubeflow gateway at `/kserve-endpoints/`.

#### Kubeflow Pipelines

Kubeflow Pipelines offers two deployment options to choose from, each designed for different use cases and operational preferences. The traditional database-based approach stores pipeline definitions in an external database, while the Kubernetes native API mode leverages Kubernetes custom resources for pipeline definition storage and management.

> The default artifact store is now SeaweedFS, as explained [here](https://medium.com/@hpotpose26/kubeflow-pipelines-embraces-seaweedfs-9a7e022d5571). All overlays now set SeaweedFS as the default S3-compatible artifact store for Pipelines. Each overlay replaces `minio-service` to route S3 traffic to SeaweedFS and patches the Argo Workflow controller to use it.

##### Pipeline Definitions Stored in the Database

Install the [Multi-User Kubeflow Pipelines](https://www.kubeflow.org/docs/components/pipelines/multi-user/) official Kubeflow component:

```sh
./tests/pipelines_install.sh
```

This installs Argo with the `runasnonroot` Emissary executor. You remain responsible for assessing the security risks of containers running as root and deciding whether the main Kubeflow Pipelines containers should run without root privileges. We strongly recommend using [restricted](https://kubernetes.io/docs/concepts/security/pod-security-standards/#restricted) Pod Security Standards for all user-accessible OCI containers. KFP 2.16.0 and later can set `runAsNonRoot`, `runAsUser`, and `runAsGroup` through the SDK and the KFP API server configuration.

##### Pipeline Definitions Stored as Kubernetes Resources

Kubeflow Pipelines can be deployed in Kubernetes native API mode, which stores pipeline definitions as Kubernetes custom resources (`Pipeline` and `PipelineVersion` kinds) instead of using external storage. This mode provides better integration with Kubernetes native tooling and GitOps workflows.

```sh
kustomize build applications/pipeline/upstream/env/cert-manager/platform-agnostic-multi-user-k8s-native | kubectl apply -f -
```

**Using the KFP SDK with Kubernetes Native API Mode:**

For detailed pipeline compilation instructions, please refer to the [Kubeflow Pipelines compilation guide](https://www.kubeflow.org/docs/components/pipelines/user-guides/core-functions/compile-a-pipeline/#compiling-for-kubernetes-native-api-mode).

**Differences in Kubernetes Native API Mode:**

- Pipeline definitions are stored as `Pipeline` and `PipelineVersion` custom resources in Kubernetes.
- Pipeline validation is handled through Kubernetes admission webhooks.
- The REST API transparently handles the translation to Kubernetes API calls.

**Benefits of Kubernetes Native Mode**: This approach is ideal for organizations that prefer Kubernetes-native workflows and want to manage pipelines using standard Kubernetes tools and practices. Pipeline definitions can be managed through multiple interfaces: direct kubectl commands, the Kubeflow Pipelines REST API, and the KFP UI for user-friendly pipeline management.

#### Katib

```sh
./tests/katib_install.sh
```

#### Workspaces (Notebooks 2.0)

```sh
./tests/workspaces_install.sh
```

This installs the Workspaces controller, backend and frontend, which provide the Workspaces and Workspaces Administrator pages of the Central Dashboard.

#### Trainer

```sh
./tests/trainer_install.sh
```

#### Spark Operator

```sh
./tests/spark_install.sh
```

#### User Namespaces

Finally, create a new namespace for the default user (named `kubeflow-user-example-com`).

```sh
export KF_PROFILE=kubeflow-user-example-com
./tests/kubeflow_profile_install.sh
```

### Connect to Your Kubeflow Cluster

After installation, it will take some time for all Pods to become ready. Ensure all Pods are ready before trying to connect; otherwise, you might encounter unexpected errors. To check that all Kubeflow-related Pods are ready, use the following commands:

```sh
kubectl get pods -n cert-manager
kubectl get pods -n istio-system
kubectl get pods -n auth
kubectl get pods -n oauth2-proxy
kubectl get pods -n knative-serving
kubectl get pods -n kubeflow
kubectl get pods -n kubeflow-user-example-com
```

#### Port-Forward

The default way of accessing Kubeflow is via port-forwarding. This enables you to get started quickly without imposing any requirements on your environment. Run the following to port-forward Istio's Ingress-Gateway to local port `8080`:

```sh
kubectl port-forward svc/istio-ingressgateway -n istio-system 8080:80
```

After running the command, you can access the Kubeflow Central Dashboard by doing the following:

1. Open your browser and visit `http://localhost:8080`. You should see the Dex login screen.
2. Log in with the default user's credentials. The default email address is `user@example.com`, and the default password is `12341234`.

#### NodePort / LoadBalancer / Ingress

To connect to Kubeflow using NodePort / LoadBalancer / Ingress, you need to set up HTTPS. The reason is that many of our web applications (e.g., Tensorboard Web Application, Jupyter Web Application, Katib UI) use [Secure Cookies](https://developer.mozilla.org/en-US/docs/Web/HTTP/Cookies#restrict_access_to_cookies), so accessing Kubeflow with HTTP over a non-localhost domain does not work.

Exposing your Kubeflow cluster with proper HTTPS is a straightforward process but depends on your environment. You can expose the `istio-ingressgateway` service in the `istio-system` namespace via nginx-ingress or any other ingress provider. For security reasons, only use `ClusterIP` on the service, not NodePort or something similarly dangerous. There is third-party [commercial support](https://www.kubeflow.org/docs/started/support/) available.

---
**NOTE**

If you absolutely need to expose Kubeflow over HTTP, you can disable the `Secure Cookies` feature by setting the `APP_SECURE_COOKIES` environment variable to `false` in every relevant web application. This is not recommended, as it poses security risks.

---

### Change Default User Name

For security-sensitive installations, replace the default Kubeflow username and email address before deployment. To configure these values for the default user:

1. Edit `common/dex/overlays/oauth2-proxy/config-map.yaml` and fill the relevant field with your email and preferred username:

    ```yaml
    ...
      staticPasswords:
      - email: <REPLACE_WITH_YOUR_EMAIL>
        username: <REPLACE_WITH_PREFERRED_USERNAME>
    ```

### Change Default User Password

If you have an identity provider (LDAP, GitHub, Google, Microsoft, OIDC, SAML, GitLab) available, you should use that instead of static passwords and connect it to oauth2-proxy or Dex as explained in the sections above. This is best practice instead of using static passwords.

For security reasons, we do not want to use the default static password for the default Kubeflow user when installing in security-sensitive environments. Instead, you should define your own password and apply it either **before creating the cluster** or **after creating the cluster**.

Pick a password for the default user, with email `user@example.com`, and hash it using `bcrypt`:

    ```sh
    python3 -c 'from passlib.hash import bcrypt; import getpass; print(bcrypt.using(rounds=12, ident="2y").hash(getpass.getpass()))'
    ```

With the required packages, such as _passlib_, installed, running the command locally prompts for a password and prints its hash:
  ```sh
  python3 -c 'from passlib.hash import bcrypt; import getpass; print(bcrypt.using(rounds=12, ident="2y").hash(getpass.getpass()))'
  Password:       <--- Enter the password here
  $2y$12$vIm8CANhuWui0J1p3jYeGeuM28Qcn76IFMaFWvZCG5ZkKZ4MjTF4u <--- GENERATED_HASH_FOR_ENTERED_PASSWORD
  ```

#### Before Creating the Cluster:

1. Edit `common/dex/base/dex-passwords.yaml` and fill the relevant field with the hash of the password you chose:

    ```yaml
    ...
      stringData:
        DEX_USER_PASSWORD: <REPLACE_WITH_HASH>
    ```

#### After Creating the Cluster:

1. Delete the existing secret _dex-passwords_ in the `auth` namespace using the following command:

    ```sh
    kubectl delete secret dex-passwords -n auth
    ```

2. Create the secret dex-passwords with the new hash using the following command:

    ```sh
    kubectl create secret generic dex-passwords --from-literal=DEX_USER_PASSWORD='REPLACE_WITH_HASH' -n auth
    ```

3. Recreate the _dex_ pod in the `auth` namespace using the following command:

    ```sh
    kubectl delete pods --all -n auth
    ```

4. Try to log in using the new Dex password.

## Upgrading and Extending

For modifications and in-place upgrades of the Kubeflow platform, we provide a rough description for advanced users:

- Never edit the manifests directly; use Kustomize overlays and [components](https://github.com/kubernetes-sigs/kustomize/blob/master/examples/components.md) on top of the [example.yaml](https://github.com/kubeflow/community-distribution/blob/master/example/kustomization.yaml).
- This allows you to upgrade by just referencing the new manifests, building with Kustomize, and running `kubectl apply` again.
- You might have to adjust your overlays and components if needed.
- You might need to prune old resources. For that, you would add [labels](https://kubectl.docs.kubernetes.io/references/kustomize/kustomization/labels/) to all your resources from the start.
- With labels, you can use `kubectl apply` with `--prune` and `--dry-run` to list prunable resources.
- Nevertheless, with a bit of Kubernetes knowledge, one should be able to upgrade.

### Handling Immutable Field Errors

Some Kubernetes resources have immutable fields (e.g., `spec.selector` on Deployments). When an upstream component changes these fields between versions, `kubectl apply` will reject the update with an error like:

```
The Deployment "example" is invalid: spec.selector: Invalid value: field is immutable
```

The solution is to delete the affected resource before reapplying:

```sh
kubectl delete deployment <name> -n <namespace> --ignore-not-found
# Then reapply your manifests
```

This will cause brief downtime for the affected controller but is safe since the new manifests will recreate it.

### Version-Specific Upgrade Notes

We only support the linear upgrade path, including all minor releases. Apply the notes for each release below in order.

#### Kubeflow Pipelines 2.18.2

Review the [Pipelines 2.18 upgrade guide](https://github.com/kubeflow/pipelines/blob/2.18.2/docs/operator-guides/upgrade-2.18.md), including custom roles, artifact endpoints, package mirrors, and database preparation. The first adoption of the shared TensorBoard signing key briefly interrupts the Pipelines user interface and invalidates existing TensorBoard URLs; reopen the viewers afterward. Automatic artifact previews can contain sample data or model configuration, and legacy cache entries with unknown ownership are no longer reused by default.

The matching Python packages are `kfp==2.18.2` and `kfp-kubernetes==2.18.2`. The existing version 1 SDK compatibility tests remain separate.

#### 1.9 -> 1.9.1 (oauth2-proxy migration)
- We switched to oauth2-proxy, which needs additional attention (cleanup istio-system once).

#### 1.9.1 -> 1.10
```sh
kubectl delete clusterrolebinding meta-controller-cluster-role-binding
```

#### 1.10.2 -> 1.11.0
- Migrates from minio to seaweedfs. Delete minio and optionally migrate your data via S3 commands to seaweedfs.

#### 26.03 -> 26.03.1

1. **JobSet Controller Manager** ([#3428](https://github.com/kubeflow/community-distribution/issues/3428), introduced by [#3413](https://github.com/kubeflow/community-distribution/pull/3413)): The upstream JobSet upgrade from v0.10.1 to v0.11.0 changed `spec.selector.matchLabels` from 1 label to 4 labels, which is an immutable field. Delete the Deployment before applying:
   ```sh
   kubectl delete deployment jobset-controller-manager -n kubeflow-system --ignore-not-found
   ```

2. **KServe LLMiSVC RoleBinding**: KServe 0.16.x -> 0.17.0+ restructured LLMiSVC role bindings. Clean up the old binding:
   ```sh
   kubectl delete clusterrolebinding llmisvc-manager-rolebinding --ignore-not-found
   ```

3. **Kubeflow Dashboard 2.0.0** ([#3469](https://github.com/kubeflow/community-distribution/issues/3469)): The Central Dashboard, Profile Controller + KFAM, and PodDefaults webhook moved to [`kubeflow/dashboard`](https://github.com/kubeflow/dashboard/releases/tag/v2.0.0) and must be cleaned up first before the new manifests can be applied. Delete the old `26.03` resources once before `kubectl apply`. Do NOT delete any `CustomResourceDefinition` or `Namespace`, so that existing `Profile` objects and therefore their namespaces survive:
   ```sh
   # Admission webhook (PodDefaults)
   kubectl delete -n kubeflow --ignore-not-found \
     serviceaccount/admission-webhook-service-account \
     service/admission-webhook-service \
     deployment/admission-webhook-deployment \
     certificate.cert-manager.io/admission-webhook-cert \
     issuer.cert-manager.io/admission-webhook-selfsigned-issuer
   kubectl delete --ignore-not-found \
     clusterrole/admission-webhook-cluster-role \
     clusterrole/admission-webhook-kubeflow-poddefaults-admin \
     clusterrole/admission-webhook-kubeflow-poddefaults-edit \
     clusterrole/admission-webhook-kubeflow-poddefaults-view \
     clusterrolebinding/admission-webhook-cluster-role-binding \
     mutatingwebhookconfiguration/admission-webhook-mutating-webhook-configuration

   # Central Dashboard
   kubectl delete -n kubeflow --ignore-not-found \
     serviceaccount/centraldashboard \
     role.rbac.authorization.k8s.io/centraldashboard \
     rolebinding.rbac.authorization.k8s.io/centraldashboard \
     configmap/centraldashboard-config \
     configmap/centraldashboard-parameters \
     service/centraldashboard \
     deployment/centraldashboard \
     virtualservice.networking.istio.io/centraldashboard \
     authorizationpolicy.security.istio.io/central-dashboard
   kubectl delete --ignore-not-found \
     clusterrole/centraldashboard \
     clusterrolebinding/centraldashboard

   # Profile Controller + KFAM (keep the Profiles CRD and all Profile objects)
   kubectl delete -n kubeflow --ignore-not-found \
     serviceaccount/profiles-controller-service-account \
     role.rbac.authorization.k8s.io/profiles-leader-election-role \
     rolebinding.rbac.authorization.k8s.io/profiles-leader-election-rolebinding \
     service/profiles-kfam \
     deployment/profiles-deployment \
     virtualservice.networking.istio.io/profiles-kfam \
     authorizationpolicy.security.istio.io/profiles-kfam
   kubectl delete --ignore-not-found \
     clusterrolebinding/profiles-cluster-rolebinding
   ```
   The hashed `ConfigMap` resources (`namespace-labels-data-*`, `profiles-config-*`) are recreated under new hashes by the new manifests and can be left untouched.
   > **WARNING:** Never delete the `Profiles` CRD; it would delete every profile namespace.

4. **KServe Models Web Application**:
   ```sh
   # Legacy KServe Models Web Application (renamed from kserve-models-web-app to
   # kserve-models-web-application). The old misnamed stack is no longer in the
   # manifests, keeps the unbound kserve-models-web-app ServiceAccount, and still
   # claims the /kserve-endpoints route, which causes RBAC 403s on SubjectAccessReview requests.
   kubectl delete -n kubeflow --ignore-not-found \
     serviceaccount/kserve-models-web-app \
     service/kserve-models-web-app \
     deployment/kserve-models-web-app \
     virtualservice.networking.istio.io/kserve-models-web-app
   ```

#### 26.03.1 -> 26.10.0

1. **Optional Notebooks v1 cleanup**: After retiring all Notebooks v1 and TensorBoard workloads, delete the following legacy resources, including the three legacy custom resource definitions. Preserve namespaces, persistent volumes and persistent volume claims:

  > **WARNING:** Confirm that no `Notebook`, `Tensorboard` or `PVCViewer` objects remain in any namespace before cleanup. Deleting these definitions deletes all remaining instances and can cascade to owned resources.

   ```sh
   kubectl delete --ignore-not-found \
     mutatingwebhookconfiguration/pvcviewer-mutating-webhook-configuration \
     validatingwebhookconfiguration/pvcviewer-validating-webhook-configuration

   kubectl delete --namespace kubeflow --ignore-not-found \
     deployment/jupyter-web-app-deployment \
     deployment/notebook-controller-deployment \
     deployment/pvcviewer-controller-manager \
     deployment/tensorboard-controller-deployment \
     deployment/tensorboards-web-app-deployment \
     deployment/volumes-web-app-deployment \
     service/jupyter-web-app-service \
     service/notebook-controller-service \
     service/pvcviewer-controller-manager-metrics-service \
     service/pvcviewer-webhook-service \
     service/tensorboard-controller-controller-manager-metrics-service \
     service/tensorboards-web-app-service \
     service/volumes-web-app-service \
     serviceaccount/jupyter-web-app-service-account \
     serviceaccount/notebook-controller-service-account \
     serviceaccount/pvcviewer-controller-manager \
     serviceaccount/tensorboard-controller-controller-manager \
     serviceaccount/tensorboards-web-app-service-account \
     serviceaccount/volumes-web-app-service-account \
     role.rbac.authorization.k8s.io/jupyter-web-app-jupyter-notebook-role \
     role.rbac.authorization.k8s.io/notebook-controller-leader-election-role \
     role.rbac.authorization.k8s.io/pvcviewer-leader-election-role \
     role.rbac.authorization.k8s.io/tensorboard-controller-leader-election-role \
     rolebinding.rbac.authorization.k8s.io/jupyter-web-app-jupyter-notebook-role-binding \
     rolebinding.rbac.authorization.k8s.io/notebook-controller-leader-election-rolebinding \
     rolebinding.rbac.authorization.k8s.io/pvcviewer-leader-election-rolebinding \
     rolebinding.rbac.authorization.k8s.io/tensorboard-controller-leader-election-rolebinding \
     configmap/jupyter-web-app-logos \
     certificate.cert-manager.io/pvcviewer-serving-cert \
     issuer.cert-manager.io/pvcviewer-selfsigned-issuer \
     destinationrule.networking.istio.io/jupyter-web-app \
     destinationrule.networking.istio.io/tensorboards-web-app \
     destinationrule.networking.istio.io/volumes-web-app \
     virtualservice.networking.istio.io/jupyter-web-app-jupyter-web-app \
     virtualservice.networking.istio.io/tensorboards-web-app-tensorboards-web-app \
     virtualservice.networking.istio.io/volumes-web-app-volumes-web-app \
     authorizationpolicy.security.istio.io/jupyter-web-app \
     authorizationpolicy.security.istio.io/tensorboards-web-app \
     authorizationpolicy.security.istio.io/volumes-web-app

   kubectl delete --ignore-not-found \
     clusterrole/jupyter-web-app-cluster-role \
     clusterrole/jupyter-web-app-kubeflow-notebook-ui-admin \
     clusterrole/jupyter-web-app-kubeflow-notebook-ui-edit \
     clusterrole/jupyter-web-app-kubeflow-notebook-ui-view \
     clusterrole/notebook-controller-kubeflow-notebooks-admin \
     clusterrole/notebook-controller-kubeflow-notebooks-edit \
     clusterrole/notebook-controller-kubeflow-notebooks-view \
     clusterrole/notebook-controller-role \
     clusterrole/pvcviewer-metrics-reader \
     clusterrole/pvcviewer-proxy-role \
     clusterrole/pvcviewer-role \
     clusterrole/tensorboard-controller-manager-role \
     clusterrole/tensorboard-controller-metrics-reader \
     clusterrole/tensorboard-controller-proxy-role \
     clusterrole/tensorboards-web-app-cluster-role \
     clusterrole/tensorboards-web-app-kubeflow-tensorboard-ui-admin \
     clusterrole/tensorboards-web-app-kubeflow-tensorboard-ui-edit \
     clusterrole/tensorboards-web-app-kubeflow-tensorboard-ui-view \
     clusterrole/volumes-web-app-cluster-role \
     clusterrole/volumes-web-app-kubeflow-volume-ui-admin \
     clusterrole/volumes-web-app-kubeflow-volume-ui-edit \
     clusterrole/volumes-web-app-kubeflow-volume-ui-view \
     clusterrolebinding/jupyter-web-app-cluster-role-binding \
     clusterrolebinding/notebook-controller-role-binding \
     clusterrolebinding/pvcviewer-manager-rolebinding \
     clusterrolebinding/pvcviewer-proxy-rolebinding \
     clusterrolebinding/tensorboard-controller-manager-rolebinding \
     clusterrolebinding/tensorboard-controller-proxy-rolebinding \
     clusterrolebinding/tensorboards-web-app-cluster-role-binding \
     clusterrolebinding/volumes-web-app-cluster-role-binding

   kubectl delete --ignore-not-found \
     customresourcedefinition/notebooks.kubeflow.org \
     customresourcedefinition/pvcviewers.kubeflow.org \
     customresourcedefinition/tensorboards.tensorboard.kubeflow.org
   ```
   Version-specific hashed ConfigMaps can be left untouched.

2. **Kubeflow Pipelines user interface** ([#3661](https://github.com/kubeflow/community-distribution/issues/3661)): The `ml-pipeline-ui` Deployment now uses the `Recreate` update strategy. Kubernetes stored the default rolling update parameters in the existing Deployment, and `kubectl apply --server-side` does not remove them, so applying the new manifests fails with `spec.strategy.rollingUpdate: Forbidden`. Switch the update strategy before applying the new manifests. The command changes nothing when the Deployment already uses `Recreate`:
   ```sh
   kubectl patch deployment ml-pipeline-ui -n kubeflow --type=merge --patch '{"spec":{"strategy":{"type":"Recreate","rollingUpdate":null}}}'
   ```

3. **KServe namespace relocation**: KServe control-plane resources and the Models Web Application moved from the `kubeflow` namespace to the `kserve` namespace. This migration requires a short planned control-plane interruption. Do not delete KServe CRDs, user `InferenceService` objects, or profile namespaces.

   The standard upstream bundle also uses the current upstream workload labels. Update custom monitoring and policies that select the legacy `app: kserve` pod label to select the `control-plane` label instead.

   First remove the unused cluster-scoped authorization for the disabled local model node agent:
   ```sh
   kubectl delete --ignore-not-found \
     clusterrolebinding/kserve-localmodelnode-agent-rolebinding \
     clusterrole/kserve-localmodelnode-agent-role
   ```

   Before applying the new manifests, scale the old controllers to zero. Controllers in different namespaces use different leader-election Leases and must not run concurrently:
   ```sh
   kubectl scale -n kubeflow --replicas=0 \
     deployment/kserve-controller-manager \
     deployment/kserve-localmodel-controller-manager \
     deployment/llmisvc-controller-manager
   ```

   Remove the old Models Web Application route before applying the new manifests so the old and new VirtualServices do not claim `/kserve-endpoints/` concurrently. Then remove the remaining old namespaced resources:
   ```sh
   kubectl delete -n kubeflow --ignore-not-found \
     virtualservice.networking.istio.io/kserve-models-web-application
   kubectl delete -n kubeflow --ignore-not-found \
     serviceaccount/kserve-models-web-application \
     configmap/kserve-models-web-application-config \
     service/kserve-models-web-application \
     deployment/kserve-models-web-application \
     authorizationpolicy.security.istio.io/kserve-models-web-application \
     networkpolicy.networking.k8s.io/kserve-models-web-application
   ```

   Apply the new release manifests using the normal upgrade procedure. Then verify the new KServe controllers, Models Web Application, certificates, and webhook endpoints in the `kserve` namespace:
   ```sh
   kubectl rollout status -n kserve --timeout=120s \
     deployment/kserve-controller-manager \
     deployment/kserve-localmodel-controller-manager \
     deployment/llmisvc-controller-manager \
     deployment/kserve-models-web-application
   kubectl wait -n kserve --for=condition=Ready --timeout=120s \
     certificate.cert-manager.io/serving-cert \
     certificate.cert-manager.io/llmisvc-serving-cert \
     certificate.cert-manager.io/localmodel-serving-cert
   kubectl get endpoints -n kserve \
     kserve-webhook-server-service \
     llmisvc-webhook-server-service \
     localmodel-webhook-server-service
   ```

   After the new control plane is ready, delete the old `kubeflow`-scoped resources:
   ```sh
   kubectl delete -n kubeflow --ignore-not-found \
     serviceaccount/kserve-controller-manager \
     serviceaccount/kserve-localmodel-controller-manager \
     serviceaccount/kserve-localmodelnode-agent \
     serviceaccount/llmisvc-controller-manager \
     networkpolicy.networking.k8s.io/kserve \
     role.rbac.authorization.k8s.io/kserve-leader-election-role \
     role.rbac.authorization.k8s.io/llmisvc-leader-election-role \
     rolebinding.rbac.authorization.k8s.io/kserve-leader-election-rolebinding \
     rolebinding.rbac.authorization.k8s.io/llmisvc-leader-election-rolebinding \
     configmap/inferenceservice-config \
     secret/kserve-webhook-server-secret \
     secret/kserve-webhook-server-cert \
     secret/llmisvc-webhook-server-cert \
     secret/localmodel-webhook-server-cert \
     service/kserve-controller-manager-metrics-service \
     service/kserve-controller-manager-service \
     service/kserve-webhook-server-service \
     service/llmisvc-controller-manager-service \
     service/llmisvc-webhook-server-service \
     service/localmodel-webhook-server-service \
     deployment.apps/kserve-controller-manager \
     deployment.apps/kserve-localmodel-controller-manager \
     deployment.apps/llmisvc-controller-manager \
     daemonset.apps/kserve-localmodelnode-agent \
     lease.coordination.k8s.io/kserve-controller-manager-leader-lock \
     lease.coordination.k8s.io/llminferenceservice-kserve-controller-manager \
     certificate.cert-manager.io/serving-cert \
     certificate.cert-manager.io/llmisvc-serving-cert \
     certificate.cert-manager.io/localmodel-serving-cert \
     issuer.cert-manager.io/selfsigned-issuer
   ```

## Release Process

[Kubeflow release handbook](https://github.com/kubeflow/community-distribution/blob/master/releases/kubeflow-community-distribution-release-handbook.md).

### Security

To view all past security scans, head to the [Image Extracting and Security Scanning GitHub Action workflow](https://github.com/kubeflow/community-distribution/actions/workflows/osv-scanner.yaml). In the logs of the workflow, you can expand the `Run image extracting and security scanning script` step to view the CVE logs. You will find a per-image CVE scan and a JSON dump of per-WorkingGroup aggregated metrics. You can run the Python script from the workflow file locally on your machine to obtain the detailed JSON files for any git commit.

For more information please consult the [SECURITY.md](./SECURITY.md).

## Pre-commit Hooks

This repository uses pre-commit hooks to ensure code quality and consistency. The following hooks are configured:

1. **Black** - Python code formatter.
2. **Yamllint** - YAML file linter.
3. **Shellcheck** - Shell script static analysis.

To use these hooks:

1. Install pre-commit:

   ```bash
   pip install pre-commit
   ```

2. Install the git hooks:

   ```bash
   pre-commit install
   ```

The hooks will run automatically on `git commit`. You can also run them manually:

```bash
pre-commit run
```

## Architecture

![Kubeflow Architecture](architecture.svg)


## Frequently Asked Questions

- **Q:** What versions of Istio, Knative, Cert-Manager, Argo, ... are compatible with Kubeflow?
  **A:** Please refer to each individual component's documentation for a dependency compatibility range. For Istio, Knative, Dex, Cert-Manager, and OAuth2 Proxy, the versions in `common` are the ones we have validated.
- **Q:** Can I use Kubeflow in an air-gapped environment?
  **A:** Yes you can. You just need to get the list of images from our [OSV-Scanner vulnerability scanning script](https://github.com/kubeflow/community-distribution/blob/master/tests/osv_scanner_scan.py), mirror them and replace the references in the manifests with kustomize components and overlays, see [Upgrading and Extending](#upgrading-and-extending). You could also use a simple kyverno policy to replace the images at runtime, which could be easier to maintain.
- **Q:** Why does Kubeflow use Istio CNI instead of standard Istio?
  **A:** Istio CNI provides better security by eliminating the need for privileged init containers, making it more compatible with Pod Security Standards (PSS). It also enables native sidecars support introduced in Kubernetes 1.28, which helps address issues with init containers and application lifecycle management.
- **Q:** Why does Istio CNI fail on Google Kubernetes Engine (GKE) with "read-only file system" errors?
  **A:** GKE mounts `/opt/cni/bin` as read-only for security reasons. Use the GKE-specific overlay: `kubectl apply -k common/istio/istio-install/overlays/gke` (or `overlays/ambient-gke` for ambient mode). These overlays use GKE's writable CNI directory at `/home/kubernetes/bin`. For details, see [Istio CNI Prerequisites](https://istio.io/latest/docs/setup/additional-setup/cni/#prerequisites).
