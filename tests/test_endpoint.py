import os
import unittest

from bench import endpoint


class RouteTest(unittest.TestCase):
    def test_defaults_to_anthropic_with_no_gateway(self):
        route = endpoint.route({})

        expected = {
            "provider": "anthropic",
            "region": None,
            "gateway": False,
            "provider_auth_skipped": False,
            "proxied": False,
        }
        self.assertEqual(route, expected)

    def test_reads_the_process_environment(self):
        self.assertIn(endpoint.route(os.environ)["provider"], endpoint.PROVIDERS)

    def test_detects_bedrock_region_and_gateway_from_the_environment(self):
        environ = {
            "CLAUDE_CODE_USE_BEDROCK": "1",
            "AWS_REGION": "eu-west-2",
            "ANTHROPIC_BEDROCK_BASE_URL": "https://gateway.example/bedrock",
            "CLAUDE_CODE_SKIP_BEDROCK_AUTH": "true",
        }

        route = endpoint.route(environ)

        self.assertEqual((route["provider"], route["region"]), ("bedrock", "eu-west-2"))
        self.assertTrue(route["gateway"])
        self.assertTrue(route["provider_auth_skipped"])

    def test_arguments_override_the_environment(self):
        environ = {"CLAUDE_CODE_USE_VERTEX": "1", "CLOUD_ML_REGION": "global"}

        route = endpoint.route(environ, "bedrock", "us-east-1")

        self.assertEqual((route["provider"], route["region"]), ("bedrock", "us-east-1"))

    def test_drops_a_region_that_is_not_a_plain_region_name(self):
        route = endpoint.route({}, "vertex", "projects/example/locations/x")

        self.assertIsNone(route["region"])

    def test_never_holds_the_gateway_address(self):
        environ = {"ANTHROPIC_BASE_URL": "https://gateway.example/v1"}

        self.assertNotIn("example", str(endpoint.route(environ)))


class AddressTest(unittest.TestCase):
    def address(self, environ, provider, region=None):
        return endpoint.address(environ, endpoint.route(environ, provider, region))

    def test_uses_the_base_url_override_when_set(self):
        environ = {"ANTHROPIC_BASE_URL": "http://gateway.example:8080/v1"}

        self.assertEqual(
            self.address(environ, "anthropic"), ("gateway.example", 8080, False)
        )

    def test_builds_provider_defaults_from_the_region(self):
        cases = {
            ("anthropic", None): "api.anthropic.com",
            ("bedrock", "eu-west-2"): "bedrock-runtime.eu-west-2.amazonaws.com",
            ("vertex", "global"): "aiplatform.googleapis.com",
            ("vertex", "europe-west1"): "europe-west1-aiplatform.googleapis.com",
        }
        for (provider, region), host in cases.items():
            with self.subTest(provider=provider, region=region):
                self.assertEqual(self.address({}, provider, region), (host, 443, True))

    def test_has_no_address_for_a_cloud_provider_without_a_region(self):
        self.assertIsNone(self.address({}, "bedrock"))

    def test_does_not_measure_through_a_proxy(self):
        environ = {"HTTPS_PROXY": "http://proxy.example:3128"}

        self.assertIsNone(endpoint.measure(environ, endpoint.route(environ)))
