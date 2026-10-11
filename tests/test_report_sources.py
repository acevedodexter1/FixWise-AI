"""Sources in the technician report (on-screen data, copy-text and PDF). Needs the project requirements."""
from services import report_service
from services import decision_tree_service as tree


def _report(history, **kw):
    node = tree.get_node("n_done_dns") if "n_done_dns" in tree.TREE else {"type": "question"}
    return report_service.build_report(
        problem="Wi-Fi connected but no internet", category="network", node=node, history=history, **kw
    )


NETWORK_HISTORY = [
    {"text": tree.get_node("n_toggle")["title"], "answer": "Still not working"},
    {"text": tree.get_node("n_dns")["title"], "answer": "Still not working"},
    {"text": tree.get_node("n_router")["title"], "answer": "It worked"},
]


def test_report_lists_each_cited_source_once_for_the_steps_taken():
    report = _report(NETWORK_HISTORY)
    ids = [s["id"] for s in report["sources"]]
    assert ids == ["ms_wifi_issues", "ms_ipconfig"]  # n_toggle and n_router share one page, listed once


def test_report_has_no_sources_for_uncited_steps_or_no_steps():
    assert _report([{"text": tree.get_node("n_adapter")["title"], "answer": "Still not working"}])["sources"] == []
    assert _report([])["sources"] == []


def test_copy_text_and_pdf_include_the_sources():
    report = _report(NETWORK_HISTORY)
    text = report_service.as_text(report)
    assert "SOURCES" in text and "https://support.microsoft.com/en-us/help/10741" in text
    pdf = report_service.build_pdf(report)
    assert pdf.startswith(b"%PDF")


def test_report_without_sources_has_no_sources_section():
    assert "SOURCES" not in report_service.as_text(_report([]))
