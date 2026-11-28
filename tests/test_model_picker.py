"""Visual popular-model picker: official photos, local copies, no invented sources."""
import json
from pathlib import Path

import pytest

from conftest import page
from services import brand_service, model_catalog_service as catalogs

STATIC = Path(__file__).resolve().parent.parent / "static"


def _home_html(client):
    with client.session_transaction() as browser_session:
        browser_session["experience_level"] = "beginner"
        browser_session["language"] = "en"
        browser_session["onboarding_complete"] = True
    return page(client, "/")


def _write_catalog(tmp_path, payload):
    path = tmp_path / "catalog.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    return path


def test_catalog_rejects_third_party_photos_and_sources(tmp_path):
    path = _write_catalog(tmp_path, {"models": {"lenovo": [{
        "id": "lenovo_bad", "label": "Bad", "image": "images/models/lenovo_bad.jpg",
        "source": "https://random-review-site.example/lenovo",
    }]}})
    with pytest.raises(catalogs.CatalogError, match="not an official brand host"):
        catalogs.load(path)


def test_catalog_rejects_remote_hotlinks_and_unsafe_names(tmp_path):
    for image in ("https://www.lenovo.com/photo.jpg", "images/models/../../secret.jpg"):
        path = _write_catalog(tmp_path, {"models": {"lenovo": [{
            "id": "lenovo_bad", "label": "Bad", "image": image,
            "source": "https://www.lenovo.com/lenovo",
        }]}})
        with pytest.raises(catalogs.CatalogError):
            catalogs.load(path)


def test_catalog_covers_every_brand_with_a_cached_photo():
    grouped = catalogs.load()
    expected = {key for key, _ in brand_service.choices()} - {brand_service.GENERAL}
    assert set(grouped) == expected
    assert all(len(models) >= 3 for models in grouped.values())
    for models in grouped.values():
        for model in models:
            assert model.get("family")
            assert (STATIC / model["image"]).is_file(), model["image"]
            assert model["source"].startswith("https://")
            assert brand_service.is_known(model["id"].split("_")[0])
    lenovo = {model["label"]: model for model in grouped["lenovo"]}
    assert "ThinkPad T14" in lenovo
    assert {lenovo[label]["family"] for label in ("ThinkPad T14", "ThinkPad X1 Carbon", "ThinkPad E14")} == {
        "T series", "X series", "E series",
    }


def test_home_shows_the_visual_picker_and_manual_fallback(client):
    html = _home_html(client)
    assert "data-model-picker" in html
    assert "Pick a popular model" in html
    assert 'data-model-pick' in html
    assert 'data-brand-label="Lenovo"' in html
    assert "/static/images/models/" in html
    assert 'rel="noopener noreferrer nofollow"' in html
    assert "data-model-controls" in html
    assert "data-model-select" in html
    assert "data-model-catalog" in html
    # Popular pictures are visible immediately, not hidden behind tabs.
    assert 'class="model-quickpick"' in html
    assert html.count("model-quick") >= 4
    assert "Tap a picture to fill the brand and model" in html
    assert 'class="model-more"' in html
    # Manual fields stay available for an exact model outside the short list.
    assert 'id="device_brand" name="device_brand"' in html
    assert 'id="device_model" name="device_model" type="text" maxlength="80"' in html


def test_screenshot_result_also_offers_the_picture_picker(client):
    html = client.post("/troubleshoot/screenshot", data={
        "error_text": "DNS_PROBE_FINISHED_NO_INTERNET",
    }).get_data(as_text=True)
    assert "Check the text, then start" in html
    assert "data-model-picker" in html
    assert "data-model-pick" in html
