#!/usr/bin/env python3
"""Render the optional Valkey session store of OAuth2 Proxy.

The Kustomize component common/oauth2-proxy/components/valkey-session-store and
the OAuth2 Proxy chart with sessionStore.valkey.enabled must deploy the same
Valkey resources and configure OAuth2 Proxy the same way. The chart keeps its
own copy of valkey.sh, because Helm reads files only inside the chart.
"""

import os
import subprocess
import tempfile
import unittest
from pathlib import Path

import yaml

ROOT_DIRECTORY = Path(__file__).resolve().parents[1]
OAUTH2_PROXY_DIRECTORY = ROOT_DIRECTORY / "common" / "oauth2-proxy"
COMPONENT_DIRECTORY = OAUTH2_PROXY_DIRECTORY / "components" / "valkey-session-store"
BASE_DIRECTORY = OAUTH2_PROXY_DIRECTORY / "base"
CHART_DIRECTORY = OAUTH2_PROXY_DIRECTORY / "helm"
HELM_BINARY = os.environ.get("HELM_BINARY", "helm")
KUSTOMIZE_BINARY = os.environ.get("KUSTOMIZE_BINARY", "kustomize")
# The chart refuses to render while its placeholder credentials are in place.
CREDENTIALS = (
    "credentials.clientSecret=pUBnBOY80SnXgjibTYM9ZWNzY2xreNGQok",
    "credentials.cookieSecret=0123456789abcdef0123456789abcdef",
)
VALKEY_RESOURCES = (
    ("ConfigMap", "oauth2-proxy-valkey"),
    ("Secret", "oauth2-proxy-valkey"),
    ("Service", "oauth2-proxy-valkey"),
    ("StatefulSet", "oauth2-proxy-valkey"),
    ("PodDisruptionBudget", "oauth2-proxy-valkey"),
)


def find(manifests, kind, name):
    return next(
        manifest
        for manifest in manifests
        if manifest.get("kind") == kind and manifest["metadata"]["name"] == name
    )


def oauth2_proxy_container(manifests):
    deployment = find(manifests, "Deployment", "oauth2-proxy")
    return deployment["spec"]["template"]["spec"]["containers"][0]


