import asyncio
from contextlib import asynccontextmanager
import unittest
from unittest.mock import Mock, patch

import httpx
from starlette.applications import Starlette
from starlette.responses import JSONResponse
from starlette.routing import Route

from protocol_host import create_protocol_app


class ProtocolHostTests(unittest.TestCase):
    def test_both_protocols_keep_paths_and_enter_their_own_lifecycles(self):
        async def exercise():
            active = set()

            def host(name, paths):
                @asynccontextmanager
                async def lifespan(_app):
                    active.add(name)
                    yield
                    active.remove(name)

                async def handle(request):
                    return JSONResponse({"host": name, "path": request.url.path})

                return Starlette(
                    routes=[Route(path, handle, methods=methods) for path, methods in paths],
                    lifespan=lifespan,
                )

            responses = host("responses", [("/responses", ["POST"]), ("/readiness", ["GET"])])
            native = host("native", [
                ("/a2a", ["POST"]), ("/a2a/.well-known/agent-card.json", ["GET"]),
            ])
            with (
                patch("protocol_host.ResponsesHostServer", return_value=responses),
                patch("protocol_host.A2AHostServer", return_value=native) as a2a,
            ):
                app = create_protocol_app(Mock())
                self.assertEqual(a2a.call_args.kwargs["agent_card"].supported_interfaces[0].protocol_version, "1.0")
                async with app.router.lifespan_context(app):
                    self.assertEqual(active, {"responses", "native"})
                    async with httpx.AsyncClient(
                        transport=httpx.ASGITransport(app=app), base_url="http://test",
                    ) as client:
                        for path, method, expected in (
                            ("/a2a", "POST", "native"),
                            ("/a2a/.well-known/agent-card.json", "GET", "native"),
                            ("/responses", "POST", "responses"),
                            ("/readiness", "GET", "responses"),
                        ):
                            response = await client.request(method, path)
                            self.assertEqual(response.status_code, 200)
                            self.assertEqual(response.json(), {"host": expected, "path": path})
                self.assertFalse(active)

        asyncio.run(exercise())


if __name__ == "__main__":
    unittest.main()
