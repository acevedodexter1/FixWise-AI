document.addEventListener("DOMContentLoaded", function () {
  // The device card decides which brand/model fields belong to the form.
  // Router fields have their own names, so a laptop brand can never be sent
  // with a router session. Without JavaScript both sets stay visible and the
  // server simply ignores the set that does not match the chosen card.
  const form = document.querySelector("form.ask");
  if (!form) return;

  const radios = Array.from(form.querySelectorAll('input[name="device_kind"]'));
  const sections = Array.from(form.querySelectorAll("[data-device-fields]"));
  const savedDevice = document.getElementById("saved-device-field");
  if (!radios.length || !sections.length) return;

  function clearFields(section) {
    section.querySelectorAll("input, select, textarea").forEach(function (field) {
      if (field.type === "radio" || field.type === "checkbox") return;
      field.required = false;
      field.disabled = true;
      if (!field.value) return;
      field.value = "";
      const event = field.tagName === "SELECT" ? "change" : "input";
      field.dispatchEvent(new Event(event, { bubbles: true }));
    });
  }

  function apply() {
    const checked = form.querySelector('input[name="device_kind"]:checked');
    const wanted = checked && checked.value === "router" ? "router" : "computer";

    sections.forEach(function (section) {
      const active = section.dataset.deviceFields === wanted;
      if (!active) clearFields(section);
      section.hidden = !active;
      section.querySelectorAll("input, select, textarea").forEach(function (field) {
        field.disabled = !active;
        // Validation is handled by the server with an in-page message, so the
        // active fields are marked for assistive tech without native popups.
        field.required = false;
        if (active) field.setAttribute("aria-required", "true");
        else field.removeAttribute("aria-required");
      });
    });

    // Saved laptops do not apply to a router, so hide that control instead of
    // silently discarding the user's choice.
    if (savedDevice) savedDevice.hidden = wanted === "router";
  }

  radios.forEach(function (radio) { radio.addEventListener("change", apply); });
  apply();
});
