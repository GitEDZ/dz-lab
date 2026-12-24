# Drill: 09 MCP Server

Answer out loud before opening each answer. Pass = 7 of 8 without looking.

1. What is MCP in one sentence?
   <details><summary>Answer</summary>An open protocol that lets AI assistants discover and call external tools and data sources in a standard way.</details>

2. What does an assistant actually see of a tool?
   <details><summary>Answer</summary>Its name, description and input schema. It chooses and fills in tools from those alone, so the description is part of the product.</details>

3. Why is there no run_sql tool?
   <details><summary>Answer</summary>Free SQL lets the model make silent mistakes on definitions and data traps. Restricting it to named metrics moves correctness into tested code.</details>

4. Name four guardrails in this server.
   <details><summary>Answer</summary>Read-only connection, validated requests, a 200-row cap with a truncated flag, and the executed SQL returned for audit. Also errors that list valid options.</details>

5. Why should tool errors be descriptive?
   <details><summary>Answer</summary>The model reads the error and retries. "Unknown metric; available: ..." lets it fix the call; a bare failure does not.</details>

6. What is progressive discovery?
   <details><summary>Answer</summary>Give the assistant a small menu first (list metrics), then details on request, instead of loading the full schema into its context.</details>

7. How was the server tested without an AI in the loop?
   <details><summary>Answer</summary>An in-process MCP client called the tools directly, and 75 requests recorded from a real model in project 04 were replayed and checked against the answer key.</details>

8. What has not been verified?
   <details><summary>Answer</summary>A live session with a desktop assistant over stdio, and a multi-step conversation where the assistant chooses tools on its own.</details>
