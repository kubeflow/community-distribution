#!/usr/bin/env python3
"""Render the session lifetime values of the Dex and OAuth2 Proxy charts.

The Helm and Kustomize comparison keeps the chart defaults, so it never renders
a nonempty session.cookieRefresh or nondefault Dex expiry values. These tests
render both and check that the container arguments and the Dex expiry block
change as the chart documentation describes.
"""

import os
import subprocess
import tempfile
import unittest
from pathlib import Path

import yaml

ROOT_DIRECTORY = Path(__file__).resolve().parents[1]
DEX_CHART_DIRECTORY = ROOT_DIRECTORY / "common" / "dex" / "helm"
OAUTH2_PROXY_CHART_DIRECTORY = ROOT_DIRECTORY / "common" / "oauth2-proxy" / "helm"
HELM_BINARY = os.environ.get("HELM_BINARY", "helm")
# Both charts refuse to render while their placeholder credentials are in
# place, so every render supplies real-shaped ones first.
DEX_CREDENTIALS = (
    "oidcClient.secret=pUBnBOY80SnXgjibTYM9ZWNzY2xreNGQok",
    "staticPassword.hash=$2y$12$4K/VkmDd1q1Orb3xAt82zu8gk7Ad6ReFR4LCP9UeYE90NLiN9Df72",
)
OAUTH2_PROXY_CREDENTIALS = (
    "credentials.clientSecret=pUBnBOY80SnXgjibTYM9ZWNzY2xreNGQok",
    "credentials.cookieSecret=0123456789abcdef0123456789abcdef",
)


class SessionLifetimeHelmTest(unittest.TestCase):
    def render(self, release, chart_directory, namespace, values, *, typed_values=()):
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

    def render_oauth2_proxy_arguments(self, *values, typed_values=()):
        manifests = self.render(
            "oauth2-proxy",
            OAUTH2_PROXY_CHART_DIRECTORY,
            "oauth2-proxy",
            OAUTH2_PROXY_CREDENTIALS + values,
            typed_values=typed_values,
        )
        deployment = next(
            manifest
            for manifest in manifests
            if manifest.get("kind") == "Deployment"
            and manifest["metadata"]["name"] == "oauth2-proxy"
        )
        container = deployment["spec"]["template"]["spec"]["containers"][0]
        return container["args"]

    def render_dex_expiry(self, *values):
        manifests = self.render(
            "dex", DEX_CHART_DIRECTORY, "auth", DEX_CREDENTIALS + values
        )
        config_map = next(
            manifest
            for manifest in manifests
            if manifest.get("kind") == "ConfigMap"
            and manifest["metadata"]["name"] == "dex"
        )
        return yaml.safe_load(config_map["data"]["config.yaml"])["expiry"]

    def test_cookie_refresh_argument_is_absent_by_default(self):
        """Empty keeps cookie_refresh from the configuration file (59m)."""
        arguments = self.render_oauth2_proxy_arguments()

        self.assertFalse(
            [
                argument
                for argument in arguments
                if argument.startswith("--cookie-refresh")
            ]
        )

    def test_cookie_refresh_argument_is_rendered_when_set(self):
        arguments = self.render_oauth2_proxy_arguments("session.cookieRefresh=29m")

        self.assertEqual(
            [
                argument
                for argument in arguments
                if argument.startswith("--cookie-refresh")
            ],
            ["--cookie-refresh=29m"],
        )

    def test_cookie_refresh_argument_preserves_zero(self):
        for values, typed_values in [
            (("session.cookieRefresh=0",), ()),
            ((), ("session.cookieRefresh=0",)),
        ]:
            with self.subTest(typed_values=typed_values):
                arguments = self.render_oauth2_proxy_arguments(
                    *values, typed_values=typed_values
                )
                self.assertEqual(
                    [
                        argument
                        for argument in arguments
                        if argument.startswith("--cookie-refresh")
                    ],
                    ["--cookie-refresh=0"],
                )

    def test_cookie_refresh_argument_is_absent_for_null(self):
        arguments = self.render_oauth2_proxy_arguments(
            typed_values=("session.cookieRefresh=null",)
        )
        self.assertFalse(
            any(argument.startswith("--cookie-refresh") for argument in arguments)
        )

    def test_dex_expiry_defaults(self):
        self.assertEqual(
            self.render_dex_expiry(),
            {
                "idTokens": "1h",
                "refreshTokens": {"absoluteLifetime": "168h", "reuseInterval": "60s"},
            },
        )

    def test_dex_expiry_follows_nondefault_values(self):
        expiry = self.render_dex_expiry(
            "config.idTokenLifetime=30m",
            "config.refreshTokenAbsoluteLifetime=72h",
            "config.refreshTokenReuseInterval=30s",
        )

        self.assertEqual(
            expiry,
            {
                "idTokens": "30m",
                "refreshTokens": {"absoluteLifetime": "72h", "reuseInterval": "30s"},
            },
        )


if __name__ == "__main__":
    unittest.main()
