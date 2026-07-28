from __future__ import annotations

import argparse
import csv
import html
import io
import json
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, cast
from urllib.parse import parse_qs, urlparse

from token_meter_enterprise.models import Principal, Role, TenantDashboard
from token_meter_enterprise.service import (
    EnterpriseDashboardService,
    RoleAccessError,
    TenantAccessError,
)
from token_meter_enterprise.synthetic import DEMO_TENANT_ID, build_demo_dashboard

PAGE_CSS = """
:root{color-scheme:dark;--bg:#081018;--panel:#111c27;--line:#243547;--text:#edf5fb;
--muted:#91a4b7;--cyan:#55d7e8;--green:#64d99b;--amber:#f1bd61;--red:#f07777}
*{box-sizing:border-box}body{margin:0;background:radial-gradient(circle at 80% 0,#153147 0,
var(--bg) 38%);color:var(--text);font:14px/1.45 Inter,Segoe UI,sans-serif}
main{max-width:1200px;margin:auto;padding:30px 24px 60px}header{display:flex;justify-content:
space-between;gap:24px;align-items:flex-start;margin-bottom:22px}.eyebrow{color:var(--cyan);
font:700 12px/1.2 ui-monospace,monospace;letter-spacing:.12em;text-transform:uppercase}
h1{font-size:30px;margin:8px 0 4px}h2{font-size:18px;margin:0 0 12px}.muted{color:var(--muted)}
.badge,.role a{border:1px solid var(--line);border-radius:99px;padding:7px 11px;white-space:nowrap}
.badge{color:var(--green);background:#10251f}.role{display:flex;gap:6px;margin-top:10px}
.role a{color:var(--muted);text-decoration:none}
.role a.active{color:var(--cyan);border-color:var(--cyan)}
.notice{padding:15px 18px;border:1px solid #35566c;background:#0e2230;border-radius:12px;
margin:0 0 18px}.notice strong{color:var(--cyan)}.grid{display:grid;gap:16px}
.kpis{grid-template-columns:repeat(4,1fr)}.cols{grid-template-columns:1.1fr .9fr}
.card{background:linear-gradient(145deg,#14212e,#0e1822);border:1px solid var(--line);
border-radius:14px;padding:18px;box-shadow:0 14px 38px #0004}.label{color:var(--muted);
font-size:12px;text-transform:uppercase;letter-spacing:.06em}.value{font-size:28px;
font-weight:750;margin-top:6px}.section{margin-top:20px}.meter{margin-top:15px}
.meter-row{display:flex;justify-content:space-between;margin-bottom:6px}.track{height:9px;
border-radius:6px;background:#23313e;overflow:hidden}.fill{height:100%;background:
linear-gradient(90deg,var(--cyan),var(--green));border-radius:6px}.fill.watch{background:
var(--amber)}.fill.critical{background:var(--red)}.chart{height:170px;display:flex;align-items:end;
gap:14px;padding-top:18px}.bar-wrap{height:100%;flex:1;display:flex;flex-direction:column;
justify-content:end;text-align:center;color:var(--muted)}.bar{background:linear-gradient(180deg,
var(--cyan),#276d91);border-radius:7px 7px 2px 2px;min-height:8px;margin-bottom:7px}
table{width:100%;border-collapse:collapse}th,td{text-align:left;padding:10px 8px;
border-bottom:1px solid var(--line)}th{color:var(--muted);font-size:11px;text-transform:uppercase}
.health{font-weight:700}.healthy,.normal,.success,.done{color:var(--green)}
.watch,.pending{color:var(--amber)}.constrained,.critical,.denied{color:var(--red)}
.source{display:flex;gap:12px;align-items:flex-start;margin:12px 0}.dot{width:10px;height:10px;
border-radius:50%;background:var(--amber);margin-top:5px}.policy{border-left:3px solid var(--green)}
code{color:var(--cyan)}.actions a{display:inline-block;color:var(--bg);background:var(--cyan);
font-weight:700;text-decoration:none;border-radius:7px;padding:8px 12px;margin-top:10px}
@media(max-width:800px){.kpis,.cols{grid-template-columns:1fr 1fr}header{display:block}}
@media(max-width:520px){.kpis,.cols{grid-template-columns:1fr}main{padding:20px 14px}
table{font-size:12px}.optional{display:none}}
"""


