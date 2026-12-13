document.addEventListener("DOMContentLoaded", function () {
  // Brand tab -> family-grouped model dropdown -> official photo preview.
  // All three controls fill the same required brand/model fields used by the form.
  document.querySelectorAll("[data-model-picker]").forEach(function (picker) {
    const form = picker.closest("form");
    const scope = picker.closest("[data-device-fields]") || form;
    const brandSelect = scope && scope.querySelector('[name="device_brand"]');
    const modelInput = scope && scope.querySelector('[name="device_model"]');
    const manualModelField = modelInput && modelInput.closest('.model-manual-field');
    const tabs = Array.from(picker.querySelectorAll("[data-model-tab]"));
    const panels = Array.from(picker.querySelectorAll("[data-model-panel]"));
    const options = Array.from(picker.querySelectorAll("[data-model-pick]"));
    const controls = picker.querySelector("[data-model-controls]");
    const modelSelect = picker.querySelector("[data-model-select]");
    const preview = picker.querySelector("[data-model-preview]");
    const previewImage = picker.querySelector("[data-preview-image]");
    const previewLabel = picker.querySelector("[data-preview-label]");
    const previewFamily = picker.querySelector("[data-preview-family]");
    const staticBase = controls && controls.dataset.staticBase || "/static/";
    const altPrefix = controls && controls.dataset.previewAlt || "Official product photo of";

    const catalog = {};
    const labels = {};
    try {
      JSON.parse(picker.querySelector("[data-model-catalog]").textContent || "[]").forEach(function (entry) {
        catalog[entry[0]] = entry[1] || [];
      });
      Object.assign(labels, JSON.parse(picker.querySelector("[data-model-labels]").textContent || "{}"));
    } catch (error) {
      console.warn("Model catalog could not be read", error);
    }

    let currentBrand = "";
    picker.classList.add("is-ready");

    const clearPreview = function () {
      if (preview) preview.hidden = true;
    };

    const showPreview = function (model) {
      if (!preview || !model) { clearPreview(); return; }
      preview.hidden = false;
      previewLabel.textContent = model.label;
      previewFamily.textContent = model.family || "";
      previewImage.src = staticBase + model.image;
      previewImage.alt = altPrefix + " " + model.label;
      previewImage.hidden = false;
    };

    const modelByLabel = function (label, brandKey) {
      const key = brandKey || currentBrand;
      return (catalog[key] || []).find(function (model) { return model.label === label; }) || null;
    };

    const fillModelSelect = function (brandKey) {
      if (!modelSelect || !controls) return;
      const models = catalog[brandKey] || [];
      if (!models.length) {
        controls.hidden = true;
        modelSelect.disabled = true;
        modelSelect.innerHTML = '<option value=""></option>';
        clearPreview();
        return;
      }
      controls.hidden = false;
      modelSelect.disabled = false;
      modelSelect.innerHTML = "";
      const placeholder = new Option(modelSelect.dataset.placeholder || "Choose a model", "");
      modelSelect.appendChild(placeholder);

      const families = [];
      models.forEach(function (model) {
        const family = model.family || "Popular models";
        let group = families.find(function (item) { return item.label === family; });
        if (!group) {
          group = { label: family, models: [] };
          families.push(group);
        }
        group.models.push(model);
      });
      families.forEach(function (group) {
        const optgroup = document.createElement("optgroup");
        optgroup.label = group.label;
        group.models.forEach(function (model) {
          const option = new Option(model.label, model.label);
          option.dataset.modelId = model.id;
          option.dataset.brandLabel = labels[brandKey] || brandKey;
          optgroup.appendChild(option);
        });
        modelSelect.appendChild(optgroup);
      });

      const typed = (modelInput && modelInput.value || "").trim();
      const restore = typed && modelByLabel(typed);
      if (restore) {
        modelSelect.value = restore.label;
        showPreview(restore);
      } else {
        modelSelect.value = "";
        clearPreview();
      }
    };

    const markPicked = function (chosen) {
      const brand = (brandSelect && brandSelect.value || "").trim().toLowerCase();
      const model = (modelInput && modelInput.value || "").trim().toLowerCase();
      options.forEach(function (option) {
        const picked = Boolean(chosen)
          ? option === chosen
          : Boolean(brand && model) &&
            option.dataset.brandLabel.toLowerCase() === brand &&
            option.dataset.modelLabel.toLowerCase() === model;
        option.classList.toggle("is-picked", picked);
        option.setAttribute("aria-pressed", String(picked));
        const card = option.closest(".model-card");
        if (card) card.classList.toggle("is-picked", picked);
      });
    };

    const activate = function (key, focusTab) {
      currentBrand = key;
      tabs.forEach(function (tab) {
        const active = tab.dataset.modelTab === key;
        tab.classList.toggle("is-active", active);
        tab.setAttribute("aria-selected", String(active));
        if (active && focusTab) tab.focus();
      });
      panels.forEach(function (panel) { panel.hidden = panel.dataset.modelPanel !== key; });
      fillModelSelect(key);
      markPicked(null);
    };

    const syncTabFromBrand = function () {
      const wanted = (brandSelect && brandSelect.value || "").trim().toLowerCase();
      const match = wanted ? tabs.find(function (tab) {
        return (tab.dataset.brandLabel || "").toLowerCase() === wanted ||
               (tab.dataset.modelTab || "").toLowerCase() === wanted;
      }) : null;
      const nextKey = match ? match.dataset.modelTab : "";

      // A model picked under one brand must not be carried into a different brand.
      if (currentBrand && currentBrand !== nextKey && modelInput && modelInput.value.trim()) {
        const typed = modelInput.value.trim();
        const stillValid = (catalog[nextKey] || []).some(function (model) { return model.label === typed; });
        if (!stillValid) {
          modelInput.value = "";
          modelInput.dispatchEvent(new Event("input", { bubbles: true }));
        }
      }

      if (manualModelField) manualModelField.hidden = !wanted;
      if (match) activate(match.dataset.modelTab);
      else {
        currentBrand = "";
        if (controls) controls.hidden = true;
        panels.forEach(function (panel) { panel.hidden = true; });
        clearPreview();
      }
      markPicked(null);
    };

    // Selecting a brand tab fills the required brand field, so the family-grouped
    // dropdown alone is enough to complete the intake form.
    const chooseTab = function (tab, focusTab) {
      if (!tab) return;
      if (brandSelect && tab.dataset.brandLabel && brandSelect.value !== tab.dataset.brandLabel) {
        brandSelect.value = tab.dataset.brandLabel;
        brandSelect.dispatchEvent(new Event("change", { bubbles: true }));
      } else {
        activate(tab.dataset.modelTab, focusTab);
      }
      if (focusTab) tab.focus();
    };

    tabs.forEach(function (tab) {
      tab.addEventListener("click", function () { chooseTab(tab); });
      tab.addEventListener("keydown", function (event) {
        if (event.key !== "ArrowRight" && event.key !== "ArrowLeft") return;
        event.preventDefault();
        const step = event.key === "ArrowRight" ? 1 : -1;
        const next = tabs[(tabs.indexOf(tab) + step + tabs.length) % tabs.length];
        chooseTab(next, true);
      });
    });

    options.forEach(function (option) {
      option.addEventListener("click", function () {
        if (brandSelect) {
          brandSelect.value = option.dataset.brandLabel;
          brandSelect.dispatchEvent(new Event("change", { bubbles: true }));
        }
        if (modelInput) {
          modelInput.value = option.dataset.modelLabel;
          modelInput.dispatchEvent(new Event("input", { bubbles: true }));
        }
        if (modelSelect && !modelSelect.disabled) modelSelect.value = option.dataset.modelLabel;
        showPreview(modelByLabel(option.dataset.modelLabel, option.dataset.brandKey));
        markPicked(option);
        // One tap should move the user on to the problem, not into a hidden field.
        const next = form && form.querySelector('textarea[name="problem"], textarea[name="error_text"]');
        if (next) next.focus();
      });
    });

    if (modelSelect) {
      modelSelect.addEventListener("change", function () {
        const model = modelByLabel(modelSelect.value);
        if (modelInput) {
          modelInput.value = modelSelect.value;
          modelInput.dispatchEvent(new Event("input", { bubbles: true }));
        }
        showPreview(model);
      });
    }

    if (modelInput) {
      modelInput.addEventListener("input", function () {
        const typed = modelInput.value.trim();
        const model = modelByLabel(typed);
        if (modelSelect && !modelSelect.disabled) {
          modelSelect.value = model ? model.label : "";
          showPreview(model);
        } else clearPreview();
        markPicked(null);
      });
    }

    picker.querySelectorAll(".model-photo img").forEach(function (img) {
      const hide = function () { img.hidden = true; };
      img.addEventListener("error", hide);
      if (img.complete && img.naturalWidth === 0) hide();
    });
    if (previewImage) {
      previewImage.addEventListener("error", function () { previewImage.hidden = true; });
    }

    if (brandSelect) brandSelect.addEventListener("change", syncTabFromBrand);
    syncTabFromBrand();
  });
});
