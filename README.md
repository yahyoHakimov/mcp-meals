# mcp-meals

A minimal Model Context Protocol (MCP) example: a meal-log server and a client that talks to it.

| File | Role |
|---|---|
| `server.py` | MCP server: 3 tools, 2 resources, 1 prompt, backed by SQLite |
| `client.py` | MCP client with no LLM: connects, discovers, and calls everything, printing each step |

## Run

```
uv run client.py
```

The client starts `server.py` as a subprocess and talks to it over stdin/stdout.

## Use it from a real AI client

Register the server with Claude Code, then ask "log a 500 kcal lunch and tell me what I have left today":

```
claude mcp add meals -- uv run --directory /path/to/mcp-meals server.py
```

Or explore it in the browser-based MCP Inspector:

```
uv run mcp dev server.py
```

## Things to try

1. Add a `delete_meal(id)` tool and re-run the client: it appears in the tool list with no client change.
2. Change a tool's docstring and see the description the model would read change with it.
3. Run the server over HTTP instead of stdio: `mcp.run("streamable-http")`, then `Client("http://localhost:8000/mcp")`.

Built against `mcp` 2.x (`MCPServer`; in 1.x the same class was called `FastMCP`).
