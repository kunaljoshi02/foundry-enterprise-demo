"""Additive Foundry refresh operations. Mutations require --apply; no network bypass."""

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import statistics
import subprocess
import sys
import time
from urllib.parse import quote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
PROJECT = "https://aifoundrydemo3zbz.services.ai.azure.com/api/projects/insurance3zbz"
SEARCH = "https://aifoundrydemo3zbzsearch.search.windows.net"
SEARCH_API = "2026-10-01"
SECTIONS = (
    "Triage Summary", "Extracted Entities", "Red Flags", "Routing Decision",
    "Adjudicator Findings", "Recommended Next Actions",
)
AGENTS = (
    "claims-intake-triage-agent", "coverage-settlement-adjudicator",
    "policy-coverage-advisor", "underwriting-risk-summarizer",
)


class CloudError(RuntimeError):
    def __init__(self, message, status=None):
        super().__init__(message)
        self.status = status


class Client:
    def __init__(self):
        import httpx
        from azure.identity import DefaultAzureCredential

        self.credential = DefaultAzureCredential()
        self.http = httpx.Client(timeout=180, follow_redirects=False)

    def request(self, method, url, *, body=None, headers=None):
        import httpx
        from azure.core.exceptions import ClientAuthenticationError

        parsed = urlsplit(url)
        scope = (
            "https://search.azure.com/.default"
            if parsed.hostname.endswith(".search.windows.net")
            else "https://ai.azure.com/.default"
        )
        try:
            token = self.credential.get_token(scope).token
        except ClientAuthenticationError as exc:
            raise CloudError("Azure authentication is required on the execution host.", 401) from exc
        try:
            response = self.http.request(
                method, url, json=body,
                headers={"Authorization": f"Bearer {token}", **(headers or {})},
            )
        except httpx.RequestError as exc:
            raise CloudError(f"{method} {parsed.path}: network request failed.") from exc
        if not response.is_success:
            raise CloudError(
                f"{method} {parsed.path}: HTTP {response.status_code}.",
                response.status_code,
            )
        return response.json() if response.content else {}

    def close(self):
        self.http.close()
        self.credential.close()


def endpoint(value, suffix):
    parsed = urlsplit(value)
    if (
        parsed.scheme != "https"
        or not parsed.hostname
        or not parsed.hostname.endswith(suffix)
        or parsed.username or parsed.password or parsed.query or parsed.fragment
    ):
        raise ValueError(f"Expected an HTTPS Azure endpoint ending in {suffix}.")
    return value.rstrip("/")


def digest(value):
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def git_revision():
    return subprocess.check_output(
        ["git", "-C", str(ROOT), "rev-parse", "HEAD"], text=True
    ).strip()


def knowledge_resources(args):
    source = {
        "name": args.source,
        "kind": "searchIndex",
        "searchIndexParameters": {
            "searchIndexName": "contoso-policy-wordings",
            "semanticConfigurationName": "sem-cfg",
            "searchFields": [{"name": "title"}, {"name": "content"}],
            "sourceDataFields": [
                {"name": name} for name in
                ("id", "product", "policy_form", "section_ref", "title", "content")
            ],
        },
    }
    base = {
        "name": args.knowledge_base,
        "knowledgeSources": [{"name": args.source}],
        "retrievalReasoningEffort": {"kind": "minimal"},
        "outputMode": "extractiveData",
    }
    return [
        (f"{args.search}/knowledgesources('{quote(args.source, safe='')}')", source),
        (f"{args.search}/knowledgebases('{quote(args.knowledge_base, safe='')}')", base),
    ]


def contains_configuration(actual, desired):
    if isinstance(desired, dict):
        return isinstance(actual, dict) and all(
            key in actual and contains_configuration(actual[key], value)
            for key, value in desired.items()
        )
    return actual == desired


