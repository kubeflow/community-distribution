#!/usr/bin/env python3
"""Render the optional session-bound refresh tokens of Dex.

The Kustomize component common/dex/components/session-bound-refresh-tokens
replaces the whole Dex configuration, because the configuration is a single
string in a ConfigMap. These tests keep that copy equal to the oauth2-proxy
overlay except for the session settings, and check that the Dex chart with
sessions.enabled renders the same configuration as the component.
"""

import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import yaml

ROOT_DIRECTORY = Path(__file__).resolve().parents[1]
COMPONENT_DIRECTORY = (
    ROOT_DIRECTORY / "common" / "dex" / "components" / "session-bound-refresh-tokens"
)
DEX_OVERLAY_DIRECTORY = ROOT_DIRECTORY / "common" / "dex" / "overlays" / "oauth2-proxy"
DASHBOARD_OVERLAY_DIRECTORY = (
    ROOT_DIRECTORY / "applications" / "dashboard" / "overlays" / "istio"
)
DEX_CHART_DIRECTORY = ROOT_DIRECTORY / "common" / "dex" / "helm"
DASHBOARD_CHART_DIRECTORY = ROOT_DIRECTORY / "applications" / "dashboard" / "helm"
OAUTH2_PROXY_BASE_DIRECTORY = ROOT_DIRECTORY / "common" / "oauth2-proxy" / "base"
OAUTH2_PROXY_CHART_DIRECTORY = ROOT_DIRECTORY / "common" / "oauth2-proxy" / "helm"
HELM_BINARY = os.environ.get("HELM_BINARY", "helm")
KUSTOMIZE_BINARY = os.environ.get("KUSTOMIZE_BINARY", "kustomize")
# The Dex chart refuses to render while its placeholder credentials are in
# place, so every render supplies real-shaped ones first.
DEX_CREDENTIALS = (
    "oidcClient.secret=pUBnBOY80SnXgjibTYM9ZWNzY2xreNGQok",
    "staticPassword.hash=$2y$12$4K/VkmDd1q1Orb3xAt82zu8gk7Ad6ReFR4LCP9UeYE90NLiN9Df72",
)
OAUTH2_PROXY_CREDENTIALS = (
    "credentials.clientSecret=pUBnBOY80SnXgjibTYM9ZWNzY2xreNGQok",
    "credentials.cookieSecret=0123456789abcdef0123456789abcdef",
)
SIGN_OUT_THROUGH_DEX = "/oauth2/sign_out?rd=%2Fdex%2Flogout"
# oauth2_proxy.cfg sets prompt = "none", which Dex answers with login_required
# once sessions are enabled and the browser has no Dex session.
PROMPT_ARGUMENTS = ["--prompt=", "--approval-prompt=auto"]


def find(manifests, kind, name):
    return next(
        manifest
        for manifest in manifests
        if manifest.get("kind") == kind and manifest["metadata"]["name"] == name
    )


def dex_configuration(manifests):
    return yaml.safe_load(find(manifests, "ConfigMap", "dex")["data"]["config.yaml"])


def container_environment(manifests, name):
    deployment = find(manifests, "Deployment", name)
    container = deployment["spec"]["template"]["spec"]["containers"][0]
    return {
        variable["name"]: variable.get("value", variable.get("valueFrom"))
        for variable in container.get("env", [])
    }


def container_arguments(manifests, name):
    deployment = find(manifests, "Deployment", name)
    return deployment["spec"]["template"]["spec"]["containers"][0]["args"]


def prompt_arguments(arguments):
    return [
        argument
        for argument in arguments
        if argument.startswith(("--prompt", "--approval-prompt"))
    ]


def without_session_settings(configuration):
    """The Dex configuration with the settings the component adds removed."""
    configuration = dict(configuration)
    configuration.pop("sessions", None)
    configuration["staticClients"] = [
        {key: value for key, value in client.items() if key != "refreshTokenLifetime"}
        for client in configuration["staticClients"]
    ]
    return configuration


