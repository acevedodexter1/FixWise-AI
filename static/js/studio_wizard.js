/* Phone-only step-by-step flow for the start form.
   Progressive enhancement: without JS (or on wider screens) the whole form
   stays visible and works exactly as before. */
(function () {
  "use strict";

  const form = document.querySelector("form.ask.studio-deck");
  if (!form) return;

  const progress = form.querySelector("[data-wizard-progress]");
  const current = form.querySelector("[data-wizard-current]");
  const dots = Array.from(form.querySelectorAll(".wizard-dots span"));
  const nav = form.querySelector("[data-wizard-nav]");
  const prevBtn = form.querySelector("[data-wizard-prev]");
  const nextBtn = form.querySelector("[data-wizard-next]");
  const error = form.querySelector("[data-wizard-error]");
  const privacy = form.querySelector("[data-wizard-privacy]");
  const privacyInput = privacy ? privacy.querySelector('input[type="checkbox"]') : null;
  const submit = form.querySelector(".ask-submit");

  const setup = form.querySelector(".studio-col-setup");
  const problem = form.querySelector(".studio-problem-block");
  const brand = form.querySelector(".studio-brand-block");
  const savedDevice = form.querySelector("#saved-device-field");
  const deviceRadios = Array.from(form.querySelectorAll('input[name="device_kind"]'));

  if (!progress || !nav || !prevBtn || !nextBtn || !submit || !setup || !problem) return;

  // Group the existing blocks into three steps without moving any markup.
  const steps = new Map();
  const deviceBlock = setup.querySelector("fieldset.ask-block");
  if (deviceBlock) steps.set(deviceBlock, 1);
  if (brand) steps.set(brand, 2);
  if (savedDevice) steps.set(savedDevice, 2);
  steps.set(problem, 3);
  steps.forEach(function (step, el) { el.dataset.wizardStep = String(step); });

  const TOTAL = 3;
  const mq = window.matchMedia("(max-width: 560px)");
  let step = 1;
  let tried = false;

  function deviceChosen() {
    return deviceRadios.some(function (radio) { return radio.checked; });
  }

  function isWizard() {
    return mq.matches;
  }

  function showPrivacy(visible) {
    if (!privacy) return;
    privacy.hidden = !visible;
    // A hidden required checkbox would block submission with no visible message.
    if (privacyInput) privacyInput.required = visible;
  }

  function render() {
    const on = isWizard();
    form.classList.toggle("wizard-on", on);
    progress.hidden = !on;
    nav.hidden = !on;

    steps.forEach(function (value, el) {
      el.classList.toggle("is-current", on && value === step);
    });

    if (!on) {
      error.hidden = true;
      submit.hidden = false;
      showPrivacy(true);
      return;
    }

    if (current) current.textContent = String(step);
    dots.forEach(function (dot, index) {
      dot.classList.toggle("is-on", index < step);
    });
    prevBtn.hidden = step === 1;
    nextBtn.hidden = step === TOTAL;
    submit.hidden = step !== TOTAL;
    showPrivacy(step === TOTAL);
    // Only warn after the reader has tried to move on, never on first paint.
    error.hidden = !(tried && step === 1 && !deviceChosen());
  }

  function go(next) {
    step = Math.max(1, Math.min(TOTAL, next));
    render();
    form.scrollIntoView({ behavior: "smooth", block: "start" });
  }

  nextBtn.addEventListener("click", function () {
    if (step === 1 && !deviceChosen()) {
      tried = true;
      error.hidden = false;
      const first = deviceRadios[0];
      if (first) first.focus();
      return;
    }
    tried = false;
    error.hidden = true;
    go(step + 1);
  });

  prevBtn.addEventListener("click", function () {
    tried = false;
    error.hidden = true;
    go(step - 1);
  });

  // Keep Enter inside the form from submitting a step that is still hidden.
  form.addEventListener("submit", function (event) {
    if (isWizard() && step < TOTAL) {
      event.preventDefault();
      nextBtn.click();
    }
  });

  deviceRadios.forEach(function (radio) {
    radio.addEventListener("change", function () {
      if (step === 1) error.hidden = true;
    });
  });

  if (mq.addEventListener) mq.addEventListener("change", function () { step = 1; render(); });
  else if (mq.addListener) mq.addListener(function () { step = 1; render(); });

  render();
})();