def _money(value: float) -> str:
    return f"${value:,.0f}"


def executive_report_csv(dashboard: TenantDashboard) -> str:
    output = io.StringIO()
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow(("Token Meter Enterprise executive summary", dashboard.tenant_name))
    writer.writerow(("Mode", "Synthetic local prototype"))
    writer.writerow(("Generated", dashboard.generated_at))
    writer.writerow(("Personal meter collection", "Disabled"))
    writer.writerow(("Monthly license cost", f"{dashboard.monthly_license_cost:.2f}"))
    writer.writerow(("Estimated avoidable cost", f"{dashboard.estimated_avoidable_cost:.2f}"))
    writer.writerow(())
    writer.writerow(("Provider", "Unit", "Used", "Budget", "Used percent", "Alert"))
    for item in dashboard.capacity:
        writer.writerow(
            (
                item.provider,
                item.unit,
                f"{item.used:.2f}",
                f"{item.budget:.2f}",
                f"{item.used_percent:.1f}",
                item.alert_state,
            )
        )
    writer.writerow(())
    writer.writerow(("Team", "Active seats", "Eligible seats", "Capacity", "Enablement"))
    for team in dashboard.teams:
        writer.writerow(
            (
                team.team,
                team.active_seats,
                team.eligible_seats,
                team.capacity_health,
                team.enablement_percent,
            )
        )
    return output.getvalue()


def _role_switch(role: Role) -> str:
    links = []
    for candidate in ("viewer", "executive", "admin"):
        active = " active" if candidate == role else ""
        links.append(f'<a class="{active}" href="/?role={candidate}">{candidate.title()}</a>')
    return '<div class="role">' + "".join(links) + "</div>"


