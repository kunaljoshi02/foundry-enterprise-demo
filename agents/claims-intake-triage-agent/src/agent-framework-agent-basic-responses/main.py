# Claims Intake & Triage Orchestrator - Foundry hosted agent (multi-agent via A2A)
import asyncio
import json
import os
import uuid
from pathlib import Path
from typing import Annotated

import httpx
from agent_framework import Agent
from agent_framework.foundry import FoundryChatClient, FoundryToolbox, ResponsesHostServer
from azure.identity import DefaultAzureCredential
from azure.ai.agentserver.optimization import load_config
from pydantic import Field

from agent_protocols import (
    build_a2a_request,
    FoundryCallContext,
    foundry_call_headers,
    extract_responses_text,
    is_hosted_agent_a2a_unsupported,
    require_a2a_success,
    responses_url_from_a2a_url,
)
from policy_retrieval import (
    require_evidence,
    retrieval_request,
    retrieval_settings,
    retrieval_url,
)

# --- Observability: export OpenTelemetry traces/metrics to Application Insights ---
_APPINSIGHTS_CS = os.environ.get("APPLICATIONINSIGHTS_CONNECTION_STRING")
if _APPINSIGHTS_CS:
    os.environ.setdefault("ENABLE_OTEL", "true")
    os.environ.setdefault("ENABLE_SENSITIVE_DATA", "false")
    _obs_ready = False
    try:
        from agent_framework.observability import setup_observability

        try:
            setup_observability(applicationinsights_connection_string=_APPINSIGHTS_CS)
        except TypeError:
            setup_observability()
        _obs_ready = True
    except Exception as _obs_exc:  # noqa: BLE001
        print("setup_observability unavailable: %s" % _obs_exc, flush=True)
    if not _obs_ready:
        try:
            from azure.monitor.opentelemetry import configure_azure_monitor

            configure_azure_monitor(connection_string=_APPINSIGHTS_CS)
            _obs_ready = True
        except Exception as _mon_exc:  # noqa: BLE001
            print("configure_azure_monitor failed: %s" % _mon_exc, flush=True)
    if _obs_ready:
        try:
            from opentelemetry.instrumentation.httpx import HTTPXClientInstrumentor

            HTTPXClientInstrumentor().instrument()
        except Exception as _httpx_exc:  # noqa: BLE001
            print("httpx instrumentation failed: %s" % _httpx_exc, flush=True)
        print("Application Insights telemetry enabled.", flush=True)


ADJUDICATOR_A2A_URL = os.environ["ADJUDICATOR_A2A_URL"]
_credential = DefaultAzureCredential()
TOOLBOX_ENDPOINT = os.environ["TOOLBOX_ENDPOINT"]
_SKILLS = {
    "claims-tone",
    "regulatory-disclosure",
    "adjudication-rationale",
    "underwriting-appetite",
    "customer-comms-tone",
}


async def load_insurance_skill(
    skill_name: Annotated[
        str,
        Field(
            description=(
                "Insurance behavioral skill to load. Allowed values: claims-tone, "
                "regulatory-disclosure, adjudication-rationale, "
                "underwriting-appetite, customer-comms-tone."
            )
        ),
    ],
) -> str:
    """Load the current version of an insurance skill from the Foundry toolbox."""
    if skill_name not in _SKILLS:
        raise ValueError("Unknown skill. Allowed values: " + ", ".join(sorted(_SKILLS)))
    token = _credential.get_token("https://ai.azure.com/.default").token
    payload = {
        "jsonrpc": "2.0",
        "id": str(uuid.uuid4()),
        "method": "resources/read",
        "params": {"uri": f"skill://{skill_name}/SKILL.md"},
    }
    async with httpx.AsyncClient(timeout=60.0) as http:
        response = await http.post(
            TOOLBOX_ENDPOINT,
            headers={
                "Authorization": "Bearer " + token,
                "Content-Type": "application/json",
                **foundry_call_headers(),
            },
            json=payload,
        )
    response.raise_for_status()
    result = response.json()
    if "error" in result:
        raise RuntimeError("The toolbox returned a skill-load error.")
    content = result.get("result", {}).get("contents", [])
    text = "\n".join(item.get("text", "") for item in content if item.get("text"))
    if not text:
        raise RuntimeError("The toolbox returned no skill content.")
    return text