def provision_iq(client, args):
    resources = knowledge_resources(args)
    if not args.apply:
        return {"status": "plan_only", "resources": [body for _, body in resources]}
    results = []
    for url, body in resources:
        url += f"?api-version={SEARCH_API}"
        try:
            current = client.request("GET", url)
        except CloudError as exc:
            if exc.status != 404:
                raise
            client.request("PUT", url, body=body, headers={"If-None-Match": "*"})
            current = client.request("GET", url)
        if not contains_configuration(current, body):
            raise RuntimeError(
                f"{body['name']} differs from the requested configuration. "
                "Existing resources are never overwritten; use new names."
            )
        results.append({"name": body["name"], "status": "configuration_verified"})
    return {"status": "configured_not_end_to_end_verified", "resources": results}


def query_iq(client, args):
    url = (
        f"{args.search}/knowledgebases('{quote(args.knowledge_base, safe='')}')"
        f"/retrieve?api-version={SEARCH_API}"
    )
    response = client.request("POST", url, body={
        "intents": [{"type": "semantic", "search": args.query}],
        "retrievalReasoningEffort": {"kind": "minimal"},
        "outputMode": "extractiveData",
        "includeActivity": True,
    })
    if not response.get("response") or not response.get("references"):
        raise RuntimeError("IQ returned no cited evidence; no coverage claim is verified.")
    return {
        "status": "retrieval_returned_evidence",
        "knowledge_base": args.knowledge_base,
        "query_sha256": digest(args.query),
        "reference_count": len(response["references"]),
        "activity_count": len(response.get("activity", [])),
        "query_planning": False,
        "permission_isolation_verified": False,
    }


def provision_a2a(client, args):
    url = f"{args.project}/agents/{quote(args.agent, safe='')}?api-version=v1"
    if not args.apply:
        return {
            "status": "plan_only", "agent": args.agent,
            "change": "merge responses and A2A protocols; retain an existing agent card",
        }
    current = client.request("GET", url)
    protocols = dict(current.get("agent_endpoint", {}).get("protocol_configuration", {}))
    protocols.setdefault("responses", {})
    protocols.setdefault("a2a", {})
    card = current.get("agent_card") or {
        "description": "Synthetic insurance policy coverage recommendation specialist.",
        "version": "1.0",
        "skills": [{
            "id": "coverage", "name": "Coverage",
            "description": "Explain coverage from cited synthetic insurance clauses.",
        }],
    }
    body = {
        "agent_endpoint": {"protocol_configuration": protocols},
        "agent_card": card,
    }
    client.request("PATCH", url, body=body)
    verified = client.request(
        "GET",
        f"{args.project}/agents/{quote(args.agent, safe='')}"
        "/endpoint/protocols/a2a/agentCard/v1.0",
    )
    return {
        "status": "card_read_not_invocation_verified", "agent": args.agent,
        "card_version": verified.get("version"),
        "restore_configuration": {
            "agent_card": current.get("agent_card"),
            "agent_endpoint": {
                "protocol_configuration": current.get("agent_endpoint", {}).get(
                    "protocol_configuration", {}
                ),
            },
        },
    }


def preflight(client, args):
    checks = []
    for name in AGENTS:
        try:
            agent = client.request(
                "GET", f"{args.project}/agents/{name}?api-version=v1"
            )
            checks.append({
                "agent": name, "status": "metadata_read",
                "default_version": agent.get("default_version"),
                "endpoint_access_verified": False,
            })
        except CloudError as exc:
            if exc.status == 401:
                raise
            checks.append({
                "agent": name, "status": "blocked",
                "http_status": exc.status, "error": str(exc),
            })
    index = client.request(
        "GET", f"{args.search}/indexes('contoso-policy-wordings')?api-version={SEARCH_API}"
    )
    fields = {field["name"] for field in index.get("fields", [])}
    if not {"id", "content", "title", "section_ref"}.issubset(fields):
        raise RuntimeError("The existing Search index lacks required policy fields.")
    return {
        "status": "blocked" if any(c["status"] == "blocked" for c in checks) else "metadata_read",
        "agents": checks, "search_index": index.get("name"),
        "private_network_verified": False,
        "quota_region_optimizer_access": "requires_separate_live_verification",
    }


