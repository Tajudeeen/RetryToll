"""Scripted MCP client. Use provider_run.sh --proposals for the private lab."""
import asyncio
import json
import os
from pathlib import Path
import subprocess
import sys
import uuid
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def main():
    dev = "--devnet" in sys.argv
    job = "test-" + uuid.uuid4().hex
    args = ["-m", "api.proposals", "--job", job] + (["--devnet"] if dev else [])
    env = {k: os.environ[k] for k in ("RETRYTOLL_VERIFIER", "RETRYTOLL_SECRET") if dev}
    server = StdioServerParameters(command=sys.executable, args=args + ["--serve"], env=env)
    async with stdio_client(server) as streams, ClientSession(*streams) as client:
        await client.initialize()
        [tool] = (await client.list_tools()).tools
        assert list(tool.inputSchema["properties"]) == ["expression"]
        rows = []

        async def propose(expr):
            reply = await client.call_tool("check_checkout", {"expression": expr})
            assert not reply.isError, reply.content
            rows.append(reply.structuredContent or json.loads(reply.content[0].text))

        await propose("n*(100-p)//100")
        await propose("(n * (100 - p)) // 100")
        await propose("n-n*p//100")
        fix = "(n*(100-p)+50)//100"
        await propose(fix)
        assert [r["status"] for r in rows] == ["checked", "cached", "checked", "stopped"]
        assert rows[-1]["available"] == 1000 and rows[-1]["reason"] == "Operator approval required"
        rows.append(json.loads(subprocess.check_output([sys.executable, *args, "--approve", fix])))
        await propose(fix)
        assert rows[-1]["status"] == "cached" and rows[-1]["failed"] == 0
        assert rows[-1]["spent"] == 3000 and not rows[-1]["held"]
        if dev:
            assert len({r["payment"] for r in rows if "payment" in r}) == 3
        report = dict(job=job, client="scripted MCP", approval="scripted operator CLI",
                      provider="local HTTP verifier" if dev else "simulation",
                      steps=rows)
        path = Path(".jobs/proposals") / job / "report.json"
        path.write_text(json.dumps(report, indent=2) + "\n")
        print(path)


if __name__ == "__main__":
    asyncio.run(main())
