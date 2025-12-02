import asyncio
import init  # LEAVEME
import os
from fastmcp import FastMCP

from fastmcp.server.middleware import Middleware, MiddlewareContext
from fastmcp.server.dependencies import get_access_token
from fastmcp.server.auth.providers.github import GitHubProvider

from starlette.requests import Request
from starlette.responses import PlainTextResponse, JSONResponse

from mail.index import mcp as mail_mcp
from auth import auth

main = FastMCP("UnifiedServer", auth=auth)


# create ASGI app with CORS
# app = main.http_app()
_allowed_logins_env = os.environ.get("ALLOWED_LOGINS", "ION606")
ALLOWED_LOGINS = {
    login.strip() for login in _allowed_logins_env.split(",") if login.strip()
} or {"ION606"}
api_key_login = os.environ.get("MCP_API_KEY_LOGIN")
if api_key_login:
    ALLOWED_LOGINS.add(api_key_login)


class OnlyMeMiddleware(Middleware):
    async def on_call_tool(self, context: MiddlewareContext, call_next):
        token = get_access_token()
        if token is None:
            raise Exception("forbidden: missing auth token")

        login = token.claims.get("login") or token.client_id

        if login not in ALLOWED_LOGINS:
            raise Exception("forbidden: not an allowed user")

        return await call_next(context)


main.add_middleware(OnlyMeMiddleware())

main.mount(mail_mcp, "fastmail")

@main.custom_route("/ping", methods=['GET'])
def ping(request: Request) -> PlainTextResponse:
    return PlainTextResponse("pong")


async def deleteme():
	tools = await main.get_tools()
	print("Available tools:", list(tools.keys()))

asyncio.run(deleteme())

main.run(
	transport="streamable-http", # sse
	host="0.0.0.0",
	port=80,
	show_banner=True,
	path="/"
)
# uvicorn.run(app, host="0.0.0.0", port=80)
