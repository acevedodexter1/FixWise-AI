document.addEventListener("DOMContentLoaded", function () {
  const thread = document.querySelector("#chat-thread");
  const latest = document.getElementById("latest-msg");
  if (thread) {
    if (latest && typeof latest.scrollIntoView === "function") {
      latest.scrollIntoView({ block: "nearest" });
    } else {
      thread.scrollTop = thread.scrollHeight;
    }
  }

  // Choice and step buttons submit normal HTML forms. Guard them against rapid
  // double clicks and Enter-key repeats so one step cannot be persisted twice.
  document.querySelectorAll(".choices, .dock-actions").forEach(function (form) {
    let submitted = false;
    form.addEventListener("submit", function (event) {
      if (submitted) {
        event.preventDefault();
        return;
      }
      submitted = true;
      const submitter = event.submitter || document.activeElement;
      form.querySelectorAll("button").forEach(function (button) {
        if (button === submitter) return;
        button.disabled = true;
        button.setAttribute("aria-busy", "true");
      });
    });
  });

  // After each answer the page reloads. Move focus to the new prompt so keyboard
  // and screen-reader users land on the thing they need to respond to.
  if (latest) {
    latest.setAttribute("tabindex", "-1");
    latest.focus({ preventScroll: true });
  }

  const form = document.querySelector("[data-chat-reply]");
  if (!form) return;

  const message = form.querySelector("#chat-reply-message");
  const micButton = form.querySelector("[data-chat-mic]");
  const sendButton = form.querySelector(".chat-send-button");
  const status = form.querySelector("[data-chat-status]");
  if (!message) return;

  const idleMicLabel = micButton?.getAttribute("aria-label") || "";
  const setMicListening = function (isListening) {
    if (!micButton) return;
    micButton.classList.toggle("is-listening", isListening);
    micButton.setAttribute("aria-pressed", String(isListening));
    const label = isListening ? form.dataset.stopRecordingLabel : idleMicLabel;
    micButton.setAttribute("aria-label", label);
    micButton.setAttribute("title", label);
  };

  const resizeMessage = function () {
    const maxHeight = window.matchMedia("(max-width: 760px)").matches ? 120 : 160;
    message.style.height = "auto";
    message.style.height = Math.min(message.scrollHeight, maxHeight) + "px";
    message.style.overflowY = message.scrollHeight > maxHeight ? "auto" : "hidden";
  };
  message.addEventListener("input", resizeMessage);
  window.addEventListener("resize", resizeMessage);
  resizeMessage();

  // Typing must work even when the browser has no speech recognition and even
  // if the mic elements are missing. Never disable the submit button here:
  // some browsers drop the submission when the button is disabled mid-submit.
  let sending = false;
  let activeRecognition = null;
  form.addEventListener("submit", function (event) {
    if (sending) {
      event.preventDefault();
      return;
    }
    if (!message.value.trim()) {
      event.preventDefault();
      message.focus();
      return;
    }
    sending = true;
    if (activeRecognition) {
      activeRecognition.abort();
      activeRecognition = null;
      setMicListening(false);
    }
    if (sendButton) sendButton.classList.add("is-sending");
    if (micButton) micButton.disabled = true;
  });

  message.addEventListener("keydown", function (event) {
    if (event.key !== "Enter" || event.shiftKey || event.isComposing) return;
    event.preventDefault();
    if (!message.value.trim() || sending) return;
    if (typeof form.requestSubmit === "function") {
      if (sendButton) form.requestSubmit(sendButton);
      else form.requestSubmit();
    } else {
      form.submit();
    }
  });

  if (!micButton || !status) return;

  const setSpeechStatus = function (text, isError) {
    status.textContent = text;
    status.classList.toggle("is-error", Boolean(isError));
  };

  const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (typeof Recognition !== "function") {
    setSpeechStatus(form.dataset.speechUnsupportedMessage, false);
    micButton.disabled = true;
    return;
  }

  micButton.disabled = false;
  micButton.addEventListener("click", function () {
    if (activeRecognition) {
      try {
        activeRecognition.stop();
      } catch {
        activeRecognition.abort();
        activeRecognition = null;
        setMicListening(false);
        setSpeechStatus(form.dataset.speechErrorMessage, true);
      }
      return;
    }
    const recognition = new Recognition();
    recognition.lang = form.dataset.speechLanguage || "en-US";
    recognition.interimResults = false;
    recognition.maxAlternatives = 1;
    activeRecognition = recognition;
    let receivedSpeech = false;
    let recognitionError = false;

    setMicListening(true);
    setSpeechStatus(form.dataset.listeningMessage, false);

    recognition.onresult = function (event) {
      const result = event.results[event.resultIndex] || event.results[0];
      const transcript = result && result[0] && result[0].transcript.trim();
      if (!transcript) return;
      message.value = [message.value.trim(), transcript].filter(Boolean).join(" ");
      message.dispatchEvent(new Event("input", { bubbles: true }));
      message.focus();
      receivedSpeech = true;
      setSpeechStatus(form.dataset.readyMessage, false);
    };

    recognition.onerror = function (event) {
      recognitionError = true;
      if (activeRecognition === recognition) activeRecognition = null;
      setMicListening(false);
      if (event.error === "not-allowed" || event.error === "service-not-allowed") {
        setSpeechStatus(form.dataset.speechDeniedMessage, true);
      } else if (event.error === "no-speech") {
        setSpeechStatus(form.dataset.speechNoResultMessage, true);
      } else {
        setSpeechStatus(form.dataset.speechErrorMessage, true);
      }
    };

    recognition.onend = function () {
      if (activeRecognition !== recognition) return;
      activeRecognition = null;
      setMicListening(false);
      if (!receivedSpeech && !recognitionError) {
        setSpeechStatus(form.dataset.speechNoResultMessage, true);
      }
    };

    try {
      recognition.start();
    } catch (error) {
      activeRecognition = null;
      setMicListening(false);
      setSpeechStatus(form.dataset.speechErrorMessage, true);
    }
  });

  window.addEventListener("pagehide", function () {
    activeRecognition?.abort();
    activeRecognition = null;
    setMicListening(false);
  });

  window.addEventListener("pageshow", function (event) {
    if (sendButton) sendButton.classList.remove("is-sending");
    sending = false;
    if (!event.persisted) return;
    activeRecognition?.abort();
    activeRecognition = null;
    micButton.disabled = false;
    setMicListening(false);
  });
});
