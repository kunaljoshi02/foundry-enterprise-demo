from collections.abc import Mapping, Sequence
from contextvars import ContextVar
from typing import Any
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit
from uuid import uuid4
from starlette.types import ASGIApp, Receive, Scope, Send


_foundry_call_id: ContextVar[str | None] = ContextVar("foundry_call_id", default=None)


class FoundryCallContext:
    def __init__(self, app: ASGIApp):
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        values = [
            value.decode("ascii")
            for name, value in scope.get("headers", [])
            if name.lower() == b"x-agent-foundry-call-id"
        ]
        if len(values) > 1:
            raise ValueError("Duplicate Foundry call identity headers are not supported.")
        token = _foundry_call_id.set(values[0] if values else None)
        try:
            await self.app(scope, receive, send)
        finally:
            _foundry_call_id.reset(token)


def foundry_call_headers() -> dict[str, str]:
    call_id = _foundry_call_id.get()
    return {"x-agent-foundry-call-id": call_id} if call_id else {}


def build_a2a_request(text: str) -> dict[str, Any]:
    """A2A 1.0 blocking single-turn request, including hosted-target support."""
    if not text.strip():
        raise ValueError("An adjudication request must contain claim facts.")
    return {
        "jsonrpc": "2.0",
        "id": str(uuid4()),
        "method": "SendMessage",
        "params": {
            "message": {
                "messageId": str(uuid4()),
                "role": "ROLE_USER",
                "parts": [{"text": text}],
            },
            "configuration": {"returnImmediately": False},
        },
    }


def require_a2a_success(envelope: Mapping[str, Any]) -> str:
    if "error" in envelope:
        raise RuntimeError("A2A returned a JSON-RPC error; no decision was completed.")
    result = envelope.get("result")
    if not isinstance(result, Mapping):
        raise RuntimeError("A2A returned no result.")
    task = result.get("task", result)
    if "task" in result or "status" in result or "artifacts" in result:
        status = task.get("status") if isinstance(task, Mapping) else None
        state = status.get("state") if isinstance(status, Mapping) else None
        if state not in {"completed", "TASK_STATE_COMPLETED"}:
            raise RuntimeError(f"A2A task did not complete successfully: {state}.")
    else:
        message = result.get("message", result)
        if not isinstance(message, Mapping) or message.get("role") not in {"agent", "ROLE_AGENT"}:
            raise RuntimeError("A2A returned no assistant message.")
    text = extract_a2a_text(result)
    if not text:
        raise RuntimeError("A2A returned no completed assistant content.")
    return text


def _text_from_parts(parts: object) -> list[str]:
    if not isinstance(parts, Sequence) or isinstance(parts, (str, bytes)):
        return []

    texts = []
    for part in parts:
        if not isinstance(part, Mapping):
            continue
        if "text" in part:
            text = part.get("text")
            if isinstance(text, str) and text:
                texts.append(text)
    return texts


def extract_a2a_text(result: object) -> str | None:
    if not isinstance(result, Mapping):
        return None
    for key in ("task", "message"):
        if isinstance(result.get(key), Mapping):
            return extract_a2a_text(result[key])

    texts = []
    artifacts = result.get("artifacts")
    if isinstance(artifacts, Sequence) and not isinstance(artifacts, (str, bytes)):
        for artifact in artifacts:
            if isinstance(artifact, Mapping):
                texts.extend(_text_from_parts(artifact.get("parts")))
    if texts:
        return "\n".join(texts)

    texts.extend(_text_from_parts(result.get("parts")))
    if texts:
        return "\n".join(texts)

    status = result.get("status")
    if isinstance(status, Mapping):
        message = status.get("message")
        if isinstance(message, Mapping):
            texts.extend(_text_from_parts(message.get("parts")))
    if texts:
        return "\n".join(texts)

    history = result.get("history")
    if isinstance(history, Sequence) and not isinstance(history, (str, bytes)):
        for message in reversed(history):
            if isinstance(message, Mapping) and message.get("role") in {"agent", "ROLE_AGENT"}:
                texts.extend(_text_from_parts(message.get("parts")))
                if texts:
                    return "\n".join(texts)
    return None


def extract_responses_text(response: object) -> str | None:
    if not isinstance(response, Mapping):
        return None

    texts = []
    output = response.get("output")
    if isinstance(output, Sequence) and not isinstance(output, (str, bytes)):
        for item in output:
            if (
                not isinstance(item, Mapping)
                or item.get("type") != "message"
                or item.get("role", "assistant") != "assistant"
            ):
                continue
            texts.extend(_text_from_parts(item.get("content")))
    return "\n".join(texts) if texts else None


def is_hosted_agent_a2a_unsupported(error: object) -> bool:
    if not isinstance(error, Mapping):
        return False
    data = error.get("data")
    details = data.get("details", []) if isinstance(data, Mapping) else []
    if not isinstance(details, list):
        details = []
    return (
        isinstance(data, Mapping)
        and (
            data.get("code") == "HostedAgentNotSupported"
            or data.get("reason") == "HOSTED_AGENT_NOT_SUPPORTED"
            or any(
                isinstance(detail, Mapping)
                and detail.get("reason") == "HOSTED_AGENT_NOT_SUPPORTED"
                for detail in details
            )
        )
    )


def responses_url_from_a2a_url(a2a_url: str) -> str:
    parsed = urlsplit(a2a_url)
    marker = "/endpoint/protocols/a2a"
    if marker not in parsed.path:
        raise ValueError("The adjudicator A2A URL does not have the expected protocol path.")

    query = dict(parse_qsl(parsed.query, keep_blank_values=True))
    query["api-version"] = "v1"
    return urlunsplit(
        (
            parsed.scheme,
            parsed.netloc,
            parsed.path.replace(
                marker,
                "/endpoint/protocols/openai/responses",
                1,
            ),
            urlencode(query),
            parsed.fragment,
        )
    )
