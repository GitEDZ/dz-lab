# 09 MCP Server for the Metrics Layer

MCP (Model Context Protocol) is the standard way to give an AI assistant tools. This server
gives an assistant four tools over Fernwood's metrics layer. The assistant can find metrics
and ask for numbers. It cannot write SQL, see raw tables or change anything.

| Tool | What it does |
|---|---|
| `list_metrics` | Every metric, its business definition, and what it can be sliced by |
| `describe_metric` | One metric in detail, with an example request |
| `list_dimension_values` | Valid values for a dimension, so filters are spelled correctly |
| `query_metrics` | Returns the numbers, plus the SQL that ran, for audit |

## Result

6 tests pass, driving the server through a real MCP client:

- **The 75 metric requests a model wrote in project 04, replayed through the MCP tool, return
  75 of 75 correct answers.**
- A request for an unknown metric comes back as an error that lists the valid metrics, so the
  assistant can correct itself.
- Results are capped at 200 rows and say when they were truncated.
- The database connection is read-only.

## Use it with Claude Desktop

[UNRUN: not connected to a desktop app from the build environment.] Build the data first
(projects 01 and 02), then add this to Claude Desktop's `claude_desktop_config.json` and
restart the app:

```json
{
  "mcpServers": {
    "fernwood-metrics": {
      "command": "uv",
      "args": ["run", "--directory", "C:/path/to/dz-lab", "python", "projects/09-mcp-server/fernwood_mcp.py"],
      "env": {"DZ_LAB_ROOT": "C:/path/to/dz-lab"}
    }
  }
}
```

Then ask: "Which region had the highest revenue in 2025?"

## Run the tests

```bash
uv run pytest projects/09-mcp-server
```

Built on version 2 of the official `mcp` Python SDK.
