# Walkthrough: how the MCP server works, start to finish

## 1. What problem MCP solves

An AI assistant is text in, text out. To do anything useful with company data it needs tools:
functions it can call. MCP is a shared standard for describing tools and calling them, so one
server works with any assistant that speaks the protocol.

## 2. What a tool is

A tool is a function with a name, a description and typed inputs. In `fernwood_mcp.py` each
tool is an ordinary Python function with `@mcp.tool()` on top. The SDK reads the function's
signature and docstring and publishes them. The description matters as much as the code: it is
the only thing the assistant reads when deciding which tool to call and how.

## 3. The four tools, in the order an assistant uses them

1. `list_metrics`: what can I ask for?
2. `describe_metric` and `list_dimension_values`: what exactly does this mean, and what are
   the valid filter values?
3. `query_metrics`: get the numbers.

This is progressive discovery. The assistant is not handed the whole database; it is handed a
menu and then asks for what it needs.

## 4. The design choice that matters

There is no `run_sql` tool. That is deliberate. Project 04 showed that a model writing SQL on
raw data was right 27% of the time and never signalled its mistakes. Here the assistant can
only name metrics and dimensions. The metrics layer from project 03 validates the request and
writes the SQL. The assistant's possible mistakes shrink to "picked the wrong metric", which
is visible in the request.

## 5. Guardrails

- **Read-only:** the database is opened read-only.
- **Validated input:** unknown metrics, dimensions, operators or keys are rejected.
- **Helpful errors:** a rejection lists what is allowed, raised as a `ToolError` so the
  assistant sees the message and can retry correctly.
- **Bounded output:** at most 200 rows, with a `truncated` flag.
- **Auditable:** every result includes the SQL that ran.

## 6. How it is tested

The SDK can connect a client to a server inside one Python process. The tests use that to call
the tools exactly as an assistant would. The strongest test replays the 75 metric requests a
model actually wrote during project 04 and checks every answer against the answer key.

## 7. How it runs for real

`mcp.run()` serves over standard input and output. A desktop assistant starts the script as a
subprocess, asks it what tools it has, and calls them during a conversation.

## 8. What you would say in an interview, in 30 seconds

"I built an MCP server that exposes a governed metrics layer to an AI assistant through four
tools. There is no SQL tool by design: the assistant names metrics and the layer writes the
query, read-only, with validated inputs, capped output and the SQL returned for audit. I
tested it through a real MCP client by replaying 75 requests a model had written, and all 75
returned the correct number."
