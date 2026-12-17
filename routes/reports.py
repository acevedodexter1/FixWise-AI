"""Technician report: an on-screen page and a PDF download.

Two ways in:
  /troubleshoot/report[.pdf]               the signed-in interview in this browser
  /dashboard/session/<id>/report[.pdf]     a saved session (its owner only)
"""
from io import BytesIO

from flask import Blueprint, abort, make_response, redirect, render_template, send_file, url_for
from flask_login import current_user, login_required

from extensions import db
from models import TroubleshootingSession
from routes.troubleshoot import _get_ts
from services import brand_service
from services import decision_tree_service as tree
from services import device_service, reference_service, report_service, time_service
from services import troubleshooting_service as store

reports_bp = Blueprint("reports", __name__)


def _private(response):
    """Reports describe someone's computer problem, so browsers and proxies should not keep a copy."""
    response.headers["Cache-Control"] = "no-store"
    return response


def _current_report():
    ts = _get_ts()
    if not ts:
        return None
    try:
        node = tree.get_node(ts["node"])
    except KeyError:
        return None
    return report_service.build_report(
        problem=ts["problem"],
        category=ts["category"],
        node=node,
        history=ts["history"],
        analysis=ts.get("analysis"),
        reference=report_service.reference_for(ts.get("db_id")),
        device=device_service.snapshot_for(ts.get("db_id")),
        references=reference_service.for_session(
            ts, brand=ts.get("brand_key"), category=ts.get("category"), current_node=node,
        ),
    )


def _saved_report(session_id):
    row = db.session.get(TroubleshootingSession, session_id)
    if row is None or row.user_id != current_user.id:
        abort(404)
    analysis = store.load_analysis(row.id)
    device = device_service.snapshot_for(row.id)
    history = row.timeline()
    try:
        node = tree.get_node(row.current_node)
    except KeyError:
        abort(404, description="This saved session uses steps that are no longer available.")
    return report_service.build_report(
        problem=row.problem_description,
        category=row.category,
        node=node,
        history=history,
        status=row.status,
        analysis=analysis,
        reference=report_service.reference_for(row.id),
        started=time_service.to_display(row.created_at) if row.created_at else None,
        device=device,
        references=reference_service.for_session(
            {"analysis": analysis, "history": history},
            brand=brand_service.normalize((device or {}).get("brand")),
            category=row.category,
        ),
    )


def _page(report, pdf_url, back_url, back_label):
    html = render_template(
        "troubleshoot/report.html",
        report=report,
        text=report_service.as_text(report),
        pdf_url=pdf_url,
        back_url=back_url,
        back_label=back_label,
    )
    return _private(make_response(html))


def _pdf(report):
    response = send_file(
        BytesIO(report_service.build_pdf(report)),
        mimetype="application/pdf",
        as_attachment=True,
        download_name=report["filename"],
    )
    return _private(response)


@reports_bp.route("/troubleshoot/report")
@login_required
def current_report():
    report = _current_report()
    if report is None:
        return redirect(url_for("home.home"))
    return _page(report, url_for("reports.current_pdf"), url_for("troubleshoot.interview"), "Back to result")


@reports_bp.route("/troubleshoot/report.pdf")
@login_required
def current_pdf():
    report = _current_report()
    if report is None:
        return redirect(url_for("home.home"))
    return _pdf(report)


@reports_bp.route("/dashboard/session/<int:session_id>/report")
@login_required
def session_report(session_id):
    report = _saved_report(session_id)
    return _page(
        report,
        url_for("reports.session_pdf", session_id=session_id),
        url_for("history.detail", session_id=session_id),
        "Back to session",
    )


@reports_bp.route("/dashboard/session/<int:session_id>/report.pdf")
@login_required
def session_pdf(session_id):
    return _pdf(_saved_report(session_id))
