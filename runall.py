import asyncio
import loadenv  # LEAVEME
import os
from fastmcp import FastMCP

from fastmcp.server.middleware import Middleware, MiddlewareContext
from fastmcp.server.middleware import Middleware, MiddlewareContext
from fastmcp.server.dependencies import get_access_token
from fastmcp.server.auth.providers.github import GitHubProvider

from starlette.requests import Request
from starlette.responses import PlainTextResponse, JSONResponse

from mail.index import mcp as mail_mcp
import uvicorn


auth = GitHubProvider(
    client_id=os.environ["GITHUB_CLIENT_ID"],
    client_secret=os.environ["GITHUB_CLIENT_SECRET"],
    base_url=os.environ["PUBLIC_BASE_URL"],
)

main = FastMCP("UnifiedServer", auth=auth)
auth = GitHubProvider(
    client_id=os.environ["GITHUB_CLIENT_ID"],
    client_secret=os.environ["GITHUB_CLIENT_SECRET"],
    base_url=os.environ["PUBLIC_BASE_URL"]
)


# create ASGI app with CORS
# app = main.http_app()
ALLOWED_LOGINS = {"ION606"}


class OnlyMeMiddleware(Middleware):
    async def on_call_tool(self, context: MiddlewareContext, call_next):
        token = get_access_token()
        login = token.claims.get("login")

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
	transport="sse",
	host="0.0.0.0",
	port=80,
	show_banner=True,
	path="/"
)
# uvicorn.run(app, host="0.0.0.0", port=80)
