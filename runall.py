import asyncio
import loadenv  # LEAVEME
import os
from fastmcp import FastMCP

from fastmcp.server.middleware import Middleware, MiddlewareContext
from fastmcp.server.middleware import Middleware, MiddlewareContext
from fastmcp.server.dependencies import get_access_token
from fastmcp.server.auth.providers.github import GitHubProvider

from starlette.middleware import Middleware as StarletteMiddleware
from starlette.middleware.cors import CORSMiddleware

from mail.index import mcp as mail_mcp
import uvicorn


main = FastMCP("UnifiedServer")
auth = GitHubProvider(
    client_id=os.environ["GITHUB_CLIENT_ID"],
    client_secret=os.environ["GITHUB_CLIENT_SECRET"],
    base_url=os.environ["PUBLIC_BASE_URL"]
)


allowed_origins = os.environ.get(
    "",
    "http://localhost:3000",
).split(",")

cors_middleware = [
    StarletteMiddleware(
        CORSMiddleware,
        allow_origins=[origin.strip() for origin in allowed_origins],
        allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
        allow_headers=[
            "mcp-protocol-version",
            "mcp-session-id",
            "authorization",
            "content-type",
        ],
        expose_headers=["mcp-session-id"],
    )
]

# create ASGI app with CORS
app = main.http_app(middleware=cors_middleware)


ALLOWED_LOGINS = {"ION606"}


class OnlyMeMiddleware(Middleware):
    async def on_call_tool(self, context: MiddlewareContext, call_next):
        token = get_access_token()
        login = token.claims.get("login")
        if login not in ALLOWED_LOGINS:
            raise Exception("forbidden: not an allowed user")
        return await call_next(context)


main.add_middleware(OnlyMeMiddleware())


# main.add_middleware(TokenAuthMiddleware())

main.mount(mail_mcp, "fastmail")


async def deleteme():
	tools = await main.get_tools()
	print("Available tools:", list(tools.keys()))

asyncio.run(deleteme())

# main.run(
# 	transport="sse",
# 	host="0.0.0.0",
# 	port=8080,
# 	show_banner=True,
# 	path="/"
# )
uvicorn.run(app, host="0.0.0.0", port=8080)
