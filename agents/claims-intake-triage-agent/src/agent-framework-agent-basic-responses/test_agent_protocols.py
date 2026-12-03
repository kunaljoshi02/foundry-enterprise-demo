import unittest

from agent_protocols import (
    build_a2a_request,
    extract_a2a_text,
    extract_responses_text,
    is_hosted_agent_a2a_unsupported,
    responses_url_from_a2a_url,
    require_a2a_success,
)


class AgentProtocolTests(unittest.TestCase):
    def test_builds_blocking_single_turn_v1_request(self):
        request = build_a2a_request("Synthetic claim L-2044")
        self.assertEqual(request["method"], "SendMessage")
        self.assertEqual(request["params"]["message"]["role"], "ROLE_USER")
        self.assertEqual(request["params"]["message"]["parts"], [{"text": "Synthetic claim L-2044"}])
        self.assertFalse(request["params"]["configuration"]["returnImmediately"])
        self.assertNotIn("contextId", request["params"]["message"])
        self.assertNotIn("taskId", request["params"]["message"])

    def test_extracts_v1_task_result(self):
        envelope = {"result": {"task": {
            "status": {"state": "TASK_STATE_COMPLETED"},
            "artifacts": [{"parts": [{"text": "conditional recommendation"}]}],
        }}}
        self.assertEqual(require_a2a_success(envelope), "conditional recommendation")

    def test_rejects_failed_and_incomplete_tasks_even_with_artifacts(self):
        for state in ("failed", "working", "input-required", "TASK_STATE_FAILED"):
            with self.subTest(state=state), self.assertRaises(RuntimeError):
                require_a2a_success({"result": {"task": {
                    "status": {"state": state},
                    "artifacts": [{"parts": [{"text": "not a completed decision"}]}],
                }}})

    def test_rejects_jsonrpc_error_on_http_success(self):
        with self.assertRaises(RuntimeError):
            require_a2a_success({"error": {"code": -32099}})

    def test_identifies_v1_unsupported_reason(self):
        self.assertTrue(is_hosted_agent_a2a_unsupported({
            "data": {"reason": "HOSTED_AGENT_NOT_SUPPORTED"},
        }))

    def test_does_not_extract_user_input_as_assistant_output(self):
        self.assertIsNone(extract_responses_text({"output": [{
            "type": "message", "role": "user",
            "content": [{"type": "input_text", "text": "not an answer"}],
        }]}))

    def test_extracts_a2a_artifact_text(self):
        result = {
            "artifacts": [
                {"parts": [{"kind": "text", "text": "final decision"}]}
            ]
        }

        self.assertEqual(extract_a2a_text(result), "final decision")

    def test_extracts_direct_a2a_message_text(self):
        result = {"kind": "message", "parts": [{"kind": "text", "text": "reply"}]}

        self.assertEqual(extract_a2a_text(result), "reply")

    def test_extracts_a2a_status_message_text(self):
        result = {
            "status": {
                "state": "completed",
                "message": {"parts": [{"kind": "text", "text": "status reply"}]},
            }
        }

        self.assertEqual(extract_a2a_text(result), "status reply")

    def test_extracts_latest_agent_history_message(self):
        result = {
            "history": [
                {"role": "agent", "parts": [{"kind": "text", "text": "older"}]},
                {"role": "user", "parts": [{"kind": "text", "text": "question"}]},
                {"role": "agent", "parts": [{"kind": "text", "text": "latest"}]},
            ]
        }

        self.assertEqual(extract_a2a_text(result), "latest")

    def test_extracts_responses_assistant_output(self):
        response = {
            "output": [
                {"type": "tool_call", "name": "search"},
                {
                    "type": "message",
                    "role": "assistant",
                    "content": [{"type": "output_text", "text": "covered"}],
                },
            ]
        }

        self.assertEqual(extract_responses_text(response), "covered")

    def test_identifies_hosted_agent_a2a_error(self):
        error = {
            "code": -32099,
            "data": {"code": "HostedAgentNotSupported"},
        }

        self.assertTrue(is_hosted_agent_a2a_unsupported(error))

    def test_builds_responses_url(self):
        a2a_url = (
            "https://example.test/api/projects/demo/agents/adjudicator/"
            "endpoint/protocols/a2a?api-version=v1"
        )

        self.assertEqual(
            responses_url_from_a2a_url(a2a_url),
            "https://example.test/api/projects/demo/agents/adjudicator/"
            "endpoint/protocols/openai/responses?api-version=v1",
        )


if __name__ == "__main__":
    unittest.main()
