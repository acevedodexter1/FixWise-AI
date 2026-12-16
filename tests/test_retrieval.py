import json

import pytest

from services import ai_service, learning_service, retrieval_service


@pytest.fixture
def app():
    from app import app as flask_app
    return flask_app


def test_retrieval_returns_only_curated_trusted_sources():
    results = retrieval_service.retrieve("wifi internet cannot connect", "network")
    assert results
    assert all(item["url"].startswith("https://") for item in results)
    assert all(item["publisher"] in {"Microsoft Support", "Microsoft Learn", "HP Support", "Dell Support"}
               for item in results)
    assert all(len(item["content"]) <= retrieval_service.MAX_CONTEXT_CHARS for item in results)


def test_new_categories_have_curated_retrieval_documents():
    for category, expected_minimum in (("overheating", 2), ("malware_popups", 2)):
        matches = [doc for doc in retrieval_service.DOCUMENTS if category in doc["categories"]]
        assert len(matches) >= expected_minimum


def test_citation_resolver_discards_unknown_ids():
    source = retrieval_service.sources_for_ids(["ms_wifi_diagnosis", "made_up_source"])
    assert [item["id"] for item in source] == ["ms_wifi_diagnosis"]


def test_analysis_receives_retrieved_context_and_only_cites_retrieved_ids(monkeypatch, app):
    evidence = [{
        "id": "ms_wifi_diagnosis", "title": "Wi-Fi help", "publisher": "Microsoft Support",
        "url": "https://support.microsoft.com/en-us/windows/experience/connectivity-networking/fix-wi-fi-connection-issues-in-windows",
        "applies_to": "Windows 10, Windows 11", "content": "Checks the path between PC and router.",
    }]
    monkeypatch.setitem(app.config, "AI_API_KEY", "test-key")
    retrieval_calls = []

    def retrieve(*args, **kwargs):
        retrieval_calls.append(kwargs)
        return evidence

    monkeypatch.setattr(retrieval_service, "retrieve", retrieve)
    seen = []

    def fake_model(prompt, user_text, **kwargs):
        seen.append(prompt)
        return json.dumps({
            "category": "network", "category_confidence": 0.9,
            "problem_summary": "The PC may not be reaching the router.",
            "possible_causes": ["A Wi-Fi connection problem"],
            "evidence_ids": ["ms_wifi_diagnosis", "not_retrieved"],
        })

    monkeypatch.setattr(ai_service, "_call_model", fake_model)
    with app.app_context():
        result = ai_service.analyze_problem(
            "wifi does not connect", {"network": "Network"}, fallback=lambda _: "network",
        )

    assert "Checks the path between PC and router." in seen[0]
    assert [source["id"] for source in result["evidence_sources"]] == ["ms_wifi_diagnosis"]
    assert retrieval_calls[0]["category_filter"] == "network"


def test_retrieval_failure_does_not_disable_existing_ai(monkeypatch, app):
    monkeypatch.setitem(app.config, "AI_API_KEY", "test-key")
    monkeypatch.setattr(retrieval_service, "retrieve", lambda *args, **kwargs: (_ for _ in ()).throw(RuntimeError()))
    monkeypatch.setattr(ai_service, "_call_model", lambda *args, **kwargs: json.dumps({
        "category": "network", "category_confidence": 0.9, "problem_summary": "Network issue",
    }))
    with app.app_context():
        result = ai_service.analyze_problem(
            "wifi issue", {"network": "Network"}, fallback=lambda _: "unknown",
        )
    assert result["source"] == "ai"
    assert result["evidence_sources"] == []


def test_ai_lesson_uses_retrieval_and_filters_citations(monkeypatch, app):
    evidence = [{
        "id": "ms_wifi_diagnosis", "title": "Wi-Fi help", "publisher": "Microsoft Support",
        "url": "https://support.microsoft.com/en-us/windows/experience/connectivity-networking/fix-wi-fi-connection-issues-in-windows",
        "applies_to": "Windows 10, Windows 11", "content": "A router check helps locate the network issue.",
    }]
    monkeypatch.setitem(app.config, "AI_API_KEY", "test-key")
    monkeypatch.setattr(retrieval_service, "retrieve", lambda *args, **kwargs: evidence)
    seen = []

    def fake_model(prompt, user_text, **kwargs):
        seen.append(prompt)
        return json.dumps({
            "what_happened": "The PC may not be reaching the router.",
            "component": "Wi-Fi connection", "about_the_steps": "The checks isolate the connection.",
            "prevention": [], "related_concepts": [],
            "evidence_ids": ["ms_wifi_diagnosis", "not_retrieved"],
        })

    monkeypatch.setattr(ai_service, "_call_model", fake_model)
    node = {"type": "resolved", "cause": "A temporary connection issue", "learn": "Wi-Fi connects the PC to the router."}
    with app.app_context():
        lesson, source = learning_service.get_lesson(
            None, "beginner", "wifi is disconnected", [], node, category="network",
        )
    assert source == "ai"
    assert "A router check helps locate the network issue." in seen[0]
    assert [item["id"] for item in lesson["evidence_sources"]] == ["ms_wifi_diagnosis"]