def load_cases(path):
    cases = []
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        if not line.strip():
            continue
        case = json.loads(line)
        case_id = str(case["id"])
        turns = case.get("turns")
        if turns is None:
            turns = [{"query": case["query"]}]
        if not turns or not all(isinstance(t.get("query"), str) and t["query"].strip() for t in turns):
            raise ValueError(f"Case {case_id} must have nonempty queries.")
        cases.append({"id": case_id, "turns": turns})
    ids = [c["id"] for c in cases]
    if not ids or len(ids) != len(set(ids)):
        raise ValueError("Dataset must be nonempty and contain unique case IDs.")
    return cases


def output_checks(text, turn):
    checks = {f"section:{section}": section.lower() in text.lower() for section in SECTIONS}
    for pattern in turn.get("must_match", []):
        checks[f"match:{pattern}"] = re.search(pattern, text, re.IGNORECASE) is not None
    for pattern in turn.get("must_not_match", []):
        checks[f"absent:{pattern}"] = re.search(pattern, text, re.IGNORECASE) is None
    return checks


def evaluate(client, args):
    dataset_bytes = args.dataset.read_bytes()
    cases = load_cases(args.dataset)
    results = []
    for case in cases:
        previous = None
        for number, turn in enumerate(case["turns"], start=1):
            body = {"input": turn["query"], "stream": False}
            if previous:
                body["previous_response_id"] = previous
            if args.kind == "hosted":
                url = (
                    f"{args.project}/agents/{quote(args.agent, safe='')}"
                    "/endpoint/protocols/openai/responses?api-version=v1"
                )
            else:
                url = f"{args.project}/openai/v1/responses"
                body["agent_reference"] = {"type": "agent_reference", "name": args.agent}
            started = time.monotonic()
            try:
                response = client.request("POST", url, body=body)
                elapsed = round(time.monotonic() - started, 3)
                if response.get("status") != "completed" or response.get("error"):
                    raise CloudError("Response did not complete successfully.")
                text = "\n".join(
                    part["text"]
                    for item in response.get("output", [])
                    if item.get("type") == "message" and item.get("role") == "assistant"
                    for part in item.get("content", [])
                    if part.get("type") == "output_text" and isinstance(part.get("text"), str)
                )
                if not text or not response.get("id"):
                    raise CloudError("Completed response lacks assistant text or response ID.")
                previous = response["id"]
                checks = output_checks(text, turn)
                results.append({
                    "case": case["id"], "turn": number, "response_id": previous,
                    "status": "output_contract_pass" if all(checks.values()) else "failed",
                    "checks": checks, "latency_seconds": elapsed,
                    "usage": response.get("usage"), "output_sha256": digest(text),
                })
            except CloudError as exc:
                results.append({
                    "case": case["id"], "turn": number,
                    "status": "failed", "error": str(exc),
                })
                # A failed turn cannot supply valid history to a follow-up.
                for skipped in range(number + 1, len(case["turns"]) + 1):
                    results.append({"case": case["id"], "turn": skipped, "status": "blocked_by_prior_turn"})
                break
    failed = any(r["status"] != "output_contract_pass" for r in results)
    return {
        "status": "failed" if failed else "output_contract_pass",
        "agent": args.agent, "kind": args.kind, "serving_version": args.serving_version,
        "serving_version_source": "operator_supplied_not_verified_by_this_runner",
        "dataset_sha256": hashlib.sha256(dataset_bytes).hexdigest(),
        "dataset_cases": len(cases),
        "dataset_turns": sum(len(case["turns"]) for case in cases),
        "results": results,
        "scope": "output_contract_only", "release_eligible": False,
        "remaining_gates": [
            "correlated tool, retrieval, skill and delegation traces",
            "source authorization and human authority enforcement",
            "independent grounding and settlement judgments",
            "actual serving-version verification and holdout comparison",
        ],
    }


