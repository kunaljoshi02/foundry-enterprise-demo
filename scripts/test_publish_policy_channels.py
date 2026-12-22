import unittest

from publish_policy_channels import channel_endpoint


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


if __name__ == "__main__":
    unittest.main()
