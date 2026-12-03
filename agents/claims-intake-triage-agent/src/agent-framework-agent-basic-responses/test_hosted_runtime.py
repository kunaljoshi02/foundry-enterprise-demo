import asyncio
import importlib
import json
import os
import unittest
from unittest.mock import AsyncMock, Mock, patch


class HostedRuntimeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with patch.dict(os.environ, {
            "TOOLBOX_ENDPOINT": "https://example.services.ai.azure.com/toolboxes/test/mcp",
            "ADJUDICATOR_A2A_URL": "https://example.services.ai.azure.com/agents/test/endpoint/protocols/a2a",
            "APPLICATIONINSIGHTS_CONNECTION_STRING": "",
        }):
            cls.runtime = importlib.import_module("main")

    def test_candidate_model_instructions_and_tools_reach_actual_agent_construction(self):
        candidate = {
            "model": "candidate-deployment",
            "instructions": "Candidate instructions for the isolated synthetic test.",
            "temperature": 0.2,
            "tools": [{
                "type": "function",
                "function": {
                    "name": "adjudicate_claim",
                    "description": "Candidate specialist description.",
                },
            }],
        }
        server = Mock()
        server.run_async = AsyncMock()
        original_doc = self.runtime.adjudicate_claim.__doc__
        try:
            with (
                patch.dict(os.environ, {
                    "OPTIMIZATION_CONFIG": json.dumps(candidate),
                    "FOUNDRY_PROJECT_ENDPOINT": "https://example.services.ai.azure.com/api/projects/test",
                    "AZURE_AI_MODEL_DEPLOYMENT_NAME": "must-not-override-candidate",
                    "POLICY_RETRIEVAL_MODE": "search",
                }),
                patch.object(self.runtime, "FoundryChatClient") as client,
                patch.object(self.runtime, "FoundryToolbox"),
                patch.object(self.runtime, "Agent") as agent,
                patch.object(self.runtime, "ResponsesHostServer", return_value=server),
            ):
                asyncio.run(self.runtime.main())
                self.assertEqual(client.call_args.kwargs["model"], "candidate-deployment")
                self.assertIn(candidate["instructions"], agent.call_args.kwargs["instructions"])
                self.assertEqual(agent.call_args.kwargs["default_options"]["temperature"], 0.2)
                self.assertEqual(self.runtime.adjudicate_claim.__doc__, "Candidate specialist description.")
                server.run_async.assert_awaited_once()
        finally:
            self.runtime.adjudicate_claim.__doc__ = original_doc
            if hasattr(self.runtime.adjudicate_claim, "description"):
                del self.runtime.adjudicate_claim.description

    def test_missing_configuration_is_startup_failure(self):
        with patch.object(self.runtime, "load_config", return_value=None):
            with self.assertRaises(RuntimeError):
                asyncio.run(self.runtime.main())

    def test_skill_rpc_error_and_empty_content_are_not_success_strings(self):
        for result in ({"error": {"code": -32000}}, {"result": {"contents": []}}):
            http = Mock()
            http.post = AsyncMock(return_value=Mock(json=Mock(return_value=result)))
            context = AsyncMock()
            context.__aenter__.return_value = http
            with (
                self.subTest(result=result),
                patch.object(self.runtime, "_credential") as credential,
                patch.object(self.runtime.httpx, "AsyncClient", return_value=context),
            ):
                credential.get_token.return_value.token = "synthetic-test-token"
                with self.assertRaises(RuntimeError):
                    asyncio.run(self.runtime.load_insurance_skill("claims-tone"))

    def test_native_a2a_uses_v1_without_fallback(self):
        response = Mock(status_code=200)
        response.json.return_value = {"result": {"task": {
            "status": {"state": "TASK_STATE_COMPLETED"},
            "artifacts": [{"parts": [{"text": "Indicative only; human review required."}]}],
        }}}
        http = Mock(post=AsyncMock(return_value=response))
        context = AsyncMock()
        context.__aenter__.return_value = http
        with (
            patch.object(self.runtime, "_credential") as credential,
            patch.object(self.runtime.httpx, "AsyncClient", return_value=context),
        ):
            credential.get_token.return_value.token = "synthetic-test-token"
            self.assertIn("Indicative", asyncio.run(self.runtime.adjudicate_claim("Synthetic claim")))
            self.assertEqual(http.post.await_count, 1)
            self.assertEqual(http.post.call_args.kwargs["headers"]["A2A-Version"], "1.0")
            self.assertEqual(http.post.call_args.kwargs["json"]["method"], "SendMessage")

    def test_only_exact_unsupported_error_uses_completed_responses_fallback(self):
        for error, fallback_expected in (
            ({"data": {"reason": "HOSTED_AGENT_NOT_SUPPORTED"}}, True),
            ({"data": {"code": "Unauthorized"}}, False),
        ):
            unsupported = Mock(status_code=200)
            unsupported.json.return_value = {"error": error}
            fallback = Mock(status_code=200)
            fallback.json.return_value = {
                "status": "completed", "id": "test-response",
                "output": [{"type": "message", "role": "assistant", "content": [
                    {"type": "output_text", "text": "Conditional coverage recommendation"},
                ]}],
            }
            http = Mock(post=AsyncMock(side_effect=[unsupported, fallback]))
            context = AsyncMock()
            context.__aenter__.return_value = http
            with (
                self.subTest(error=error),
                patch.object(self.runtime, "_credential") as credential,
                patch.object(self.runtime.httpx, "AsyncClient", return_value=context),
            ):
                credential.get_token.return_value.token = "synthetic-test-token"
                if fallback_expected:
                    self.assertIn("Conditional", asyncio.run(self.runtime.adjudicate_claim("Synthetic")))
                    self.assertEqual(http.post.await_count, 2)
                    self.assertIn("/protocols/openai/responses", http.post.call_args.args[0])
                else:
                    with self.assertRaises(RuntimeError):
                        asyncio.run(self.runtime.adjudicate_claim("Synthetic"))
                    self.assertEqual(http.post.await_count, 1)


if __name__ == "__main__":
    unittest.main()
