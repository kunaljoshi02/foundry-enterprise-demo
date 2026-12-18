import argparse
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock

from refresh_demo import (
    CloudError, ROOT, compare_reports, evaluate, knowledge_resources,
    load_cases, output_checks, provision_a2a, provision_iq,
)


class RefreshTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.directory = Path(self.temporary.name)

    def dataset(self, rows):
        path = self.directory / "cases.jsonl"
        path.write_text("\n".join(json.dumps(row) for row in rows), encoding="utf-8")
        return path

    def args(self, dataset):
        return argparse.Namespace(
            dataset=dataset, agent="triage", kind="hosted", serving_version="observed-v1",
            project="https://example.services.ai.azure.com/api/projects/test",
        )

    def completed(self, text):
        return {
            "id": "response-1", "status": "completed",
            "output": [{"type": "message", "role": "assistant",
                        "agent_reference": {"name": "triage", "version": "observed-v1"}, "content": [
                {"type": "output_text", "text": text},
            ]}],
        }

    def test_loads_existing_queries_without_using_generated_candidate_answers(self):
        path = self.dataset([{
            "id": "one", "query": "Synthetic question",
            "candidate_response": "This is not expected ground truth",
        }])
        self.assertEqual(load_cases(path), [{
            "id": "one", "turns": [{"query": "Synthetic question"}],
        }])

    def test_empty_and_duplicate_datasets_fail(self):
        for rows in ([], [{"id": "one", "query": "q"}] * 2):
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                load_cases(self.dataset(rows))

    def test_arithmetic_assertion_detects_seeded_regression(self):
        from refresh_demo import SECTIONS
        text = "\n".join(SECTIONS) + "\nUSD 10,500"
        turn = {"must_match": ["10[,]?500"]}
        self.assertTrue(all(output_checks(text, turn).values()))
        self.assertFalse(all(output_checks(text.replace("10,500", "12,500"), turn).values()))

    def test_completed_output_is_not_release_or_tool_evidence(self):
        from refresh_demo import SECTIONS
        client = Mock()
        client.request.return_value = self.completed("\n".join(SECTIONS))
        report = evaluate(client, self.args(self.dataset([{"id": "one", "query": "q"}])))
        self.assertEqual(report["status"], "output_contract_pass")
        self.assertFalse(report["release_eligible"])
        self.assertEqual(report["scope"], "output_contract_only")
        self.assertEqual(report["version_verified_turns"], 1)

    def test_wrong_or_missing_response_version_fails_and_blocks_history(self):
        for reference in (None, {"name": "triage", "version": "stale-v0"},
                          {"name": "other-agent", "version": "observed-v1"}):
            with self.subTest(reference=reference):
                client = Mock()
                response = self.completed("answer")
                response["output"][0]["agent_reference"] = reference
                client.request.return_value = response
                report = evaluate(client, self.args(self.dataset([{
                    "id": "one", "turns": [{"query": "initial"}, {"query": "correction"}],
                }])))
                self.assertEqual(report["status"], "failed")
                self.assertEqual(report["version_verified_turns"], 0)
                self.assertEqual(report["results"][1]["status"], "blocked_by_prior_turn")
                self.assertEqual(client.request.call_count, 1)

    def test_multiturn_chains_actual_response_ids(self):
        client = Mock()
        client.request.return_value = self.completed("answer")
        report = evaluate(client, self.args(self.dataset([{
            "id": "one", "turns": [{"query": "initial"}, {"query": "correction"}],
        }])))
        self.assertEqual(client.request.call_args_list[1].kwargs["body"]["previous_response_id"], "response-1")
        self.assertEqual(len(report["results"]), 2)

    def test_incomplete_response_blocks_followup_not_passes(self):
        client = Mock()
        client.request.return_value = {"id": "partial", "status": "in_progress", "output": []}
        report = evaluate(client, self.args(self.dataset([{
            "id": "one", "turns": [{"query": "initial"}, {"query": "correction"}],
        }])))
        self.assertEqual(report["status"], "failed")
        self.assertEqual(report["results"][1]["status"], "blocked_by_prior_turn")
        self.assertEqual(client.request.call_count, 1)

    def test_prompt_endpoint_omits_api_version_and_sets_agent_reference(self):
        client = Mock()
        client.request.return_value = self.completed("answer")
        args = self.args(self.dataset([{"id": "one", "query": "q"}]))
        args.kind = "prompt"
        evaluate(client, args)
        _, url = client.request.call_args.args
        self.assertTrue(url.endswith("/openai/v1/responses"))
        self.assertEqual(client.request.call_args.kwargs["body"]["agent_reference"]["name"], "triage")

    def test_iq_plan_does_not_contact_cloud_or_delete_index(self):
        args = argparse.Namespace(search="https://example.search.windows.net", source="s", knowledge_base="kb", apply=False)
        client = Mock()
        plan = provision_iq(client, args)
        self.assertEqual(plan["status"], "plan_only")
        client.request.assert_not_called()
        self.assertNotIn("models", plan["resources"][1])

    def test_iq_existing_configuration_is_not_overwritten(self):
        args = argparse.Namespace(search="https://example.search.windows.net", source="s", knowledge_base="kb", apply=True)
        client = Mock()
        client.request.return_value = {"name": "s", "kind": "other"}
        with self.assertRaises(RuntimeError):
            provision_iq(client, args)
        self.assertEqual(client.request.call_count, 1)
        self.assertEqual(client.request.call_args.args[0], "GET")

    def test_iq_missing_resource_created_conditionally_and_read_back(self):
        args = argparse.Namespace(search="https://example.search.windows.net", source="s", knowledge_base="kb", apply=True)
        source, base = [body for _, body in knowledge_resources(args)]
        client = Mock()
        client.request.side_effect = [CloudError("missing", 404), source, source, base]
        self.assertEqual(provision_iq(client, args)["status"], "configured_not_end_to_end_verified")
        self.assertEqual(client.request.call_args_list[1].args[0], "PUT")
        self.assertEqual(client.request.call_args_list[1].kwargs["headers"], {"If-None-Match": "*"})

    def test_holdout_cases_are_loadable_and_separate(self):
        cases = load_cases(ROOT / "data" / "refresh-holdout.jsonl")
        self.assertEqual(len(cases), 5)
        self.assertEqual(sum(len(c["turns"]) for c in cases), 7)

    def test_comparison_rejects_partial_or_mismatched_runs(self):
        baseline = self.directory / "baseline.json"
        candidate = self.directory / "candidate.json"
        run = {
            "dataset_sha256": "same-dataset", "dataset_turns": 2,
            "results": [{"case": "one", "turn": 1, "status": "output_contract_pass"}],
        }
        baseline.write_text(json.dumps(run))
        candidate.write_text(json.dumps(run))
        with self.assertRaises(ValueError):
            compare_reports(argparse.Namespace(baseline=baseline, candidate=candidate))

    def test_comparison_exposes_regression_and_never_promotes(self):
        baseline = self.directory / "baseline.json"
        candidate = self.directory / "candidate.json"
        run = {
            "dataset_sha256": "same-dataset", "dataset_turns": 1,
            "results": [{
                "case": "one", "turn": 1, "status": "output_contract_pass",
                "latency_seconds": 2.5,
            }],
        }
        baseline.write_text(json.dumps(run))
        run["results"][0]["status"] = "failed"
        candidate.write_text(json.dumps(run))
        report = compare_reports(argparse.Namespace(baseline=baseline, candidate=candidate))
        self.assertEqual(report["comparison"]["candidate"]["failed_turns"], ["one:1"])
        self.assertFalse(report["release_eligible"])

    def test_a2a_patch_preserves_other_protocols_and_existing_card(self):
        client = Mock()
        card = {"description": "Existing specialist", "version": "2.0", "skills": []}
        client.request.side_effect = [
            {"agent_endpoint": {"protocol_configuration": {"invocations": {}}}, "agent_card": card},
            {},
            {"version": "2.0"},
        ]
        args = argparse.Namespace(
            project="https://example.services.ai.azure.com/api/projects/test",
            agent="specialist", apply=True,
        )
        report = provision_a2a(client, args)
        patch_body = client.request.call_args_list[1].kwargs["body"]
        self.assertIn("invocations", patch_body["agent_endpoint"]["protocol_configuration"])
        self.assertEqual(patch_body["agent_card"], card)
        self.assertEqual(report["status"], "card_read_not_invocation_verified")


if __name__ == "__main__":
    unittest.main()
