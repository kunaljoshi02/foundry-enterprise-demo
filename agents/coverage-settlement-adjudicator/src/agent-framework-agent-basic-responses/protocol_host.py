from contextlib import asynccontextmanager

from a2a.types import AgentCapabilities, AgentCard, AgentInterface, AgentSkill
from agent_framework import Agent
from agent_framework.foundry import A2AHostServer, ResponsesHostServer
from starlette.applications import Starlette
from starlette.routing import Mount, Route


def create_protocol_app(agent: Agent) -> Starlette:
    responses = ResponsesHostServer(agent)
    native = A2AHostServer(
        agent,
        agent_card=AgentCard(
            name="coverage-settlement-adjudicator",
            description="Cited coverage recommendations and indicative insurance settlement calculations.",
            version="1.0.0",
            default_input_modes=["text"],
            default_output_modes=["text"],
            capabilities=AgentCapabilities(streaming=False),
            supported_interfaces=[
                AgentInterface(
                    url="http://localhost:8088/a2a",
                    protocol_binding="JSONRPC",
                    protocol_version="1.0",
                )
            ],
            skills=[
                AgentSkill(
                    id="coverage-settlement",
                    name="Coverage and settlement",
                    description="Checks actual policy wording and computes an indicative settlement.",
                    tags=["insurance", "coverage", "settlement"],
                )
            ],
        ),
    )

    @asynccontextmanager
    async def lifespan(_app):
        async with (
            responses.router.lifespan_context(responses),
            native.router.lifespan_context(native),
        ):
            yield

    # Exact ASGI routes preserve /a2a; mounting at /a2a would strip that required prefix.
    return Starlette(
        routes=[
            Route("/a2a", endpoint=native, methods=["POST"]),
            Route("/a2a/.well-known/agent-card.json", endpoint=native, methods=["GET"]),
            Mount("/", app=responses),
        ],
        lifespan=lifespan,
    )
