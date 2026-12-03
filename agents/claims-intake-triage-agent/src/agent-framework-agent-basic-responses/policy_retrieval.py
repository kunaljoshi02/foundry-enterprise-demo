"""Foundry IQ GA extractive retrieval; no fallback to a different data boundary."""

import os
from urllib.parse import quote, urlsplit


def retrieval_settings() -> tuple[str, str, str] | None:
    mode = os.environ.get("POLICY_RETRIEVAL_MODE", "search")
    if mode == "search":
        return None
    if mode != "iq":
        raise ValueError("POLICY_RETRIEVAL_MODE must be search or iq.")
    endpoint = os.environ["AZURE_AI_SEARCH_ENDPOINT"].rstrip("/")
    parsed = urlsplit(endpoint)
    if (
        parsed.scheme != "https"
        or not parsed.hostname
        or parsed.username
        or parsed.password
        or parsed.path
        or parsed.query
        or parsed.fragment
    ):
        raise ValueError("AZURE_AI_SEARCH_ENDPOINT must be an HTTPS service origin.")
    names = (
        os.environ["FOUNDRY_IQ_KNOWLEDGE_BASE"],
        os.environ["FOUNDRY_IQ_KNOWLEDGE_SOURCE"],
    )
    if not all(name.strip() for name in names):
        raise ValueError("Foundry IQ knowledge base and source names must not be empty.")
    return endpoint, *names


def retrieval_request(question: str, source: str) -> dict:
    if not question.strip():
        raise ValueError("A policy question is required.")
    return {
        "intents": [{"type": "semantic", "search": question}],
        "retrievalReasoningEffort": {"kind": "minimal"},
        "outputMode": "extractiveData",
        "includeActivity": True,
        "maxRuntimeInSeconds": 30,
        "maxOutputDocuments": 8,
        "maxOutputSizeInTokens": 5000,
        "knowledgeSourceParams": [{
            "knowledgeSourceName": source,
            "kind": "searchIndex",
            "alwaysQuerySource": True,
            "failOnError": True,
            "includeReferences": True,
            "includeReferenceSourceData": True,
        }],
    }


def retrieval_url(endpoint: str, knowledge_base: str) -> str:
    return (
        f"{endpoint}/knowledgebases('{quote(knowledge_base, safe='')}')"
        "/retrieve?api-version=2026-10-01"
    )


def require_evidence(payload: dict) -> dict:
    if not payload.get("references") or not payload.get("response"):
        raise RuntimeError(
            "Foundry IQ returned no cited evidence. Require human review; "
            "do not infer coverage from model knowledge."
        )
    return {key: payload.get(key) for key in ("response", "references", "activity")}
