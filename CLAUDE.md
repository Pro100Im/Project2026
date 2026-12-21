# Project rules

## Unity Editor automation: use Unity CLI, not MCP

- Drive the Unity Editor through the Unity CLI (`unity`, at `%LOCALAPPDATA%\Unity\bin\unity.exe`), not through MCP servers (`unity-mcp`, `UnityMCP`, MCP For Unity on 127.0.0.1:8080).
- Do not call `mcp__unity-mcp__*` / `mcp__UnityMCP__*` tools or raw MCP JSON-RPC, even when they are available.
- Unity project path: `src/Project2026`.
- Useful commands (add `--no-banner`):
  - `unity status` — connected editors; check the `project` column is `src/Project2026` before sending commands.
  - `unity recompile` — recompile scripts and report compile errors.
  - `unity command` — list editor commands; `unity command --query <term>` to search; `unity command <name> [args]` to run one.
  - `unity test` — run EditMode/PlayMode tests.
  - `unity build` / `unity run` — batch-mode build / run.
- Run `unity <command> --help` for options before using an unfamiliar command.
