document.addEventListener("DOMContentLoaded", function () {
  if (document.body.classList.contains("chat-mode")) {
    let viewportTimer;
    const updateChatViewport = function () {
      const viewportHeight = window.visualViewport ? window.visualViewport.height : window.innerHeight;
      document.documentElement.style.setProperty("--chat-viewport-height", Math.round(viewportHeight) + "px");
    };
    const settleChatViewport = function () {
      window.clearTimeout(viewportTimer);
      viewportTimer = window.setTimeout(updateChatViewport, 120);
    };
    updateChatViewport();
    window.addEventListener("resize", settleChatViewport, { passive: true });
    if (window.visualViewport) window.visualViewport.addEventListener("resize", settleChatViewport, { passive: true });
  }

  const thread = document.querySelector("#chat-thread");
  if (thread) thread.scrollTop = thread.scrollHeight;

  // After each answer the page reloads. Move focus to the new prompt so keyboard
  // and screen-reader users land on the thing they need to respond to.
  const latest = document.getElementById("latest-msg");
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

  // Typing must work even when the browser has no speech recognition and even
  // if the mic elements are missing. Never disable the submit button here:
  // some browsers drop the submission when the button is disabled mid-submit.
  let sending = false;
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

  const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (typeof Recognition !== "function") {
    status.textContent = form.dataset.speechUnsupportedMessage;
    micButton.disabled = true;
    return;
  }

  micButton.disabled = false;
  micButton.addEventListener("click", function () {
    const recognition = new Recognition();
    recognition.lang = form.dataset.speechLanguage || "en-US";
    recognition.interimResults = false;
    recognition.maxAlternatives = 1;
    let receivedSpeech = false;
    let recognitionError = false;

    micButton.disabled = true;
    micButton.classList.add("is-listening");
    status.textContent = form.dataset.listeningMessage;

    recognition.onresult = function (event) {
      const transcript = event.results[0][0].transcript.trim();
      if (!transcript) return;
      message.value = [message.value.trim(), transcript].filter(Boolean).join(" ");
      message.focus();
      receivedSpeech = true;
      status.textContent = form.dataset.readyMessage;
    };

    recognition.onerror = function (event) {
      recognitionError = true;
      if (event.error === "not-allowed" || event.error === "service-not-allowed") {
        status.textContent = form.dataset.speechDeniedMessage;
      } else if (event.error === "no-speech") {
        status.textContent = form.dataset.speechNoResultMessage;
      } else {
        status.textContent = form.dataset.speechErrorMessage;
      }
    };

    recognition.onend = function () {
      micButton.disabled = false;
      micButton.classList.remove("is-listening");
      if (!receivedSpeech && !recognitionError) {
        status.textContent = form.dataset.speechNoResultMessage;
      }
    };

    try {
      recognition.start();
    } catch (error) {
      micButton.disabled = false;
      micButton.classList.remove("is-listening");
      status.textContent = form.dataset.speechErrorMessage;
    }
  });

  window.addEventListener("pageshow", function (event) {
    if (sendButton) sendButton.classList.remove("is-sending");
    sending = false;
    if (!event.persisted) return;
    micButton.disabled = false;
    micButton.classList.remove("is-listening");
  });
});