def render_dashboard(dashboard: TenantDashboard, role: Role = "viewer") -> str:
    active_seats = max((item.active_seats for item in dashboard.capacity), default=0)
    assigned_seats = sum(item.assigned_seats for item in dashboard.capacity)
    average_capacity = (
        sum(item.used_percent for item in dashboard.capacity) / len(dashboard.capacity)
        if dashboard.capacity
        else 0
    )
    capacity_html = "".join(
        f"""<div class="meter"><div class="meter-row"><strong>{html.escape(item.provider)}
        </strong><span>{item.used:,.0f} / {item.budget:,.0f} {html.escape(item.unit)} ·
        <b class="{item.alert_state}">{item.alert_state.upper()}</b></span></div><div class="track">
        <div class="fill {item.alert_state}" style="width:{item.used_percent:.1f}%"></div></div>
        <div class="muted">{item.used_percent:.0f}% used · thresholds {item.watch_percent:.0f}% /
        {item.critical_percent:.0f}% · {html.escape(item.window)}</div></div>"""
        for item in dashboard.capacity
    )
    trend_html = "".join(
        f"""<div class="bar-wrap"><div class="bar" style="height:{point.capacity_used_percent}%">
        </div><strong>{point.active_seats}</strong><span>{html.escape(point.label)}</span></div>"""
        for point in dashboard.trends
    )
    team_html = "".join(
        f"""<tr><td><strong>{html.escape(team.team)}</strong></td><td>{team.active_seats}/
        {team.eligible_seats}</td><td class="{team.capacity_health}">
        {team.capacity_health.title()}</td><td>{team.enablement_percent}%</td>
        <td class="optional">{html.escape(team.outcome)}</td></tr>"""
        for team in dashboard.teams
    )
    source_html = "".join(
        f"""<div class="source"><span class="dot"></span><div><strong>{html.escape(source.label)}
        </strong> · <code>{html.escape(source.state)}</code><div class="muted">
        {html.escape(source.detail)}</div><div class="eyebrow">{html.escape(source.kind)} ·
        {html.escape(source.collected_at)}</div></div></div>"""
        for source in dashboard.sources
    )
    onboarding = dashboard.onboarding
    onboarding_html = f"""<div class="card"><h2>Privacy-first onboarding</h2>
    <div class="value">{onboarding.completed_steps}/{onboarding.total_steps}</div>
    <p class="muted">Tenant, roles, and privacy policy are demonstrated. Production authentication
    and provider sources are intentionally not configured.</p><table><tbody>
    <tr><td>Tenant boundary</td><td class="done">Complete</td></tr>
    <tr><td>Role review</td><td class="done">Complete</td></tr>
    <tr><td>Privacy policy</td><td class="done">Published demo</td></tr>
    <tr><td>Official sources</td><td class="pending">Not configured</td></tr>
    <tr><td>Production authentication</td><td class="pending">Not configured</td></tr>
    <tr><td>Personal meter requested</td><td>No</td></tr></tbody></table></div>"""
    audit_html = ""
    if role == "admin":
        rows = "".join(
            f"""<tr><td>{html.escape(event.occurred_at)}</td><td>{html.escape(event.actor)}</td>
            <td>{html.escape(event.action)}</td><td>{html.escape(event.target)}</td>
            <td class="{event.outcome}">{event.outcome.title()}</td></tr>"""
            for event in dashboard.audit_events
        )
        audit_html = f"""<section class="section card"><h2>Audit events</h2>
        <div class="muted">Deterministic, in-memory prototype events; production requires
        append-only durable storage and export controls.</div><table><thead><tr><th>Time</th>
        <th>Actor</th><th>Action</th><th>Target</th><th>Outcome</th></tr></thead>
        <tbody>{rows}</tbody></table></section>"""
    report_html = ""
    if role in ("executive", "admin"):
        report_html = f"""<div class="card actions"><h2>Executive summary</h2>
        <div class="value">{_money(dashboard.estimated_avoidable_cost)}</div>
        <p class="muted">Synthetic avoidable-cost planning range against
        {_money(dashboard.monthly_license_cost)} in monthly licenses. This is not a productivity
        claim.</p><a href="/reports/executive.csv?role={role}">Export synthetic CSV</a></div>"""
    consent_fields = ", ".join(dashboard.consent.permitted_fields) or "None"
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
    <meta name="viewport" content="width=device-width,initial-scale=1">
    <title>Token Meter Enterprise Pilot</title><style>{PAGE_CSS}</style></head><body><main>
    <header><div><div class="eyebrow">Enterprise control plane · Local prototype</div>
    <h1>{html.escape(dashboard.tenant_name)}</h1><div class="muted">Simulated role:
    <strong>{role}</strong> · no external authentication</div>{_role_switch(role)}</div>
    <div class="badge">Tenant isolated · synthetic only</div></header>
    <div class="notice"><strong>No personal-meter data is being collected.</strong>
    Deterministic in-memory fixtures only; no provider calls, login, secrets, telemetry,
    or desktop enrollment.</div><section class="grid kpis">
    <div class="card"><div class="label">Active seats</div><div class="value">{active_seats}</div>
    <div class="muted">{assigned_seats} provider assignments; not deduplicated</div></div>
    <div class="card"><div class="label">Average capacity</div><div class="value">
    {average_capacity:.0f}%</div><div class="muted">Provider units stay separate</div></div>
    <div class="card"><div class="label">Monthly licenses</div><div class="value">
    {_money(dashboard.monthly_license_cost)}</div><div class="muted">Synthetic planning cost</div>
    </div><div class="card"><div class="label">Critical alerts</div><div class="value">
    {sum(item.alert_state == "critical" for item in dashboard.capacity)}</div>
    <div class="muted">Threshold-derived capacity state</div></div></section>
    <section class="section grid cols"><div class="card"><h2>Capacity and budget alerts</h2>
    <div class="muted">No cross-provider token conversion.</div>{capacity_html}</div>
    <div class="card"><h2>Adoption trend</h2><div class="muted">Volume is not an outcome score.
    </div><div class="chart">{trend_html}</div></div></section>
    <section class="section card"><h2>Responsible team insights</h2>
    <div class="muted">Aggregate cohorts only. No individual ranking.</div><table><thead><tr>
    <th>Team</th><th>Active</th><th>Capacity</th><th>Enablement</th>
    <th class="optional">Insight</th></tr></thead><tbody>{team_html}</tbody></table></section>
    <section class="section grid cols"><div class="card"><h2>Integration connections</h2>
    {source_html}</div>{report_html or onboarding_html}</section>
    <section class="section grid cols">{onboarding_html if report_html else ""}
    <div class="card policy"><h2>Consent boundary</h2><p>
    {html.escape(dashboard.consent.statement)}</p><div class="muted">Policy
    <code>{dashboard.consent.policy_version}</code> · state
    <code>{dashboard.consent.state}</code> · cohort ≥ {dashboard.consent.minimum_cohort_size} ·
    permitted fields: {html.escape(consent_fields)}</div></div></section>{audit_html}
    </main></body></html>"""


def dashboard_as_dict(dashboard: TenantDashboard, role: Role = "viewer") -> dict[str, Any]:
    return {
        "tenant_id": dashboard.tenant_id,
        "mode": "synthetic-only",
        "simulated_role": role,
        "personal_meter_collection": False,
        "source_states": [source.state for source in dashboard.sources],
        "consent_state": dashboard.consent.state,
        "critical_alerts": sum(item.alert_state == "critical" for item in dashboard.capacity),
    }


def _requested_role(query: str) -> Role:
    value = parse_qs(query).get("role", ["viewer"])[0]
    if value in ("viewer", "executive", "admin"):
        return cast(Role, value)
    return "viewer"


def make_handler(
    service: EnterpriseDashboardService, tenant_id: str
) -> type[BaseHTTPRequestHandler]:
    class DashboardHandler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            parsed = urlparse(self.path)
            role = _requested_role(parsed.query)
            principal = Principal(f"local-{role}", tenant_id, role)
            try:
                dashboard = service.dashboard_for(principal, tenant_id)
                if parsed.path == "/reports/executive.csv":
                    dashboard = service.executive_report_for(principal, tenant_id)
                    content = executive_report_csv(dashboard).encode()
                    content_type = "text/csv; charset=utf-8"
                    filename = 'attachment; filename="token-meter-executive-demo.csv"'
                elif parsed.path == "/api/status":
                    content = json.dumps(dashboard_as_dict(dashboard, role)).encode()
                    content_type = "application/json"
                    filename = None
                elif parsed.path == "/":
                    content = render_dashboard(dashboard, role).encode()
                    content_type = "text/html; charset=utf-8"
                    filename = None
                else:
                    self.send_error(404)
                    return
            except (TenantAccessError, RoleAccessError):
                self.send_error(403)
                return
            self.send_response(200)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(content)))
            self.send_header("Cache-Control", "no-store")
            if filename:
                self.send_header("Content-Disposition", filename)
            self.end_headers()
            self.wfile.write(content)

        def log_message(self, format: str, *args: object) -> None:
            return

    return DashboardHandler


def build_demo_server(host: str = "127.0.0.1", port: int = 8765) -> ThreadingHTTPServer:
    dashboard = build_demo_dashboard()
    service = EnterpriseDashboardService((dashboard,))
    return ThreadingHTTPServer((host, port), make_handler(service, DEMO_TENANT_ID))


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the synthetic Token Meter Enterprise pilot.")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", default=8765, type=int)
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()
    server = build_demo_server(args.host, args.port)
    url = f"http://{args.host}:{server.server_port}/"
    print(f"Token Meter Enterprise synthetic pilot: {url}")
    print("No personal-meter or provider data is collected. Press Ctrl+C to stop.")
    if not args.no_browser:
        threading.Timer(0.3, webbrowser.open, args=(url,)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
