import os
import unittest
from unittest.mock import patch

from policy_retrieval import require_evidence, retrieval_request, retrieval_settings


class PolicyRetrievalTests(unittest.TestCase):
    def test_default_preserves_existing_search_path(self):
        with patch.dict(os.environ, {}, clear=True):
            self.assertIsNone(retrieval_settings())

    def test_iq_cannot_silently_run_with_partial_configuration(self):
        with patch.dict(os.environ, {"POLICY_RETRIEVAL_MODE": "iq"}, clear=True):
            with self.assertRaises(KeyError):
                retrieval_settings()

    def test_invalid_mode_is_not_search_fallback(self):
        with patch.dict(os.environ, {"POLICY_RETRIEVAL_MODE": "typo"}, clear=True):
            with self.assertRaises(ValueError):
                retrieval_settings()

    def test_minimal_iq_uses_intents_not_model_planning_messages(self):
        request = retrieval_request("What wording applies to water escape?", "policy-source")
        self.assertIn("intents", request)
        self.assertNotIn("messages", request)
        self.assertTrue(request["knowledgeSourceParams"][0]["failOnError"])

    def test_uncited_content_does_not_count_as_evidence(self):
        for payload in ({}, {"response": [{"text": "unsupported assertion"}]}):
            with self.subTest(payload=payload), self.assertRaises(RuntimeError):
                require_evidence(payload)


if __name__ == "__main__":
    unittest.main()
