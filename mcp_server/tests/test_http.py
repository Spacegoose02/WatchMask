"""The HTTP transport: /mcp, made as the caller's own app token."""
import json

import httpx
import pytest
import respx
from httpx import Response

from floppy_mcp import server

MCP_HEADERS = {
    "Accept": "application/json, text/event-stream",
    "Content-Type": "application/json",
}


@pytest.fixture
def http_app(monkeypatch):
    """Build the HTTP app, then put the module back the way stdio expects it."""
    monkeypatch.setattr(server, "_http_mode", False)
    monkeypatch.setattr(server.mcp, "_session_manager", None)
    monkeypatch.setattr(server.mcp, "settings", server.mcp.settings.model_copy())
    return server.http_app()


def _call_tool(name, arguments):
    return {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "tools/call",
        "params": {"name": name, "arguments": arguments},
    }


async def test_http_calls_the_api_as_the_callers_token(http_app, api_base_url):
    transport = httpx.ASGITransport(app=http_app)
    async with (
        server.mcp.session_manager.run(),
        httpx.AsyncClient(transport=transport, base_url="http://mcp.test") as client,
    ):
        with respx.mock:
            respx.route(host="mcp.test").pass_through()
            route = respx.get(f"{api_base_url}/bingebandit/continue-watching").mock(
                return_value=Response(200, json={"connected": True, "results": []}),
            )

            missing = await client.post(
                "/mcp",
                headers=MCP_HEADERS,
                json=_call_tool("get_continue_watching", {}),
            )
            assert missing.status_code == 401
            assert not route.called

            # A public host name, as nginx forwards it, is accepted.
            response = await client.post(
                "/mcp",
                headers={
                    **MCP_HEADERS,
                    "Authorization": "Bearer flp_caller",
                    "Host": "watchmask.example.com",
                },
                json=_call_tool("get_continue_watching", {}),
            )
            assert response.status_code == 200
            body = response.json()
            assert body["result"]["isError"] is False
            assert json.loads(body["result"]["content"][0]["text"]) == {
                "connected": True,
                "results": [],
            }
            # The caller's token, never the server's FLOPPY_TOKEN.
            assert route.calls.last.request.headers["x-api-key"] == "flp_caller"

            response = await client.post(
                "/mcp",
                headers={**MCP_HEADERS, "X-API-Key": "flp_other"},
                json=_call_tool("get_continue_watching", {}),
            )
            assert response.status_code == 200
            assert route.calls.last.request.headers["x-api-key"] == "flp_other"


async def test_stdio_keeps_using_the_environment_token(api_base_url):
    with respx.mock:
        route = respx.get(f"{api_base_url}/bingebandit/continue-watching").mock(
            return_value=Response(200, json={}),
        )
        await server.get_continue_watching()
        assert route.calls.last.request.headers["x-api-key"] == "test-token"
