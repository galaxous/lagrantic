<!-- middle-agentic:memory:start -->
# Project memory (middle-agentic)

This project has a persistent memory shared by all agent tools used here (Cursor, Claude Code, Codex,
Antigravity, Continue), served by the `middle-agentic` MCP server (`memory_search`, `memory_record`).
Always pass `project_dir: "/Users/oguzhan/middle-agentic"` to these tools so they read and write this project's memory.

## Before working
- At the start of a non-trivial task, or whenever the user refers to earlier work ("as we decided",
  "last time", "why did we..."), call `memory_search` with a few specific keywords: component names,
  technologies, error messages. Search again with different words if the first try finds nothing.
- Treat results as hints that may be outdated. Verify them against the code before relying on them.
- Results tagged `[decision]` or `[fact]` are curated and take precedence over raw conversation.

## After working
When something worth remembering happens, call `memory_record` with one short, self-contained sentence
that makes sense without this conversation:
- `role: "decision"`: an architectural or product choice and its reason.
  Example: "Auth uses JWT in httpOnly cookies because the mobile app shares the API."
- `role: "fact"`: a stable project fact (setup, conventions, environments, commands).
  Example: "Tests run with `pytest -q`; integration tests need the gateway on port 8000."
- `role: "note"`: anything else useful later (root cause of a bug, a gotcha, an open TODO).

## Guidelines
- One fact per record. Prefer a few precise records over long summaries.
- When a decision replaces an earlier one, record the new decision and say what it supersedes.
- Never record secrets, API keys, tokens, passwords or personal data.
- Don't record what the code or git history already shows plainly.
<!-- middle-agentic:memory:end -->

## Release & Deployment Workflow (RackNerd)
- **Local Development:** UI (`ui/web` + `ui/server`) and backend changes may be built and tested locally against the RackNerd gateway over Tailscale (`http://100.123.100.108:8000`).
- **Production Releases:** Whenever UI or backend work is completed, always commit, bump/tag a new `v*` release (`git tag v0.x.y && git push origin main --tags`) so GitHub Actions builds all platform artifacts (`linux-x86_64`, `macos-arm64`, `macos-x86_64`), and upgrade RackNerd from that release (`racknerd-ops`) rather than compiling Rust/Node directly on the VPS.
