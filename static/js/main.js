document.addEventListener("DOMContentLoaded", function () {
  // Add accessible show/hide controls to every password input.
  document.querySelectorAll('input[type="password"]').forEach(function (input) {
    const wrapper = document.createElement("div");
    wrapper.className = "password-control";
    input.parentNode.insertBefore(wrapper, input);
    wrapper.appendChild(input);

    const passwordToggle = document.createElement("button");
    passwordToggle.type = "button";
    passwordToggle.className = "password-toggle";
    passwordToggle.setAttribute("aria-label", "Show password");
    passwordToggle.setAttribute("aria-pressed", "false");
    const eye = '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M8 3c-3.2 0-5.8 2.2-7 5 1.2 2.8 3.8 5 7 5s5.8-2.2 7-5c-1.2-2.8-3.8-5-7-5zm0 8.5A3.5 3.5 0 1 1 8 4.5a3.5 3.5 0 0 1 0 7zm0-1.5A2 2 0 1 0 8 6a2 2 0 0 0 0 4z"/></svg>';
    const hiddenEye = '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="m1.2 1.9 13 13 .9-.9-2.2-2.2A8.2 8.2 0 0 0 15 8c-1.2-2.8-3.8-5-7-5-1.3 0-2.5.4-3.5 1L2.1 1zm3.1 2.3A6.7 6.7 0 0 1 8 4.2c2.4 0 4.4 1.5 5.5 3.8-.4.8-.9 1.5-1.6 2.1l-1.3-1.3a2.7 2.7 0 0 0-3.4-3.4zm2 5.1 2.4 2.4a3.5 3.5 0 0 1-4.6-4.6zM1 8c.5-1.2 1.2-2.2 2.1-2.9l1.1 1.1A2.7 2.7 0 0 0 7.8 9.8l1 1A6.5 6.5 0 0 1 8 11.8c-3.2 0-5.8-2.2-7-3.8z"/></svg>';
    passwordToggle.innerHTML = eye;
    passwordToggle.addEventListener("click", function () {
      const show = input.type === "password";
      input.type = show ? "text" : "password";
      passwordToggle.setAttribute("aria-pressed", String(show));
      passwordToggle.setAttribute("aria-label", show ? "Hide password" : "Show password");
      passwordToggle.innerHTML = show ? hiddenEye : eye;
      input.focus();
    });
    wrapper.appendChild(passwordToggle);
  });

  // Associate server-rendered field errors with their controls for assistive technology.
  document.querySelectorAll(".field").forEach(function (field) {
    const error = field.querySelector(".field-error");
    const control = field.querySelector("input, select, textarea");
    if (!error || !control) return;
    if (!error.id) error.id = (control.id || "field") + "-error";
    const describedBy = new Set((control.getAttribute("aria-describedby") || "").split(/\s+/).filter(Boolean));
    describedBy.add(error.id);
    control.setAttribute("aria-describedby", Array.from(describedBy).join(" "));
    control.setAttribute("aria-invalid", "true");
  });

  // Check password confirmation as the user types, and prevent mismatched submission.
  document.querySelectorAll('input[name="confirm"]').forEach(function (confirm) {
    const form = confirm.form;
    const password = form && form.querySelector('input[name="password"]');
    if (!password) return;
    const note = document.createElement("small");
    note.className = "password-match-note";
    note.setAttribute("aria-live", "polite");
    // Keep the live message outside the password-control wrapper so its height
    // does not move the vertically centered show/hide button.
    const confirmField = confirm.closest(".field") || confirm.parentNode;
    confirmField.appendChild(note);

    const checkMatch = function () {
      const mismatch = Boolean(confirm.value && password.value !== confirm.value);
      const matched = Boolean(confirm.value && password.value === confirm.value);
      confirm.setCustomValidity(mismatch ? "Passwords do not match." : "");
      confirm.setAttribute("aria-invalid", String(mismatch));
      note.textContent = mismatch ? "Passwords do not match." : (matched ? "Passwords match." : "");
      note.classList.toggle("is-error", mismatch);
      note.classList.toggle("is-ok", matched);
    };
    password.addEventListener("input", checkMatch);
    confirm.addEventListener("input", checkMatch);
    form.addEventListener("submit", function (event) {
      checkMatch();
      if (!confirm.checkValidity()) {
        event.preventDefault();
        confirm.reportValidity();
        confirm.focus();
      }
    });
  });

  // Compact navigation for phone and tablet widths.
  const toggle = document.querySelector(".menu-toggle");
  const nav = document.getElementById("site-nav");
  if (toggle && nav) {
    const closeMenu = function () {
      nav.classList.remove("is-open");
      document.body.classList.remove("menu-open");
      toggle.setAttribute("aria-expanded", "false");
      toggle.setAttribute("aria-label", toggle.dataset.openLabel || "Open menu");
    };

    toggle.addEventListener("click", function () {
      const open = nav.classList.toggle("is-open");
      document.body.classList.toggle("menu-open", open);
      toggle.setAttribute("aria-expanded", String(open));
      toggle.setAttribute("aria-label", open ? (toggle.dataset.closeLabel || "Close menu") : (toggle.dataset.openLabel || "Open menu"));
      if (open) {
        const firstLink = nav.querySelector("a[href], button:not([disabled])");
        if (firstLink) firstLink.focus();
      }
    });
    nav.querySelectorAll("a").forEach(function (link) { link.addEventListener("click", closeMenu); });
    document.addEventListener("keydown", function (event) {
      if (event.key === "Escape" && nav.classList.contains("is-open")) {
        closeMenu();
        toggle.focus();
      }
    });
    window.addEventListener("resize", function () {
      if (window.innerWidth > 1120) closeMenu();
    });
  }

  // ---- Home: tap a common problem to fill in the box ----
  const problem = document.getElementById("problem");
  const quick = document.querySelector(".quick");
  if (problem && quick) {
    const quickButtons = quick.querySelectorAll("button[data-text]");
    quickButtons.forEach(function (button) { button.setAttribute("aria-pressed", "false"); });

    quick.addEventListener("click", function (event) {
      const button = event.target.closest("button[data-text]");
      if (!button) return;
      problem.value = button.dataset.text;
      quickButtons.forEach(function (b) {
        const picked = b === button;
        b.classList.toggle("is-picked", picked);
        b.setAttribute("aria-pressed", String(picked));
      });
      problem.focus();
      problem.setSelectionRange(problem.value.length, problem.value.length);
    });

    // some problems only make sense for one kind of device (a desktop has no battery)
    const showFor = function (kind) {
      quick.querySelectorAll("[data-only]").forEach(function (button) {
        button.hidden = Boolean(kind) && button.dataset.only !== kind;
      });
    };
    document.querySelectorAll('input[name="device_kind"]').forEach(function (radio) {
      radio.addEventListener("change", function () { showFor(radio.value); });
    });
  }

  // ---- Home: optional voice dictation for the problem description ----
  const dictate = document.querySelector("[data-problem-dictate]");
  const problemMic = document.querySelector("[data-problem-mic]");
  const problemMicStatus = document.querySelector("[data-problem-mic-status]");
  if (problem && dictate && problemMic && problemMicStatus) {
    const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (typeof Recognition !== "function") {
      problemMicStatus.textContent = dictate.dataset.speechUnsupportedMessage;
    } else {
      problemMic.disabled = false;
      problemMic.addEventListener("click", function () {
        const recognition = new Recognition();
        recognition.lang = dictate.dataset.speechLanguage || "en-US";
        recognition.interimResults = false;
        recognition.maxAlternatives = 1;
        let receivedSpeech = false;
        let recognitionError = false;

        problemMic.disabled = true;
        problemMic.classList.add("is-listening");
        problemMicStatus.textContent = dictate.dataset.listeningMessage;

        recognition.onresult = function (event) {
          const transcript = event.results[0][0].transcript.trim();
          if (!transcript) return;
          problem.value = [problem.value.trim(), transcript].filter(Boolean).join(" ");
          problem.dispatchEvent(new Event("input", { bubbles: true }));
          problem.focus();
          problem.setSelectionRange(problem.value.length, problem.value.length);
          receivedSpeech = true;
          problemMicStatus.textContent = dictate.dataset.readyMessage;
        };
        recognition.onerror = function (event) {
          recognitionError = true;
          if (event.error === "not-allowed" || event.error === "service-not-allowed") {
            problemMicStatus.textContent = dictate.dataset.speechDeniedMessage;
          } else if (event.error === "no-speech") {
            problemMicStatus.textContent = dictate.dataset.speechNoResultMessage;
          } else {
            problemMicStatus.textContent = dictate.dataset.speechErrorMessage;
          }
        };
        recognition.onend = function () {
          problemMic.disabled = false;
          problemMic.classList.remove("is-listening");
          if (!receivedSpeech && !recognitionError) {
            problemMicStatus.textContent = dictate.dataset.speechNoResultMessage;
          }
        };
        try {
          recognition.start();
        } catch (error) {
          problemMic.disabled = false;
          problemMic.classList.remove("is-listening");
          problemMicStatus.textContent = dictate.dataset.speechErrorMessage;
        }
      });

      const homeForm = problem.closest("form");
      if (homeForm) {
        homeForm.addEventListener("submit", function () {
          problemMic.disabled = true;
        });
      }
      // A restored page from the browser back/forward cache must not leave the
      // microphone stuck in its submitting state.
      window.addEventListener("pageshow", function (event) {
        if (event.persisted) {
          problemMic.disabled = false;
          problemMic.classList.remove("is-listening");
        }
      });
    }
  }

  // ---- Home: a saved device fills the required brand and model selector ----
  const savedDevice = document.getElementById("device_id");
  const brandSelect = document.getElementById("device_brand");
  const modelInput = document.getElementById("device_model");
  if (savedDevice && brandSelect && modelInput) {
    const fillFromSavedDevice = function () {
      // Router sessions use their own fields and ignore saved laptops.
      if (savedDevice.hidden || brandSelect.disabled) return;
      const option = savedDevice.selectedOptions[0];
      if (!option || !option.dataset.brand) return;
      const wanted = option.dataset.brand;
      const match = Array.from(brandSelect.options).find(function (item) {
        return item.value.toLowerCase() === wanted.toLowerCase();
      });
      if (match) brandSelect.value = match.value;
      modelInput.value = option.dataset.model || "";
      // Keep the visual model picker in sync with a saved device.
      brandSelect.dispatchEvent(new Event("change", { bubbles: true }));
      modelInput.dispatchEvent(new Event("input", { bubbles: true }));
    };
    savedDevice.addEventListener("change", fillFromSavedDevice);
    fillFromSavedDevice();
  }

  // ---- Header gets a soft shadow once the page scrolls ----
  const header = document.querySelector(".site-header");
  if (header) {
    const onScroll = function () { header.classList.toggle("is-scrolled", window.scrollY > 4); };
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
  }

  // ---- Auto-scroll long chat-style conversations to the newest answer ----
  document.querySelectorAll('.conversation-card').forEach(function (card) {
    const scrollToBottom = function () {
      card.scrollTop = card.scrollHeight;
    };
    requestAnimationFrame(scrollToBottom);

    const observer = new MutationObserver(function () {
      requestAnimationFrame(scrollToBottom);
    });
    observer.observe(card, { childList: true, subtree: true });
  });

  // ---- Footer year ----
  document.querySelectorAll("[data-year]").forEach(function (el) { el.textContent = new Date().getFullYear(); });

  // ---- Chat page: the thread scrolls inside its own box and lands on the newest message ----
  const thread = document.getElementById("chat-thread");
  if (thread) {
    const showNewest = function () {
      const latest = document.getElementById("latest-msg");
      if (!latest) { thread.scrollTop = thread.scrollHeight; return; }
      // short message: sit at the bottom, next to the buttons. Long step: start reading from its top.
      thread.style.scrollBehavior = "auto";
      if (latest.offsetHeight < thread.clientHeight - 24) thread.scrollTop = thread.scrollHeight;
      else thread.scrollTop = latest.offsetTop - thread.offsetTop - 8;
      thread.style.scrollBehavior = "";
    };
    showNewest();
    window.addEventListener("resize", showNewest);
    window.addEventListener("pageshow", showNewest);
  }

});

// Confirm dialogs: any <form data-confirm="Question?"> asks first (SweetAlert2, or the browser's confirm()
// if the library could not load). Optional: data-confirm-title, data-confirm-button.
document.addEventListener("submit", function (event) {
  const form = event.target;
  if (!form.matches || !form.matches("form[data-confirm]") || form.dataset.confirmed === "1") return;
  event.preventDefault();
  const message = form.dataset.confirm;
  const submit = function () { form.dataset.confirmed = "1"; form.submit(); };
  if (typeof Swal === "undefined") {
    if (window.confirm(message)) submit();
    return;
  }
  const dark = document.body.classList.contains("page-dark");
  Swal.fire({
    title: form.dataset.confirmTitle || "Are you sure?",
    text: message,
    icon: "warning",
    showCancelButton: true,
    confirmButtonText: form.dataset.confirmButton || "Yes, delete",
    cancelButtonText: "Cancel",
    confirmButtonColor: "#b13a3a",
    focusCancel: true,
    reverseButtons: true,
    background: dark ? "#1b2433" : undefined,
    color: dark ? "#e8eef8" : undefined,
  }).then(function (result) { if (result.isConfirmed) submit(); });
});
