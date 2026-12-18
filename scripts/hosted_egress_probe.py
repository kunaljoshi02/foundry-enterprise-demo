"""Temporary hosted-only canary: fixed public GETs, no credentials or user data."""

import json

import httpx
from azure.ai.agentserver.responses import ResponsesAgentServerHost, TextResponse

app = ResponsesAgentServerHost()
DESTINATIONS = {
    "approved": "https://aifoundrydemo3zbz.services.ai.azure.com/",
    "nonallowed": "https://example.com/",
}


@app.response_handler
async def probe(request, context, _cancellation_signal):
    results = {}
    async with httpx.AsyncClient(timeout=20, follow_redirects=False) as client:
        for label, url in DESTINATIONS.items():
            try:
                response = await client.get(url)
                results[label] = {
                    "status_code": response.status_code,
                    "body_excerpt": response.text[:600],
                }
            except httpx.RequestError as error:
                results[label] = {"network_error": type(error).__name__, "detail": str(error)[:600]}
    return TextResponse(context, request, text=json.dumps(results))


if __name__ == "__main__":
    app.run()
