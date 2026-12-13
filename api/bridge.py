"""Task-scoped MCP interface for checkout repair agents."""
import os
import re
from typing import Literal, Any

from mcp.server.fastmcp import FastMCP
from api.client import request

server = FastMCP("RetryToll")


def dispatch(action, body=None):
    task = os.environ["RETRYTOLL_TASK"]
    if not re.fullmatch("[a-f0-9]{32}", task):
        raise ValueError("Invalid task")
    status, data = request(os.environ["RETRYTOLL_URL"], os.environ["RETRYTOLL_AGENT_TOKEN"],
                           f"/v1/tasks/{task}/{action}", body)
    if status not in (200, 409):
        raise RuntimeError("Check credentials and task type")
    return data


@server.tool()
def check_checkout(mode: Literal["down", "up", "nearest"]) -> dict[str, Any]:
    """Test one discounted price rounding rule. Stop on any error and show the reviewer."""
    return dispatch("check", dict(operation=mode, candidate=mode))


@server.tool()
def task_budget() -> dict[str, Any]:
    """Read spending and available simulated credits without triggering a purchase."""
    return dispatch("report")


if __name__ == "__main__":
    if os.getenv("RETRYTOLL_OPERATOR_TOKEN"):
        raise SystemExit("Remove reviewer credentials from the MCP environment")
    server.run(transport="stdio")
