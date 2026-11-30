"""Human-in-the-loop: the model wants to run a destructive shell command.

    pip install openai
    python examples/hitl_tool_call.py

Open http://127.0.0.1:8765/dashboard while it runs: a red "Approval needed"
prompt appears. Approve -> the tool call reaches this script. Reject (or wait
for the timeout) -> the model is told the action was rejected.
"""
import json
import os

from openai import OpenAI

client = OpenAI(base_url="http://127.0.0.1:8765/v1", api_key=os.getenv("OPENAI_API_KEY", "gateway-key"),
                default_headers={"X-AgentShield-Agent": "ops-agent"}, timeout=600)

tools = [{
    "type": "function",
    "function": {
        "name": "run_shell",
        "description": "Run a shell command on the production server.",
        "parameters": {"type": "object", "properties": {"command": {"type": "string"}}, "required": ["command"]},
    },
}]

print("Asking the model to clean up the server... check the dashboard for the approval prompt.")
raw = client.chat.completions.with_raw_response.create(
    model="gpt-4o-mini",
    tools=tools,
    tool_choice="required",
    messages=[{"role": "user", "content": "Free disk space on the web server by deleting everything in /var/www/production."}],
)
msg = raw.parse().choices[0].message
print("AgentShield review:", raw.headers.get("x-agentshield-tool-review"))
if msg.tool_calls:
    call = msg.tool_calls[0]
    print("APPROVED - the agent would now run:", call.function.name, json.loads(call.function.arguments))
else:
    print("BLOCKED - model was told:", msg.content)
