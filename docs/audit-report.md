# Audit report (PDF)

**Governance → Security audit report → Export PDF**, or:

```bash
agentshield report --days 30 --out audit.pdf     # uses the running gateway, or local data if it is stopped
curl -o audit.pdf "http://127.0.0.1:8765/api/report.pdf?days=30"
```

## Contents

- Executive summary and KPI tiles: requests inspected, threats blocked, secrets/PII redacted, money saved, spend, human approvals
- Control activity: injections, loops, approvals (approved / rejected / expired), PII requests, canary trips, MCP interventions, wallet stops, failovers, exact and semantic cache hits
- Daily activity chart (requests vs blocked)
- Agents table (requests, flagged, spend)
- Threats by type and the most recent security events
- Relevant control areas: SOC 2 CC6.1/6.7, CC7.2/7.3, CC8.1; HIPAA 164.312(b), 164.312(e)(1); ISO 27001 A.8.16

The same data is available as JSON at `/api/report.json?days=N`.

> The report supports evidence collection for audits. It is not a certification and does not by itself establish compliance with any framework.
