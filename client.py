"""A tiny MCP client: plays the role Claude Code or Claude Desktop normally plays.

It starts server.py as a subprocess, then does what every MCP client does:

  1. handshake      agree on a protocol version and capabilities
  2. discovery      ask the server what tools / resources / prompts it has
  3. use            call a tool, read a resource, render a prompt

There is no LLM here. In a real client, step 2's tool list is handed to the
model, and the model chooses which tool to call in step 3.

    uv run client.py
"""

import asyncio
import json
import sys
from pathlib import Path

from mcp import Client, StdioServerParameters

SERVER = StdioServerParameters(
    command=sys.executable,
    args=[str(Path(__file__).parent / "server.py")],
)


def show(title: str, value) -> None:
    print(f"\n=== {title}")
    print(value if isinstance(value, str) else json.dumps(value, indent=2, default=str))


async def main() -> None:
    async with Client(SERVER) as client:
        # 1. Handshake has already happened inside `async with`.
        show("connected to", f"{client.server_info.name} (protocol {client.protocol_version})")

        # 2. Discovery: this is exactly what a model is shown.
        tools = await client.list_tools()
        show("tools", [{"name": t.name, "description": t.description} for t in tools.tools])
        show("input schema of add_meal (generated from the type hints)", tools.tools[0].input_schema)

        resources = await client.list_resources()
        templates = await client.list_resource_templates()
        show(
            "resources",
            [str(r.uri) for r in resources.resources]
            + [t.uri_template for t in templates.resource_templates],
        )

        prompts = await client.list_prompts()
        show("prompts", [p.name for p in prompts.prompts])

        # 3. Use. A model would produce these calls itself.
        result = await client.call_tool("add_meal", {"name": "Plov", "kcal": 650, "protein_g": 28})
        show("call add_meal", result.content[0].text)

        result = await client.call_tool("daily_totals")
        show("call daily_totals (structured result)", result.structured_content)

        targets = await client.read_resource("meals://targets")
        show("read meals://targets", targets.contents[0].text)

        prompt = await client.get_prompt("review_day", {"day": "today"})
        show("get prompt review_day", prompt.messages[0].content.text)


if __name__ == "__main__":
    asyncio.run(main())