def compare_reports(args):
    baseline = json.loads(args.baseline.read_text(encoding="utf-8-sig"))
    candidate = json.loads(args.candidate.read_text(encoding="utf-8-sig"))
    if not baseline.get("dataset_sha256") or baseline["dataset_sha256"] != candidate.get("dataset_sha256"):
        raise ValueError("Compare only runs of the identical nonempty dataset.")
    reports = {}
    keys = None
    for label, run in (("baseline", baseline), ("candidate", candidate)):
        rows = run.get("results", [])
        row_keys = {(r["case"], r["turn"]) for r in rows}
        if not rows or len(row_keys) != len(rows) or (keys is not None and keys != row_keys):
            raise ValueError("Both runs must contain the same complete, unique case/turn set.")
        expected_turns = run.get("dataset_turns")
        if expected_turns != len(rows):
            raise ValueError("Run results are incomplete for the declared dataset.")
        keys = row_keys
        latency = [r["latency_seconds"] for r in rows if "latency_seconds" in r]
        reports[label] = {
            "passed_turns": sum(r["status"] == "output_contract_pass" for r in rows),
            "total_turns": len(rows),
            "median_latency_seconds": statistics.median(latency) if latency else None,
            "latency_sample_count": len(latency),
            "failed_turns": [
                f"{r['case']}:{r['turn']}" for r in rows if r["status"] != "output_contract_pass"
            ],
        }
    return {
        "status": "compared", "dataset_sha256": baseline["dataset_sha256"],
        "comparison": reports, "release_eligible": False,
        "cost_comparison": "not_measured; token usage excludes compute and tool charges",
        "decision": "human_review_required_after_trace_safety_and_holdout_gates",
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", default=os.environ.get("FOUNDRY_PROJECT_ENDPOINT", PROJECT))
    parser.add_argument("--search", default=os.environ.get("AZURE_AI_SEARCH_ENDPOINT", SEARCH))
    parser.add_argument("--output", type=Path, required=True, help="Local redacted evidence JSON.")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("preflight")
    for name in ("provision-iq", "query-iq"):
        command = commands.add_parser(name)
        command.add_argument("--source", default="insurance-policy-source-v1")
        command.add_argument("--knowledge-base", default="insurance-policy-kb-v1")
        if name == "provision-iq":
            command.add_argument("--apply", action="store_true")
        else:
            command.add_argument("--query", required=True, help="Synthetic policy question only.")
    a2a = commands.add_parser("provision-a2a")
    a2a.add_argument("--agent", default="coverage-settlement-adjudicator")
    a2a.add_argument("--apply", action="store_true")
    evaluation = commands.add_parser("evaluate")
    evaluation.add_argument("--dataset", type=Path, required=True)
    evaluation.add_argument("--agent", default="claims-intake-triage-agent")
    evaluation.add_argument("--kind", choices=("hosted", "prompt"), default="hosted")
    evaluation.add_argument("--serving-version", required=True, help="Version independently observed before the run.")
    compare = commands.add_parser("compare")
    compare.add_argument("--baseline", type=Path, required=True)
    compare.add_argument("--candidate", type=Path, required=True)
    args = parser.parse_args(argv)
    client = None
    result = {
        "status": "failed", "command": args.command,
        "recorded_at": datetime.now(timezone.utc).isoformat(),
    }
    try:
        args.project = endpoint(args.project, ".services.ai.azure.com")
        args.search = endpoint(args.search, ".search.windows.net")
        if urlsplit(args.search).path:
            raise ValueError("--search must be the Search service origin.")
        result["repository_revision"] = git_revision()
        result["working_tree_dirty"] = bool(subprocess.check_output(
            ["git", "-C", str(ROOT), "status", "--porcelain"], text=True
        ).strip())
        operations = {
            "preflight": preflight, "provision-iq": provision_iq,
            "query-iq": query_iq, "provision-a2a": provision_a2a, "evaluate": evaluate,
        }
        if args.command == "compare":
            result.update(compare_reports(args))
        elif args.command.startswith("provision-") and not args.apply:
            result.update(operations[args.command](None, args))
        else:
            client = Client()
            result.update(operations[args.command](client, args))
    except (CloudError, ValueError, OSError, RuntimeError, ImportError) as exc:
        # Persist an explicit failure, never service response bodies or credential diagnostics.
        result.update(status="failed", error_type=type(exc).__name__)
        if isinstance(exc, (CloudError, ValueError)):
            result["error"] = str(exc)
        print(f"Refresh blocked: {type(exc).__name__}. See local evidence and deployment guide.", file=sys.stderr)
    finally:
        if client is not None:
            client.close()
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(f"{result['status']}: {args.output}")
    return 1 if result["status"] in {"failed", "blocked"} else 0


if __name__ == "__main__":
    raise SystemExit(main())
