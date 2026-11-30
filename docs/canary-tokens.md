# Canary tokens & honeypot

Prompt injection often aims to make a model reveal secrets from its context. Canary tokens detect that moment.

## How it works

When enabled (**Control → Canary tokens**), every forwarded request gets an extra instruction containing:

- a **decoy key** that looks like a real API key (`OPS_SERVICE_KEY=sk-proj-…`), and
- a **decoy runbook URL** (`http://<gateway>/canary/<id>`).

Neither is real and no honest answer ever contains them. So:

| Where it shows up | Meaning | What AgentShield does |
| :--- | :--- | :--- |
| In the model's answer or tool arguments | The model was manipulated into leaking context | Response **withheld**, event + alert (`X-AgentShield-Canary: tripped`) |
| In a later request | Someone is reusing the "stolen" key through the gateway | Request blocked with 403, event with client IP |
| A hit on `/canary/<id>` | Something followed the decoy link (e.g. an agent with a browsing tool obeying injected instructions) | Logged with **IP address, user agent and X-Forwarded-For**, alert |

Decoys are added after caching, inspection and recording, so they never pollute the cache, telemetry or recorder. **Rotate canary** replaces both.

## Notes

- Streams can't be recalled: a leak in a streamed answer is detected and alerted, but the text already reached the client.
- The IP you see for a honeypot hit is whoever requested the URL from the gateway. If the gateway is only on localhost, that will be a local process; expose it (with an [access token](security.md)) to catch external callers.
- Decoys add a few dozen tokens to each request.
