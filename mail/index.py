import os
from fastmcp import FastMCP
from fastmcp.tools.tool import ToolResult
from .Client import FastMail

# from mcp.types import Icon
# https://gofastmcp.com/servers/icons
mcp = FastMCP("Fastmail", icons=[], json_response=True)
c = FastMail(os.environ["FASTMAIL_USER"], os.environ["FASTMAIL_PASS"])


@mcp.tool
def listInboxes() -> ToolResult:
    r = c.getMailBoxes()
    return ToolResult(
        content=r,
		structured_content=r
	)


@mcp.tool
def getMailInBox(box: str, query="ALL", start=0, limit=25) -> ToolResult:
	r = c.getMailFromBox(box, query, start, limit)
	return ToolResult(
        content=r,
		structured_content=r
	)


@mcp.tool
def getEmail(box: str, uid: str) -> ToolResult:
	r = c.getEmail(box, uid)
	return ToolResult(
        content=r,
		structured_content=r
	)


# print(c.getMailBoxes())
# print(c.getMailFromBox("INBOX"))
# print(c.getEmail('INBOX', '3'))
