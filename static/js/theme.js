(function () {
  "use strict";

  var STORAGE_KEY = "alalai-theme";
  var COOKIE_NAME = "alalai_theme";
  var root = document.documentElement;

  function normalize(theme) {
    return theme === "dark" ? "dark" : "light";
  }

  function readStored() {
    try {
      var stored = window.localStorage.getItem(STORAGE_KEY);
      if (stored === "dark" || stored === "light") return stored;
    } catch (error) {
      // Storage may be unavailable in privacy mode; fall back to the cookie.
    }
    var match = document.cookie.match(/(?:^|;\s*)alalai_theme=(dark|light)(?:;|$)/);
    return match ? match[1] : null;
  }

  function currentTheme() {
    return normalize(root.getAttribute("data-theme"));
  }

  function updateMeta(theme) {
    var meta = document.getElementById("theme-color-meta");
    if (!meta) return;
    if (!meta.dataset.lightContent) meta.dataset.lightContent = meta.getAttribute("content") || "#f7f9fc";
    meta.setAttribute("content", theme === "dark" ? "#0f141b" : meta.dataset.lightContent);
  }

  function syncControls(theme) {
    var dark = theme === "dark";
    var label = dark ? "Light mode" : "Dark mode";
    var shortLabel = dark ? "Light" : "Dark";
    document.querySelectorAll("[data-theme-toggle]").forEach(function (button) {
      button.setAttribute("aria-pressed", String(dark));
      button.classList.toggle("is-dark", dark);
      button.setAttribute("title", dark ? "Switch to light mode" : "Switch to dark mode");
      button.setAttribute("aria-label", label);
      var fullLabel = button.querySelector(".theme-toggle-label-full");
      var shortLabelNode = button.querySelector(".theme-toggle-label-short");
      if (fullLabel) {
        fullLabel.textContent = label;
        if (shortLabelNode) shortLabelNode.textContent = shortLabel;
      } else {
        var fallbackLabel = button.querySelector(".theme-toggle-label");
        if (fallbackLabel) fallbackLabel.textContent = label;
      }
    });
  }

  function apply(theme, persist) {
    theme = normalize(theme);
    root.setAttribute("data-theme", theme);
    root.classList.toggle("theme-dark", theme === "dark");
    root.classList.toggle("dark-mode", theme === "dark");
    if (document.body) document.body.classList.toggle("dark-mode", theme === "dark");
    root.style.colorScheme = theme;
    if (persist !== false) {
      try {
        window.localStorage.setItem(STORAGE_KEY, theme);
      } catch (error) {
        // Persistence still works through the cookie when storage is blocked.
      }
      document.cookie = COOKIE_NAME + "=" + theme + "; path=/; max-age=31536000; SameSite=Lax";
    }
    syncControls(theme);
    updateMeta(theme);
    try {
      window.dispatchEvent(new CustomEvent("alalai-theme-change", { detail: { theme: theme } }));
    } catch (error) {
      // CustomEvent is supported in all modern browsers; ignore older environments.
    }
  }

  function toggle() {
    var next = currentTheme() === "dark" ? "light" : "dark";
    apply(next, true);
    return next;
  }

  window.alalAITheme = {
    get: currentTheme,
    set: function (theme) { apply(theme, true); },
    toggle: toggle,
    sync: function () { syncControls(currentTheme()); },
  };

  // Delegated clicks keep dynamically rendered React controls in sync too.
  document.addEventListener("click", function (event) {
    if (event.defaultPrevented) return;
    var target = event.target instanceof Element ? event.target.closest("[data-theme-toggle]") : null;
    if (!target) return;
    event.preventDefault();
    toggle();
  });

  window.addEventListener("storage", function (event) {
    if (event.key !== STORAGE_KEY) return;
    if (event.newValue === "dark" || event.newValue === "light") apply(event.newValue, false);
  });

  var stored = readStored();
  var initial = stored || normalize(root.getAttribute("data-theme"));
  // Server-rendered data-theme already prevents a flash; the local preference wins if it differs.
  if (initial !== currentTheme() || root.classList.contains("theme-dark") !== (initial === "dark")) {
    apply(initial, false);
  } else {
    syncControls(initial);
    updateMeta(initial);
  }

  document.addEventListener("DOMContentLoaded", function () {
    syncControls(currentTheme());
  });
})();
