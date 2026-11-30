"""
Security audit report as a PDF (v4).

A tiny dependency-free PDF writer (standard Helvetica fonts, text, rectangles
and lines) plus the AgentShield audit report layout. Works inside the
standalone executables, no reportlab needed.
"""
import time
from typing import Any, Dict, List, Tuple

W, H = 595.0, 842.0  # A4 in points
M = 48.0
RGB = Tuple[float, float, float]

INK: RGB = (0.07, 0.09, 0.15)
MUTED: RGB = (0.42, 0.46, 0.55)
LINE: RGB = (0.88, 0.9, 0.94)
CYAN: RGB = (0.0, 0.62, 0.78)
VIOLET: RGB = (0.42, 0.34, 0.9)
GREEN: RGB = (0.06, 0.62, 0.42)
RED: RGB = (0.86, 0.2, 0.3)
AMBER: RGB = (0.85, 0.55, 0.05)
PANEL: RGB = (0.965, 0.972, 0.985)
DARK: RGB = (0.04, 0.05, 0.09)


def _esc(s: str) -> str:
    s = str(s).encode("cp1252", "replace").decode("cp1252")
    return s.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)").replace("\r", "").replace("\n", " ")


def text_width(s: str, size: float, bold: bool = False) -> float:
    return len(str(s)) * size * (0.56 if bold else 0.52)


class PDF:
    def __init__(self):
        self.pages: List[List[str]] = []
        self.new_page()

    def new_page(self) -> None:
        self.pages.append([])

    @property
    def ops(self) -> List[str]:
        return self.pages[-1]

    def text(self, x: float, y: float, s: str, size: float = 10, bold: bool = False, color: RGB = INK, align: str = "left") -> None:
        if align == "right":
            x -= text_width(s, size, bold)
        elif align == "center":
            x -= text_width(s, size, bold) / 2
        self.ops.append(f"BT /{'F2' if bold else 'F1'} {size:.1f} Tf {color[0]:.3f} {color[1]:.3f} {color[2]:.3f} rg "
                        f"{x:.1f} {y:.1f} Td ({_esc(s)}) Tj ET")

    def rect(self, x: float, y: float, w: float, h: float, fill: RGB) -> None:
        self.ops.append(f"{fill[0]:.3f} {fill[1]:.3f} {fill[2]:.3f} rg {x:.1f} {y:.1f} {w:.1f} {h:.1f} re f")

    def line(self, x1: float, y1: float, x2: float, y2: float, color: RGB = LINE, width: float = 0.8) -> None:
        self.ops.append(f"{color[0]:.3f} {color[1]:.3f} {color[2]:.3f} RG {width:.2f} w {x1:.1f} {y1:.1f} m {x2:.1f} {y2:.1f} l S")

    def build(self) -> bytes:
        objs: List[bytes] = []
        n_pages = len(self.pages)
        # 1 catalog, 2 pages, 3 F1, 4 F2, then (page, content) pairs
        kids = " ".join(f"{5 + i * 2} 0 R" for i in range(n_pages))
        objs.append(b"<< /Type /Catalog /Pages 2 0 R >>")
        objs.append(f"<< /Type /Pages /Kids [{kids}] /Count {n_pages} >>".encode())
        objs.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>")
        objs.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>")
        for i, ops in enumerate(self.pages):
            stream = "\n".join(ops).encode("cp1252", "replace")
            objs.append(f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {W:.0f} {H:.0f}] "
                        f"/Resources << /Font << /F1 3 0 R /F2 4 0 R >> >> /Contents {6 + i * 2} 0 R >>".encode())
            objs.append(f"<< /Length {len(stream)} >>\nstream\n".encode() + stream + b"\nendstream")
        out = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
        offsets = []
        for i, body in enumerate(objs, start=1):
            offsets.append(len(out))
            out += f"{i} 0 obj\n".encode() + body + b"\nendobj\n"
        xref = len(out)
        out += f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode()
        out += b"".join(f"{o:010d} 00000 n \n".encode() for o in offsets)
        out += f"trailer\n<< /Size {len(objs) + 1} /Root 1 0 R /Info << /Producer (AgentShield) /Title (AgentShield Security Audit Report) >> >>\nstartxref\n{xref}\n%%EOF\n".encode()
        return bytes(out)


def _money(v: float) -> str:
    return f"${v:,.4f}" if v < 100 else f"${v:,.2f}"


