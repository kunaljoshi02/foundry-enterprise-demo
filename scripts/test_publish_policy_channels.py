import unittest
import base64
import json

from publish_policy_channels import channel_endpoint, require_delegated_token


class ChannelEndpointTests(unittest.TestCase):
    def test_adds_only_scoped_activity_and_preserves_direct_access_and_route(self):
        original = {
            "protocols": ["responses", "a2a"],
            "protocol_configuration": {"responses": {}, "a2a": {"custom": True}},
            "authorization_schemes": [{"type": "Entra"}],
            "version_selector": {"version_selection_rules": [{"agent_version": "11"}]},
        }
        updated = channel_endpoint(original)
        self.assertEqual(updated["version_selector"], original["version_selector"])
        self.assertEqual(updated["protocol_configuration"]["a2a"], {"custom": True})
        self.assertEqual(updated["authorization_schemes"], [{"type": "Entra"}, {"type": "BotServiceRbac"}])
        self.assertTrue(updated["protocol_configuration"]["activity"]["enable_m365_public_endpoint"])
        self.assertNotIn("activity", original["protocols"])
        self.assertEqual(channel_endpoint(updated), updated)

    def test_rejects_tenant_scheme_instead_of_silently_broadening_access(self):
        with self.assertRaises(ValueError):
            channel_endpoint({"authorization_schemes": [{"type": "BotServiceTenant"}]})

    def test_requires_existing_direct_client_authorization(self):
        with self.assertRaises(ValueError):
            channel_endpoint({})

    def test_catalog_identity_rejects_application_only_and_wrong_tenant_tokens(self):
        tenant = "48640a7a-0e09-4f2d-87c1-d483b3c9519d"
        for claims in (
            {"tid": tenant, "idtyp": "app"},
            {"tid": tenant},
            {"tid": "other", "scp": "user_impersonation"},
        ):
            token = "header." + base64.urlsafe_b64encode(json.dumps(claims).encode()).decode().rstrip("=") + ".signature"
            with self.assertRaises(ValueError):
                require_delegated_token(token)
        claims = {"tid": tenant, "scp": "user_impersonation"}
        token = "header." + base64.urlsafe_b64encode(json.dumps(claims).encode()).decode().rstrip("=") + ".signature"
        require_delegated_token(token)


if __name__ == "__main__":
    unittest.main()
