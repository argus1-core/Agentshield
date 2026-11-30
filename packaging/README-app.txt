Custos - local-first gateway & firewall for every AI agent
================================================================

START
  Windows : double-click Custos.exe
            (first run: if SmartScreen appears, click "More info" > "Run anyway")
  macOS   : right-click Custos > Open  (first run only, the app is not notarized)
  Linux   : ./Custos

A console window shows the gateway addresses and the dashboard opens in its
own app window. Keep the console open while you use Custos; close it to stop.

CONNECT YOUR AGENTS
  OpenAI-compatible tools : base URL  http://127.0.0.1:8765/v1
  Claude Code / Anthropic : ANTHROPIC_BASE_URL=http://127.0.0.1:8765
  The dashboard's Integration hub has copy-paste setup for 49 tools.

PROVIDER KEYS (optional)
  Set environment variables before starting, e.g.
    Windows PowerShell : $env:GROQ_API_KEY = "..."
    macOS / Linux      : export GROQ_API_KEY=...
  then use models like  groq/llama-3.3-70b-versatile

INSTALL AS AN APP
  In the dashboard click "Install app" (Chrome / Edge) to pin Custos
  to your Start menu, Dock or desktop.

Docs: https://github.com/argus1-core/Custos
