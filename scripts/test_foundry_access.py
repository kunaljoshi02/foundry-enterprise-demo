from copy import deepcopy
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import Mock, patch

from foundry_access import AccessRestorationError, restore_access, run_with_public_access
from refresh_demo import ACCOUNT_ID, credential_scope, deploy_gateway_advisor, preflight


class PublicAccessTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.journal = Path(temporary.name) / "access.json"
        self.properties = {
            "publicNetworkAccess": "Disabled", "disableLocalAuth": True,
            "networkAcls": {"defaultAction": "Deny", "ipRules": []},
            "privateEndpointConnections": [{"id": "existing-private-endpoint"}],
        }
        self.patches = []
        self.client = Mock()
        self.client.request.side_effect = self.request

    def request(self, method, url, *, body=None):
        if method == "PATCH":
            self.patches.append(deepcopy(body))
            self.properties.update(body["properties"])
        return {"properties": deepcopy(self.properties)}

    @patch("foundry_access.subprocess.run")
    def test_success_only_toggles_account_public_flag_and_restores(self, run):
        run_with_public_access(self.client, ACCOUNT_ID, self.journal, ["python", "deploy.py"])
        self.assertEqual(self.patches, [
            {"properties": {"publicNetworkAccess": "Enabled"}},
            {"properties": {"publicNetworkAccess": "Disabled"}},
        ])
        self.assertTrue(json.loads(self.journal.read_text())["restored"])
        run.assert_called_once_with(["python", "deploy.py"], check=True, shell=False, timeout=900)
        self.assertEqual(self.properties["networkAcls"]["defaultAction"], "Deny")

    @patch("foundry_access.subprocess.run", side_effect=subprocess.CalledProcessError(1, ["python"]))
    def test_failed_command_restores_before_propagating_failure(self, run):
        with self.assertRaises(subprocess.CalledProcessError):
            run_with_public_access(self.client, ACCOUNT_ID, self.journal, ["python"])
        self.assertEqual(self.properties["publicNetworkAccess"], "Disabled")

    @patch("foundry_access.subprocess.run", side_effect=subprocess.TimeoutExpired(["python"], 900))
    def test_command_timeout_restores_access(self, run):
        with self.assertRaises(subprocess.TimeoutExpired):
            run_with_public_access(self.client, ACCOUNT_ID, self.journal, ["python"])
        self.assertEqual(self.properties["publicNetworkAccess"], "Disabled")

    @patch("foundry_access.subprocess.run")
    def test_uncertain_open_failure_still_attempts_restoration(self, run):
        def uncertain(method, url, *, body=None):
            response = self.request(method, url, body=body)
            if method == "PATCH" and body["properties"]["publicNetworkAccess"] == "Enabled":
                raise RuntimeError("Lost response after account accepted the patch")
            return response
        self.client.request.side_effect = uncertain
        with self.assertRaises(RuntimeError):
            run_with_public_access(self.client, ACCOUNT_ID, self.journal, ["python"])
        self.assertEqual(self.properties["publicNetworkAccess"], "Disabled")
        run.assert_not_called()

    @patch("foundry_access.subprocess.run")
    def test_existing_journal_cannot_be_overwritten(self, run):
        self.journal.write_text("original recovery evidence")
        with self.assertRaises(FileExistsError):
            run_with_public_access(self.client, ACCOUNT_ID, self.journal, ["python"])
        self.assertEqual(self.journal.read_text(), "original recovery evidence")
        self.assertFalse(self.patches)
        run.assert_not_called()

    @patch("foundry_access.subprocess.run")
    def test_key_auth_account_is_not_exposed(self, run):
        self.properties["disableLocalAuth"] = False
        with self.assertRaises(RuntimeError):
            run_with_public_access(self.client, ACCOUNT_ID, self.journal, ["python"])
        self.assertFalse(self.patches)
        self.assertFalse(self.journal.exists())
        run.assert_not_called()

    @patch("foundry_access.subprocess.run")
    def test_external_auth_change_does_not_prevent_closing_public_access(self, run):
        run.side_effect = lambda *a, **k: self.properties.update(disableLocalAuth=False)
        with self.assertRaises(AccessRestorationError):
            run_with_public_access(self.client, ACCOUNT_ID, self.journal, ["python"])
        self.assertEqual(self.properties["publicNetworkAccess"], "Disabled")
        self.assertFalse(self.properties["disableLocalAuth"])

    @patch("foundry_access.subprocess.run")
    def test_recovery_is_idempotent_and_rejects_wrong_account(self, run):
        run_with_public_access(self.client, ACCOUNT_ID, self.journal, ["python"])
        self.properties["publicNetworkAccess"] = "Enabled"
        self.assertEqual(restore_access(self.client, ACCOUNT_ID, self.journal)["status"], "original_access_restored")
        calls = len(self.patches)
        restore_access(self.client, ACCOUNT_ID, self.journal)
        self.assertEqual(len(self.patches), calls)
        with self.assertRaises(ValueError):
            restore_access(self.client, ACCOUNT_ID + "-other", self.journal)
        self.assertEqual(len(self.patches), calls)

    @patch("foundry_access.subprocess.run")
    def test_restore_failure_is_explicit_not_success(self, run):
        def cannot_restore(method, url, *, body=None):
            if method == "PATCH" and body["properties"]["publicNetworkAccess"] == "Disabled":
                raise RuntimeError("ARM unavailable")
            return self.request(method, url, body=body)
        self.client.request.side_effect = cannot_restore
        with self.assertRaisesRegex(AccessRestorationError, "URGENT"):
            run_with_public_access(self.client, ACCOUNT_ID, self.journal, ["python"])
        self.assertFalse(json.loads(self.journal.read_text())["restored"])

    def test_empty_command_and_non_account_ids_are_rejected(self):
        with self.assertRaises(ValueError):
            run_with_public_access(self.client, ACCOUNT_ID, self.journal, [])
        self.client.request.reset_mock()
        with self.assertRaises(ValueError):
            run_with_public_access(self.client, ACCOUNT_ID + "/projects/test", self.journal, ["python"])
        self.client.request.assert_not_called()

    @patch("foundry_access.subprocess.run")
    def test_single_ip_window_restores_firewall_without_enabling_all_networks(self, run):
        baseline = deepcopy(self.properties["networkAcls"])
        def verify_window(*args, **kwargs):
            self.assertEqual(self.properties["publicNetworkAccess"], "Enabled")
            self.assertEqual(self.properties["networkAcls"]["defaultAction"], "Deny")
            self.assertEqual(self.properties["networkAcls"]["ipRules"], [{"value": "8.8.8.8"}])
        run.side_effect = verify_window
        run_with_public_access(self.client, ACCOUNT_ID, self.journal, ["python"], allow_ip="8.8.8.8")
        self.assertEqual(self.properties["networkAcls"], baseline)
        self.assertEqual(self.properties["publicNetworkAccess"], "Disabled")

    @patch("foundry_access.subprocess.run")
    def test_preexisting_ip_rule_is_not_removed(self, run):
        rule = {"value": "8.8.8.8"}
        self.properties["networkAcls"]["ipRules"].append(rule)
        run_with_public_access(self.client, ACCOUNT_ID, self.journal, ["python"], allow_ip="8.8.8.8")
        self.assertEqual(self.properties["networkAcls"]["ipRules"], [rule])
        self.assertIsNone(json.loads(self.journal.read_text())["added_ip_rule"])

    @patch("foundry_access.subprocess.run")
    def test_external_firewall_rule_is_preserved_and_reported_after_closing(self, run):
        external = {"value": "1.1.1.1"}
        run.side_effect = lambda *a, **k: self.properties["networkAcls"]["ipRules"].append(external)
        with self.assertRaises(AccessRestorationError):
            run_with_public_access(self.client, ACCOUNT_ID, self.journal, ["python"], allow_ip="8.8.8.8")
        self.assertEqual(self.properties["publicNetworkAccess"], "Disabled")
        self.assertEqual(self.properties["networkAcls"]["ipRules"], [external])

    def test_ip_allowance_rejects_private_multicast_ipv6_and_ranges_before_any_cloud_call(self):
        for value in ("10.0.0.1", "224.0.0.1", "2001:4860:4860::8888", "8.8.8.0/24"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                run_with_public_access(self.client, ACCOUNT_ID, self.journal, ["python"], allow_ip=value)
        self.client.request.assert_not_called()

    @patch("foundry_access.subprocess.run")
    def test_malformed_external_firewall_still_closes_and_verifies_public_access(self, run):
        for index, value in enumerate((None, {}, {"defaultAction": "Deny", "ipRules": None})):
            with self.subTest(firewall=value):
                self.properties["networkAcls"] = {"defaultAction": "Deny", "ipRules": []}
                journal = self.journal.with_name(f"malformed-{index}.json")
                run.side_effect = lambda *a, **k: self.properties.update(networkAcls=deepcopy(value))
                with self.assertRaises(AccessRestorationError) as error:
                    run_with_public_access(self.client, ACCOUNT_ID, journal, ["python"], allow_ip="8.8.8.8")
                self.assertIn("firewall rules need manual review", str(error.exception.__cause__))
                self.assertEqual(self.properties["publicNetworkAccess"], "Disabled")
                self.assertEqual(self.client.request.call_args.args[0], "GET")
                self.assertFalse(json.loads(journal.read_text())["restored"])


class GatewayAdvisorTests(unittest.TestCase):
    def setUp(self):
        import argparse
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.args = argparse.Namespace(
            connection="demo-model-gateway", alias="insurance-chat", apply=True,
            integration_confirmed=True, previous_serving_version="7",
            output=Path(temporary.name) / "gateway.json",
            project="https://example.services.ai.azure.com/api/projects/test",
        )
        self.client = Mock()
        self.desired = None
        self.probe_status = "completed"
        self.client.request.side_effect = self.request

    def request(self, method, url, *, body=None):
        if method == "GET" and "/versions/7?" in url:
            return {"version": "7", "definition": {"kind": "prompt", "model": "legacy/model"}}
        if url.endswith("/openai/v1/responses"):
            return {"id": "probe-1", "status": self.probe_status, "output": [{
                "type": "message", "role": "assistant", "content": [{"type": "output_text", "text": "READY"}],
            }]}
        if method == "POST":
            self.desired = body
            return {"version": "8"}
        return self.desired

    def test_plan_needs_no_client_and_keeps_source_definition_unchanged(self):
        self.args.apply = False
        result = deploy_gateway_advisor(None, self.args)
        self.assertEqual(result["status"], "plan_only")
        self.assertEqual(result["model"], "demo-model-gateway/insurance-chat")

    def test_requires_rollout_confirmation_and_previous_version_before_any_call(self):
        self.args.integration_confirmed = False
        with self.assertRaises(ValueError):
            deploy_gateway_advisor(self.client, self.args)
        self.client.request.assert_not_called()

    def test_failed_model_probe_does_not_create_agent_version(self):
        self.probe_status = "failed"
        with self.assertRaises(RuntimeError):
            deploy_gateway_advisor(self.client, self.args)
        self.assertIsNone(self.desired)
        self.assertFalse(self.args.output.with_name("gateway-rollback.json").exists())

    def test_rollback_precedes_creation_and_configuration_is_read_back(self):
        result = deploy_gateway_advisor(self.client, self.args)
        self.assertEqual(result["status"], "version_created_serving_route_not_verified")
        saved = json.loads(Path(result["rollback_file"]).read_text())
        self.assertEqual(saved["definition"]["model"], "legacy/model")
        self.assertEqual(self.desired["definition"]["model"], "demo-model-gateway/insurance-chat")
        self.assertTrue(self.desired["definition"]["tools"])
        self.assertIn("/versions/8?", self.client.request.call_args.args[1])

    def test_differing_read_back_is_failure(self):
        original = self.request
        self.client.request.side_effect = lambda method, url, **kw: (
            {"definition": {"model": "wrong/model"}} if "/versions/8?" in url
            else original(method, url, **kw)
        )
        with self.assertRaisesRegex(RuntimeError, "differs"):
            deploy_gateway_advisor(self.client, self.args)

    def test_arm_uses_its_own_token_scope_and_unknown_origins_are_rejected(self):
        self.assertEqual(credential_scope("https://management.azure.com/resource"), "https://management.azure.com/.default")
        self.assertEqual(credential_scope(self.args.project), "https://ai.azure.com/.default")
        for url in ("http://management.azure.com", "https://management.azure.com.evil.example", "https://example.com"):
            with self.subTest(url=url), self.assertRaises(ValueError):
                credential_scope(url)

    def test_foundry_only_preflight_does_not_probe_or_claim_private_search(self):
        self.args.foundry_only = True
        self.client.request.side_effect = None
        self.client.request.return_value = {"default_version": "7"}
        result = preflight(self.client, self.args)
        self.assertEqual(result["status"], "foundry_metadata_read")
        self.assertEqual(result["scope"], "foundry_metadata_only")
        self.assertEqual(result["search_index"], "not_checked_private_dependency")
        self.assertFalse(result["private_network_verified"])
        self.assertTrue(all("/agents/" in call.args[1] for call in self.client.request.call_args_list))

    def test_foundry_only_preflight_preserves_access_denials_as_blocked(self):
        from refresh_demo import CloudError
        self.args.foundry_only = True
        self.client.request.side_effect = CloudError("Denied", 403)
        self.assertEqual(preflight(self.client, self.args)["status"], "blocked")


if __name__ == "__main__":
    unittest.main()
