"""Brand-scoped evidence, citations and required device selection."""
import pytest

from conftest import page, start
from services import brand_service, decision_tree_service as tree
from services import reference_service, retrieval_service, source_service

BRANDS = (
    "lenovo", "dell", "hp", "asus", "acer", "apple", "msi",
    "samsung", "huawei", "microsoft", "dynabook", "xiaomi",
)


def test_registry_covers_twelve_popular_brands():
    keys = [key for key, _ in brand_service.choices()]
    assert keys[0] == "general"
    assert set(BRANDS).issubset(keys)
    assert len(keys) == len(BRANDS) + 1
    assert len(retrieval_service.BRAND_DOCUMENTS) >= len(BRANDS) * 3
    assert all(
        set(doc["brands"]) == {brand}
        for brand in BRANDS
        for doc in retrieval_service.BRAND_DOCUMENTS
        if doc["brands"] == [brand]
    )


def test_router_brands_are_separate_from_computer_brands():
    router_keys = [key for key, _ in brand_service.choices("networking")]
    computer_keys = [key for key, _ in brand_service.choices()]
    assert router_keys[0] == brand_service.GENERAL
    assert {"tplink", "netgear", "linksys", "dlink", "tenda"}.issubset(router_keys)
    assert not {"hp", "dell", "lenovo", "acer"}.intersection(router_keys)
    assert {"hp", "dell", "lenovo", "acer"}.issubset(computer_keys)
    assert "tplink" not in computer_keys


def test_router_brand_words_cannot_be_normalised_to_a_laptop_brand():
    assert brand_service.normalize("TP-Link Archer AX1800", "networking") == "tplink"
    assert brand_service.normalize("NETGEAR Orbi RBK20", "networking") == "netgear"
    assert brand_service.normalize("HP Spectre x360 16", "networking") is None
    assert brand_service.normalize("ThinkPad E14") == "lenovo"
    assert brand_service.models_for("networking")["tplink"][0] == "Archer AX1800"
    assert "tplink" not in brand_service.models_for()


def test_brand_labels_and_aliases_normalise_to_registry_keys():
    assert brand_service.normalize("Dell") == "dell"
    assert brand_service.normalize("ThinkPad E14") == "lenovo"
    assert brand_service.normalize("Other / not sure") == brand_service.GENERAL
    assert brand_service.normalize("made-up brand") is None
    assert brand_service.allowed("Lenovo") == {brand_service.GENERAL, "lenovo"}
    assert brand_service.allowed("Other / not sure") == {brand_service.GENERAL}


def test_retrieval_uses_general_plus_selected_brand_only():
    found = retrieval_service.retrieve("wifi drops", brand="lenovo")
    assert found
    assert any(item["id"] == "lenovo_wifi_drops" for item in found)
    assert all(set(item["brands"]) <= {"general", "lenovo"} for item in found)

    general_only = retrieval_service.retrieve("wifi drops")
    assert general_only
    assert all(item["brands"] == ["general"] for item in general_only)


def test_citation_resolution_never_returns_another_brand():
    assert retrieval_service.sources_for_ids(["dell_overheating"], brand="dell")
    assert retrieval_service.sources_for_ids(["dell_overheating"], brand="lenovo") == []
    assert retrieval_service.sources_for_ids(["dell_overheating"], brand=None) == []


def test_step_citations_are_brand_scoped():
    node = tree.get_node("h_update_diag")
    assert [item["id"] for item in source_service.for_node(node, brand="dell")] == [
        "dell_thermal_identification", "dell_overheating", "dell_fan_issues",
    ]
    assert source_service.for_node(node, brand="acer") == []
    assert source_service.for_node(node) == []


def test_uncited_step_never_invents_a_reference(monkeypatch):
    monkeypatch.setattr(retrieval_service, "retrieve", lambda *args, **kwargs: [])
    assert reference_service.for_node(tree.get_node("n_adapter"), brand="general") == []


def test_session_references_follow_the_steps_taken():
    history = [
        {"node_id": "n_start", "text": tree.get_node("n_start")["text"], "answer": "No, it is not connected"},
        {"node_id": "n_toggle", "text": tree.get_node("n_toggle")["title"], "answer": "Still not working"},
        {"node_id": "n_dns", "text": tree.get_node("n_dns")["title"], "answer": "It worked"},
    ]
    refs = reference_service.for_session(
        {"analysis": {}, "history": history}, brand="general", category="network",
    )
    assert [item["id"] for item in refs] == ["ms_wifi_issues", "ms_ipconfig"]
    assert all(item["kind"] == "step" for item in refs)


def test_old_history_without_node_ids_still_finds_step_sources():
    history = [{"text": tree.get_node("n_toggle")["title"], "answer": "Still not working"}]
    refs = reference_service.for_session(
        {"analysis": {}, "history": history}, brand="general", category="network",
    )
    assert [item["id"] for item in refs] == ["ms_wifi_issues"]


def test_session_references_drop_other_brand_evidence():
    ts = {"analysis": {"evidence_sources": [{
        "id": "dell_overheating", "title": "Dell heat help", "publisher": "Dell Support",
        "url": "https://www.dell.com/support/article/dell-heat", "applies_to": "Dell",
        "checked_on": "2026-10-28", "brands": ["dell"],
    }]}, "history": []}
    assert reference_service.for_session(ts, brand="lenovo") == []


# ---------- the interview ----------

def test_brand_and_model_are_required_before_troubleshooting(client):
    missing_brand = client.post("/troubleshoot", data={
        "problem": "my wifi has no internet", "device_model": "ThinkPad E14",
    }, follow_redirects=True).get_data(as_text=True)
    assert "Choose a device brand" in missing_brand

    missing_model = client.post("/troubleshoot", data={
        "problem": "my wifi has no internet", "device_brand": "Lenovo",
    }, follow_redirects=True).get_data(as_text=True)
    assert "Enter the device model" in missing_model

    with client.session_transaction() as browser_session:
        assert "ts" not in browser_session


def test_interview_shows_brand_scope_and_in_scope_references(client):
    html = start(client, "my wifi has no internet", device_brand="Lenovo", device_model="ThinkPad E14")
    assert "Evidence scope:" in html
    assert "General + Lenovo" in html

    client.post("/troubleshoot/answer", data={"choice": "1"})  # not connected -> a step
    html = page(client)
    assert "Check Wi-Fi and Airplane mode" in html
    assert "References for this troubleshooting" in html
    assert "support.microsoft.com" in html
    assert "support.dell.com" not in html
    assert "community.acer.com" not in html


def test_uncited_step_says_there_is_no_verified_source(client, monkeypatch):
    monkeypatch.setattr(reference_service, "for_node", lambda *args, **kwargs: [])
    start(client, "my wifi has no internet")
    client.post("/troubleshoot/answer", data={"choice": "1"})       # n_toggle
    client.post("/troubleshoot/answer", data={"choice": "not_fixed"})  # n_adapter
    assert "No verified official reference is attached to this step yet" in page(client)


@pytest.mark.parametrize("brand, expected", [
    ("Dell", "h_update_diag"),
    ("Lenovo", "h_other_brand_pending"),
])
def test_selected_brand_answers_the_manufacturer_gate(client, brand, expected):
    start(
        client, "my laptop fan is loud and shuts down from heat",
        device_brand=brand, device_model="Test laptop",
    )
    for choice in ("0", "not_fixed", "1", "1", "0"):
        client.post("/troubleshoot/answer", data={"choice": choice})
    with client.session_transaction() as browser_session:
        assert browser_session["ts"]["node"] == expected