async def adjudicate_claim(
    claim_summary: Annotated[
        str,
        Field(description="Full claim facts: policy number, peril, loss description, estimated amount, deductible, sub-limits, prior claims, notification dates."),
    ],
) -> str:
    """Send a claim to the coverage-settlement-adjudicator specialist agent over A2A and return its coverage decision, rationale and indicative settlement."""
    token = _credential.get_token("https://ai.azure.com/.default").token
    payload = build_a2a_request(claim_summary)
    async with httpx.AsyncClient(timeout=180.0) as http:
        resp = await http.post(
            ADJUDICATOR_A2A_URL,
            headers={
                "Authorization": "Bearer " + token,
                "Content-Type": "application/json",
                "A2A-Version": "1.0",
                **foundry_call_headers(),
            },
            json=payload,
        )
    if resp.status_code >= 400:
        raise RuntimeError(f"Adjudicator call failed with HTTP {resp.status_code}.")
    data = resp.json()
    if "error" in data:
        if not is_hosted_agent_a2a_unsupported(data["error"]):
            raise RuntimeError("Adjudicator returned an A2A error; no coverage decision.")

        responses_url = responses_url_from_a2a_url(ADJUDICATOR_A2A_URL)
        print(
            "A2A target rejected by Foundry; retrying hosted adjudicator over "
            "the Responses protocol.",
            flush=True,
        )
        async with httpx.AsyncClient(timeout=180.0) as http:
            fallback = await http.post(
                responses_url,
                headers={
                    "Authorization": "Bearer " + token,
                    "Content-Type": "application/json",
                    **foundry_call_headers(),
                },
                json={"input": claim_summary},
            )
        if fallback.status_code >= 400:
            raise RuntimeError(
                f"Adjudicator Responses fallback failed with HTTP {fallback.status_code}."
            )
        fallback_data = fallback.json()
        if fallback_data.get("status") != "completed" or fallback_data.get("error"):
            raise RuntimeError("Adjudicator Responses fallback did not complete.")
        text = extract_responses_text(fallback_data)
        if text:
            print(
                "Adjudicator Responses fallback completed: response_id="
                + str(fallback_data.get("id", "unknown"))
                + ", status="
                + str(fallback_data.get("status", "unknown")),
                flush=True,
            )
            return text
        raise RuntimeError("Adjudicator Responses fallback returned no assistant content.")
    return require_a2a_success(data)


async def retrieve_policy_evidence(
    question: Annotated[str, Field(description="Policy question including product, peril and endorsement facts.")],
) -> str:
    """Retrieve cited insurance evidence from the configured Foundry IQ knowledge base."""
    settings = retrieval_settings()
    if settings is None:
        raise RuntimeError("Foundry IQ retrieval is not configured.")
    endpoint, knowledge_base, source = settings
    token = _credential.get_token("https://search.azure.com/.default").token
    async with httpx.AsyncClient(timeout=60.0) as http:
        response = await http.post(
            retrieval_url(endpoint, knowledge_base),
            headers={"Authorization": f"Bearer {token}"},
            json=retrieval_request(question, source),
        )
    response.raise_for_status()
    return json.dumps(require_evidence(response.json()))


async def main():
    config = load_config(config_dir=str(Path(__file__).parent / ".agent_configs"))
    if config is None or not config.model or not config.instructions:
        raise RuntimeError("A valid optimizer baseline with model and instructions is required.")
    tools = [adjudicate_claim, load_insurance_skill]
    grounding = retrieval_settings()
    if grounding is not None:
        tools.append(retrieve_policy_evidence)
    config.apply_tool_descriptions(tools)
    instructions = config.compose_instructions()
    if grounding is not None:
        instructions += "\nUse retrieve_policy_evidence for grounding. Never silently substitute Search if IQ fails."
    print(f"Agent config source={config.source}; model={config.model}", flush=True)
    toolbox = FoundryToolbox(
        _credential,
        url=TOOLBOX_ENDPOINT,
        approval_mode=lambda tool: (
            "never_require"
            if tool.name in {"aifoundrydemo3zbzsearch", "external-risk-search", "insurance-calculator"}
            else "always_require"
        ),
    )

    client = FoundryChatClient(
        project_endpoint=os.environ["FOUNDRY_PROJECT_ENDPOINT"],
        model=config.model,
        credential=_credential,
    )

    agent = Agent(
        client=client,
        instructions=instructions,
        tools=[toolbox, *tools],
        default_options={
            "store": False,
            **({"temperature": config.temperature} if config.temperature is not None else {}),
        },
    )

    server = ResponsesHostServer(agent)
    server.add_middleware(FoundryCallContext)
    await server.run_async()


if __name__ == "__main__":
    asyncio.run(main())