class ValkeySessionStoreTest(unittest.TestCase):
    def kustomize(self):
        with tempfile.TemporaryDirectory() as directory:
            # Kustomize accepts only relative paths; resolve symbolic links such
            # as /var -> /private/var on macOS so that they are correct.
            directory = os.path.realpath(directory)
            kustomization = {
                "apiVersion": "kustomize.config.k8s.io/v1beta1",
                "kind": "Kustomization",
                "resources": [os.path.relpath(BASE_DIRECTORY, directory)],
                "components": [os.path.relpath(COMPONENT_DIRECTORY, directory)],
            }
            Path(directory, "kustomization.yaml").write_text(
                yaml.safe_dump(kustomization)
            )
            result = subprocess.run(
                [KUSTOMIZE_BINARY, "build", directory],
                check=True,
                capture_output=True,
                text=True,
            )
        return [manifest for manifest in yaml.safe_load_all(result.stdout) if manifest]

    def helm(self, values=(), typed_values=(), check=True):
        command = [
            HELM_BINARY,
            "template",
            "oauth2-proxy",
            str(CHART_DIRECTORY),
            "--namespace",
            "oauth2-proxy",
        ]
        for value in CREDENTIALS + tuple(values):
            command.extend(["--set-string", value])
        for value in typed_values:
            command.extend(["--set", value])
        environment = os.environ.copy()
        with tempfile.TemporaryDirectory() as plugins_directory:
            environment["HELM_PLUGINS"] = plugins_directory
            result = subprocess.run(
                command,
                check=check,
                capture_output=True,
                text=True,
                env=environment,
            )
        if not check:
            return result
        return [manifest for manifest in yaml.safe_load_all(result.stdout) if manifest]

    def component_password(self):
        secret = find(self.kustomize(), "Secret", "oauth2-proxy-valkey")
        return subprocess.run(
            ["base64", "--decode"],
            input=secret["data"]["password"],
            check=True,
            capture_output=True,
            text=True,
        ).stdout

    def render_enabled_chart(self):
        return self.helm(
            values=[f"credentials.valkeyPassword={self.component_password()}"],
            typed_values=["sessionStore.valkey.enabled=true"],
        )

    def test_chart_renders_the_valkey_resources_of_the_component(self):
        component = self.kustomize()
        chart = self.render_enabled_chart()

        for kind, name in VALKEY_RESOURCES:
            with self.subTest(kind=kind):
                self.assertEqual(find(chart, kind, name), find(component, kind, name))

    def test_chart_configures_oauth2_proxy_like_the_component(self):
        component = oauth2_proxy_container(self.kustomize())
        chart = oauth2_proxy_container(self.render_enabled_chart())

        self.assertEqual(chart["args"], component["args"])
        self.assertEqual(chart["env"], component["env"])
        self.assertIn("--session-store-type=redis", chart["args"])

    def test_chart_without_the_session_store_keeps_the_cookie_store(self):
        manifests = self.helm()

        for kind, name in VALKEY_RESOURCES:
            with self.subTest(kind=kind):
                self.assertFalse(
                    any(
                        manifest["kind"] == kind
                        and manifest["metadata"]["name"] == name
                        for manifest in manifests
                    )
                )
        container = oauth2_proxy_container(manifests)
        self.assertFalse(
            [argument for argument in container["args"] if "redis" in argument]
        )
        self.assertFalse(
            [
                variable
                for variable in container["env"]
                if variable["name"].startswith("OAUTH2_PROXY_REDIS")
            ]
        )

    def test_sentinel_addresses_name_every_valkey_pod(self):
        manifests = self.kustomize()
        statefulset = find(manifests, "StatefulSet", "oauth2-proxy-valkey")
        service = find(manifests, "Service", "oauth2-proxy-valkey")
        replicas = statefulset["spec"]["replicas"]
        (urls,) = [
            argument.split("=", 1)[1]
            for argument in oauth2_proxy_container(manifests)["args"]
            if argument.startswith("--redis-sentinel-connection-urls=")
        ]

        self.assertEqual(
            statefulset["spec"]["serviceName"], service["metadata"]["name"]
        )
        self.assertEqual(
            urls.split(","),
            [
                f"redis://oauth2-proxy-valkey-{ordinal}.oauth2-proxy-valkey."
                "oauth2-proxy.svc:26379"
                for ordinal in range(replicas)
            ],
        )
        for container in statefulset["spec"]["template"]["spec"]["containers"]:
            environment = {
                variable["name"]: variable.get("value") for variable in container["env"]
            }
            self.assertEqual(environment["REPLICAS"], str(replicas))

    def test_chart_refuses_the_placeholder_password(self):
        result = self.helm(
            typed_values=["sessionStore.valkey.enabled=true"], check=False
        )

        self.assertNotEqual(result.returncode, 0)
        self.assertIn(
            "credentials.valkeyPassword is still the placeholder", result.stderr
        )

    def test_chart_refuses_a_password_that_breaks_the_valkey_configuration(self):
        for password in ('sixteen"characters', "sixteen characters", "short"):
            with self.subTest(password=password):
                result = self.helm(
                    values=[f"credentials.valkeyPassword={password}"],
                    typed_values=["sessionStore.valkey.enabled=true"],
                    check=False,
                )

                self.assertNotEqual(result.returncode, 0)
                self.assertIn("credentials.valkeyPassword must be", result.stderr)

    def test_chart_refuses_a_quoted_boolean(self):
        result = self.helm(values=["sessionStore.valkey.enabled=true"], check=False)

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("sessionStore.valkey.enabled must be a boolean", result.stderr)


if __name__ == "__main__":
    unittest.main()
