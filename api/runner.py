"""A deterministic LangGraph repair search with a task-scoped MCP tool."""
import asyncio
import json
import os
import sys
from typing import TypedDict

from langgraph.graph import StateGraph, START, END
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


class State(TypedDict):
    index: int
    result: dict


async def run():
    if os.getenv("RETRYTOLL_OPERATOR_TOKEN"):
        raise RuntimeError("Use an agent-only environment")
    env = {k: os.environ[k] for k in ["RETRYTOLL_URL", "RETRYTOLL_AGENT_TOKEN",
                                     "RETRYTOLL_TASK", "PYTHONPATH"] if k in os.environ}
    settings = StdioServerParameters(command=sys.executable, args=["-m", "api.bridge"], env=env)
    async with stdio_client(settings) as pipes, ClientSession(*pipes) as session:
        await session.initialize()
        names = {tool.name for tool in (await session.list_tools()).tools}
        if names != {"check_checkout", "task_budget"}:
            raise RuntimeError("Unexpected tool permissions")
        modes = ["down", "up", "nearest"]

        async def attempt(state):
            mode = modes[state["index"]]
            response = await session.call_tool("check_checkout", {"mode": mode})
            if response.isError or not response.structuredContent:
                raise RuntimeError("Cannot verify checkout. Inspect the ledger.")
            result = response.structuredContent
            result["mode"] = mode
            return dict(index=state["index"]+1, result=result)

        def route(state):
            data = state["result"]
            if "error" in data or data["result"]["valid"] or state["index"] == len(modes):
                return END
            return "attempt"

        graph = StateGraph(State)
        graph.add_node("attempt", attempt)
        graph.add_edge(START, "attempt")
        graph.add_conditional_edges("attempt", route)
        return (await graph.compile().ainvoke({"index": 0, "result": {}}))["result"]


if __name__ == "__main__":
    print(json.dumps(asyncio.run(run())))