def build_audit_report(d: Dict[str, Any]) -> bytes:
    pdf = PDF()
    t = d.get("totals", {})
    y = H

    # Header band
    pdf.rect(0, H - 118, W, 118, DARK)
    pdf.rect(0, H - 121, W, 3, CYAN)
    pdf.text(M, H - 58, "AgentShield", 24, True, (0.93, 0.95, 0.98))
    pdf.text(M, H - 80, "Security & Compliance Audit Report", 13, False, (0.6, 0.85, 0.95))
    pdf.text(W - M, H - 58, f"v{d.get('version', '')}", 10, True, (0.6, 0.85, 0.95), "right")
    pdf.text(W - M, H - 76, f"Period: {d.get('period_label', '')}", 9, False, (0.75, 0.78, 0.85), "right")
    pdf.text(W - M, H - 90, f"Generated: {time.strftime('%Y-%m-%d %H:%M', time.localtime(d.get('generated', time.time())))}",
             9, False, (0.75, 0.78, 0.85), "right")
    y = H - 150

    # Executive summary
    pdf.text(M, y, "Executive summary", 14, True)
    y -= 18
    summary = (f"AgentShield inspected {t.get('requests', 0):,} AI requests from {len(d.get('agents', []))} agent(s). "
               f"It blocked {t.get('threats_blocked', 0):,} threat(s), redacted {t.get('pii_redactions', 0):,} sensitive value(s) "
               f"and saved {_money(t.get('saved_usd', 0.0))} through caching.")
    for line in _wrap(summary, 100):
        pdf.text(M, y, line, 10, False, MUTED)
        y -= 14
    y -= 10

    # KPI tiles
    tiles = [("Requests inspected", f"{t.get('requests', 0):,}", CYAN), ("Threats blocked", f"{t.get('threats_blocked', 0):,}", RED),
             ("Secrets / PII redacted", f"{t.get('pii_redactions', 0):,}", AMBER), ("Money saved", _money(t.get("saved_usd", 0.0)), GREEN),
             ("Spend", _money(t.get("spent_usd", 0.0)), VIOLET), ("Human approvals", f"{t.get('approved', 0)} / {t.get('rejected', 0)}", CYAN)]
    tw, th, gap = (W - 2 * M - 2 * 12) / 3, 58, 12
    for i, (label, value, col) in enumerate(tiles):
        cx, cy = M + (i % 3) * (tw + gap), y - th - (i // 3) * (th + gap)
        pdf.rect(cx, cy, tw, th, PANEL)
        pdf.rect(cx, cy, 3, th, col)
        pdf.text(cx + 14, cy + th - 20, label, 8.5, False, MUTED)
        pdf.text(cx + 14, cy + 14, value, 17, True, INK)
    y -= 2 * th + gap + 28

    # Controls table
    pdf.text(M, y, "Control activity", 14, True)
    y -= 8
    rows = [
        ("Prompt-injection attempts blocked", t.get("injections", 0)),
        ("Runaway loops / circuit trips", t.get("loops", 0)),
        ("Dangerous tool calls held for approval", t.get("approvals_total", 0)),
        ("  - approved by a human", t.get("approved", 0)),
        ("  - rejected or expired (fail-closed)", t.get("rejected", 0)),
        ("Requests carrying secrets or PII (redacted)", t.get("pii_requests", 0)),
        ("Canary tokens tripped (exfiltration attempts)", t.get("canary", 0)),
        ("MCP firewall interventions", t.get("mcp", 0)),
        ("Per-agent wallet stops", t.get("wallet", 0)),
        ("Provider failovers (outages absorbed)", t.get("failover", 0)),
        ("Responses served from exact cache", t.get("cache_hits", 0)),
        ("Responses served from semantic cache", t.get("semantic_hits", 0)),
    ]
    y = _table(pdf, y, ["Control", "Count"], [[r[0], f"{r[1]:,}"] for r in rows], [380, 119])
    y -= 22

    # Daily activity chart
    daily = d.get("daily", [])
    if daily:
        if y < 230:
            pdf.new_page()
            y = H - M
        pdf.text(M, y, "Daily activity", 14, True)
        pdf.rect(W - M - 118, y + 1, 7, 7, (0.75, 0.9, 0.96))
        pdf.text(W - M - 107, y + 1, "requests", 8, False, MUTED)
        pdf.rect(W - M - 52, y + 1, 7, 7, RED)
        pdf.text(W - M - 41, y + 1, "blocked", 8, False, MUTED)
        y -= 16
        ch, cw = 120, W - 2 * M
        peak = max([r[1] for r in daily] + [1])
        bw = cw / max(len(daily), 1)
        base = y - ch
        pdf.line(M, base, W - M, base)
        for i, (day, req, blocked) in enumerate(daily):
            bx = M + i * bw + bw * 0.15
            h1 = (req / peak) * (ch - 14)
            pdf.rect(bx, base, bw * 0.7, max(h1, 0.5), (0.75, 0.9, 0.96))
            if blocked:
                pdf.rect(bx, base, bw * 0.7, max((blocked / peak) * (ch - 14), 1.5), RED)
            if len(daily) <= 14 or i % max(len(daily) // 10, 1) == 0:
                pdf.text(bx + bw * 0.35, base - 11, day[5:], 6.5, False, MUTED, "center")
        y = base - 34

    # Agents
    agents = d.get("agents", [])[:12]
    if agents:
        if y < 200:
            pdf.new_page()
            y = H - M
        pdf.text(M, y, "Agents", 14, True)
        y -= 8
        y = _table(pdf, y, ["Agent", "Requests", "Flagged", "Spend"],
                   [[a["agent"], f"{a['requests']:,}", f"{a.get('flagged', 0):,}", _money(a.get("cost_usd", 0))] for a in agents],
                   [250, 80, 80, 89])
        y -= 22

    # Threat breakdown
    threats = d.get("threat_types", {})
    if threats:
        if y < 160:
            pdf.new_page()
            y = H - M
        pdf.text(M, y, "Threats by type", 14, True)
        y -= 8
        y = _table(pdf, y, ["Type", "Count"], [[k, f"{v:,}"] for k, v in sorted(threats.items(), key=lambda kv: -kv[1])], [380, 119])
        y -= 22

    # Recent events
    events = d.get("events", [])[:15]
    if events:
        if y < 200:
            pdf.new_page()
            y = H - M
        pdf.text(M, y, "Recent security events", 14, True)
        y -= 8
        y = _table(pdf, y, ["Time", "Type", "Event"],
                   [[time.strftime("%m-%d %H:%M", time.localtime(e["time"])), e["kind"], e["title"][:70]] for e in events], [80, 70, 349])
        y -= 22

    # Compliance mapping
    if y < 250:
        pdf.new_page()
        y = H - M
    pdf.text(M, y, "Relevant control areas (informational)", 14, True)
    y -= 8
    mapping = [
        ["SOC 2 CC6.1 / CC6.7", "Restrict and protect data in transmission", "PII & secret redaction before requests leave"],
        ["SOC 2 CC7.2 / CC7.3", "Monitor for anomalies and security events", "Injection guard, loop breaker, canary, alerts"],
        ["SOC 2 CC8.1", "Authorize changes to systems", "Human approval of destructive tool calls"],
        ["HIPAA 164.312(b)", "Audit controls", "Request log, flight recorder, this report"],
        ["HIPAA 164.312(e)(1)", "Transmission security", "PII redaction, offline mode to local models"],
        ["ISO 27001 A.8.16", "Monitoring activities", "Telemetry, per-agent attribution, alerts"],
    ]
    y = _table(pdf, y, ["Framework", "Area", "AgentShield evidence"], mapping, [100, 180, 219], size=7.6)
    y -= 18
    note = ("This report supports evidence collection for audits. It is not a certification and does not by itself "
            "establish compliance with SOC 2, HIPAA, ISO 27001 or any other framework.")
    for line in _wrap(note, 110):
        pdf.text(M, y, line, 8, False, MUTED)
        y -= 11

    # Footer on every page
    for i, ops in enumerate(pdf.pages):
        pdf.pages[i] = ops + [f"BT /F1 8 Tf {MUTED[0]} {MUTED[1]} {MUTED[2]} rg {M:.1f} 26 Td "
                              f"(AgentShield {_esc(d.get('version', ''))} - local-first gateway & firewall for AI agents) Tj ET",
                              f"BT /F1 8 Tf {MUTED[0]} {MUTED[1]} {MUTED[2]} rg {W - M - 50:.1f} 26 Td (Page {i + 1} of {len(pdf.pages)}) Tj ET"]
    return pdf.build()


def _wrap(s: str, width: int) -> List[str]:
    words, lines, cur = s.split(), [], ""
    for w in words:
        if len(cur) + len(w) + 1 > width:
            lines.append(cur)
            cur = w
        else:
            cur = (cur + " " + w).strip()
    return lines + ([cur] if cur else [])


def _table(pdf: PDF, y: float, header: List[str], rows: List[List[str]], widths: List[float], size: float = 9) -> float:
    rh = 18
    pdf.rect(M, y - rh, sum(widths), rh, PANEL)
    x = M
    for h, w in zip(header, widths):
        pdf.text(x + 8, y - 12.5, h.upper(), 7.5, True, MUTED)
        x += w
    y -= rh
    for row in rows:
        if y < 70:
            pdf.new_page()
            y = H - M
        x = M
        for j, (cell, w) in enumerate(zip(row, widths)):
            maxc = int((w - 12) / (size * 0.5))
            cell = str(cell)
            pdf.text(x + 8, y - 12.5, cell if len(cell) <= maxc else cell[:maxc - 1] + "…", size, False, INK)
            x += w
        pdf.line(M, y - rh, M + sum(widths), y - rh)
        y -= rh
    return y
