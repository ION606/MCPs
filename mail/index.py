import os
from fastmcp import FastMCP
from .Client import FastMail

# from mcp.types import Icon
# https://gofastmcp.com/servers/icons
mcp = FastMCP("Fastmail", icons=[])
c = FastMail(os.environ["FASTMAIL_USER"], os.environ["FASTMAIL_PASS"])


@mcp.tool
def listInboxes():
    return c.getMailBoxes()


@mcp.tool
def getMailInBox(box: str):
    return c.getMailFromBox(box)


@mcp.tool
def getEmail(box: str, uid: str):
    return c.getEmail(box, uid)


# print(c.getMailBoxes())
# print(c.getMailFromBox("INBOX"))
# print(c.getEmail('INBOX', '3'))