class SessionBoundRefreshTokensTest(unittest.TestCase):
    def kustomize(self, *resources, components=()):
        with tempfile.TemporaryDirectory() as directory:
            # Kustomize accepts only relative paths; resolve symbolic links such
            # as /var -> /private/var on macOS so that they are correct.
            directory = os.path.realpath(directory)
            kustomization = {
                "apiVersion": "kustomize.config.k8s.io/v1beta1",
                "kind": "Kustomization",
                "resources": [os.path.relpath(path, directory) for path in resources],
                "components": [os.path.relpath(path, directory) for path in components],
            }
            Path(directory, "kustomization.yaml").write_text(
                yaml.safe_dump(kustomization)
            )
            result = subprocess.run(
                [
                    KUSTOMIZE_BINARY,
                    "build",
                    "--load-restrictor",
                    "LoadRestrictionsNone",
                    directory,
                ],
                check=True,
                capture_output=True,
                text=True,
            )
        return [manifest for manifest in yaml.safe_load_all(result.stdout) if manifest]

    def helm(self, release, chart_directory, namespace, values=(), typed_values=()):
        command = [
            HELM_BINARY,
            "template",
            release,
            str(chart_directory),
            "--namespace",
            namespace,
        ]
        for value in values:
            command.extend(["--set-string", value])
        for value in typed_values:
            command.extend(["--set", value])
        environment = os.environ.copy()
        with tempfile.TemporaryDirectory() as plugins_directory:
            environment["HELM_PLUGINS"] = plugins_directory
            result = subprocess.run(
                command,
                check=True,
                capture_output=True,
                text=True,
                env=environment,
            )
        return [manifest for manifest in yaml.safe_load_all(result.stdout) if manifest]

    def render_dex_chart(self, *values, typed_values=()):
        return self.helm(
            "dex",
            DEX_CHART_DIRECTORY,
            "auth",
            DEX_CREDENTIALS + values,
            typed_values,
        )

    def render_component(self):
        return self.kustomize(
            DEX_OVERLAY_DIRECTORY,
            DASHBOARD_OVERLAY_DIRECTORY,
            OAUTH2_PROXY_BASE_DIRECTORY,
            components=[COMPONENT_DIRECTORY],
        )

    def render_oauth2_proxy_chart(self, typed_values=()):
        return self.helm(
            "oauth2-proxy",
            OAUTH2_PROXY_CHART_DIRECTORY,
            "oauth2-proxy",
            OAUTH2_PROXY_CREDENTIALS,
            typed_values,
        )

    def test_component_changes_only_the_session_settings(self):
        """The component copies the overlay configuration; keep the copy current."""
        component = dex_configuration(self.render_component())
        overlay = dex_configuration(self.kustomize(DEX_OVERLAY_DIRECTORY))

        self.assertEqual(without_session_settings(component), overlay)

    def test_component_binds_refresh_tokens_to_a_session_as_long_as_the_login(self):
        configuration = dex_configuration(self.render_component())

        self.assertEqual(
            configuration["sessions"],
            {
                "absoluteLifetime": "168h",
                "validIfNotUsedFor": "168h",
                "rememberMeCheckedByDefault": True,
            },
        )
        self.assertEqual(
            configuration["sessions"]["absoluteLifetime"],
            configuration["expiry"]["refreshTokens"]["absoluteLifetime"],
        )
        self.assertEqual(
            [
                client.get("refreshTokenLifetime")
                for client in configuration["staticClients"]
            ],
            ["session"],
        )

    def test_component_enables_the_dex_feature_flag(self):
        environment = container_environment(self.render_component(), "dex")

        self.assertEqual(environment.get("DEX_SESSIONS_ENABLED"), "true")
        self.assertIn("KUBERNETES_POD_NAMESPACE", environment)

    def test_component_signs_out_through_dex(self):
        environment = container_environment(self.render_component(), "dashboard")
        logout_url = urlsplit(environment["LOGOUT_URL"])

        self.assertEqual(logout_url.path, "/oauth2/sign_out")
        self.assertEqual(parse_qs(logout_url.query), {"rd": ["/dex/logout"]})

    def test_component_stops_oauth2_proxy_from_sending_prompt_none(self):
        component = container_arguments(self.render_component(), "oauth2-proxy")
        base = container_arguments(
            self.kustomize(OAUTH2_PROXY_BASE_DIRECTORY), "oauth2-proxy"
        )

        self.assertEqual(component, base + PROMPT_ARGUMENTS)

    def test_oauth2_proxy_chart_prompt_arguments(self):
        default = container_arguments(self.render_oauth2_proxy_chart(), "oauth2-proxy")
        with_dex_sessions = container_arguments(
            self.render_oauth2_proxy_chart(("session.dexSessionsEnabled=true",)),
            "oauth2-proxy",
        )

        self.assertEqual(prompt_arguments(default), [])
        self.assertEqual(prompt_arguments(with_dex_sessions), PROMPT_ARGUMENTS)

    def test_oauth2_proxy_chart_refuses_a_quoted_boolean(self):
        with self.assertRaises(subprocess.CalledProcessError) as error:
            self.helm(
                "oauth2-proxy",
                OAUTH2_PROXY_CHART_DIRECTORY,
                "oauth2-proxy",
                OAUTH2_PROXY_CREDENTIALS + ("session.dexSessionsEnabled=true",),
            )

        self.assertIn(
            "session.dexSessionsEnabled must be a boolean", error.exception.stderr
        )

    def test_chart_renders_no_sessions_by_default(self):
        manifests = self.render_dex_chart()

        self.assertNotIn("sessions", dex_configuration(manifests))
        self.assertNotIn(
            "refreshTokenLifetime", dex_configuration(manifests)["staticClients"][0]
        )
        self.assertNotIn(
            "DEX_SESSIONS_ENABLED", container_environment(manifests, "dex")
        )

    def test_chart_with_sessions_matches_the_component(self):
        chart = self.render_dex_chart(typed_values=("sessions.enabled=true",))
        component = self.render_component()

        self.assertEqual(dex_configuration(chart), dex_configuration(component))
        self.assertEqual(
            container_environment(chart, "dex")["DEX_SESSIONS_ENABLED"], "true"
        )

    def test_chart_session_limits_follow_the_refresh_token_lifetime(self):
        configuration = dex_configuration(
            self.render_dex_chart(
                "config.refreshTokenAbsoluteLifetime=72h",
                typed_values=("sessions.enabled=true",),
            )
        )

        self.assertEqual(configuration["sessions"]["absoluteLifetime"], "72h")
        self.assertEqual(configuration["sessions"]["validIfNotUsedFor"], "72h")

    def test_chart_session_limits_can_be_set(self):
        configuration = dex_configuration(
            self.render_dex_chart(
                "sessions.absoluteLifetime=24h",
                "sessions.validIfNotUsedFor=8h",
                typed_values=(
                    "sessions.enabled=true",
                    "sessions.rememberMeCheckedByDefault=false",
                ),
            )
        )

        self.assertEqual(
            configuration["sessions"],
            {
                "absoluteLifetime": "24h",
                "validIfNotUsedFor": "8h",
                "rememberMeCheckedByDefault": False,
            },
        )

    def test_chart_refuses_a_quoted_boolean(self):
        with self.assertRaises(subprocess.CalledProcessError) as error:
            self.render_dex_chart("sessions.enabled=true")

        self.assertIn("sessions.enabled must be a boolean", error.exception.stderr)

    def test_dashboard_chart_logout_url(self):
        default = self.helm("dashboard", DASHBOARD_CHART_DIRECTORY, "kubeflow")
        through_dex = self.helm(
            "dashboard",
            DASHBOARD_CHART_DIRECTORY,
            "kubeflow",
            (f"centralDashboard.logoutUrl={SIGN_OUT_THROUGH_DEX}",),
        )
        component = self.render_component()

        self.assertEqual(
            container_environment(default, "dashboard")["LOGOUT_URL"],
            "/oauth2/sign_out",
        )
        self.assertEqual(
            container_environment(through_dex, "dashboard")["LOGOUT_URL"],
            container_environment(component, "dashboard")["LOGOUT_URL"],
        )


if __name__ == "__main__":
    unittest.main()
