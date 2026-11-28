// Error checker: drag & drop, paste (Win+Shift+S then Ctrl+V), preview, early file checks, no double submit.
// The server checks everything again; this only saves the user a round trip.
(function () {
  var form = document.getElementById('shot-form');
  if (!form) return;

  var MAX_BYTES = 5 * 1024 * 1024;
  var TYPES = ['image/png', 'image/jpeg', 'image/webp'];
  var input = document.getElementById('screenshot');
  var zone = document.getElementById('dropzone');
  var chip = document.getElementById('file-chip');
  var preview = document.getElementById('shot-preview');
  var nameEl = document.getElementById('file-name');
  var sizeEl = document.getElementById('file-size');
  var removeBtn = document.getElementById('file-remove');
  var error = document.getElementById('shot-error');
  var submit = document.getElementById('shot-submit');
  var label = submit ? submit.querySelector('.btn-label') : null;
  var idleText = label ? label.textContent : '';
  var currentUrl = null;

  function showError(message) {
    if (!error) return;
    error.textContent = message;
    error.hidden = !message;
  }

  function formatSize(bytes) {
    return bytes < 1024 * 1024 ? Math.max(1, Math.round(bytes / 1024)) + ' KB' : (bytes / (1024 * 1024)).toFixed(1) + ' MB';
  }

  function reset() {
    if (currentUrl) { URL.revokeObjectURL(currentUrl); currentUrl = null; }
    if (input) input.value = '';
    if (preview) preview.removeAttribute('src');
    if (chip) chip.hidden = true;
    if (zone) zone.hidden = false;
  }

  function accept(file) {
    showError('');
    if (TYPES.indexOf(file.type) === -1) { reset(); showError('Choose a PNG, JPG or WebP screenshot.'); return; }
    if (file.size > MAX_BYTES) { reset(); showError('That file is larger than 5 MB. Choose a smaller screenshot.'); return; }
    if (currentUrl) URL.revokeObjectURL(currentUrl);
    currentUrl = URL.createObjectURL(file);
    preview.src = currentUrl;
    nameEl.textContent = file.name || 'Pasted screenshot';
    sizeEl.textContent = formatSize(file.size);
    chip.hidden = false;
    zone.hidden = true;
  }

  // Dropped and pasted files have to be put into the real file input so they are uploaded with the form.
  function setFile(file) {
    if (!file || !input) return;
    try {
      var transfer = new DataTransfer();
      transfer.items.add(file);
      input.files = transfer.files;
    } catch (e) {
      showError('This browser cannot attach that image. Use Browse instead.');
      return;
    }
    accept(file);
  }

  if (input) {
    input.addEventListener('change', function () {
      var file = input.files && input.files[0];
      if (file) accept(file); else reset();
    });
  }

  if (zone) {
    ['dragenter', 'dragover'].forEach(function (name) {
      zone.addEventListener(name, function (event) { event.preventDefault(); zone.classList.add('is-drag'); });
    });
    ['dragleave', 'drop'].forEach(function (name) {
      zone.addEventListener(name, function (event) { event.preventDefault(); zone.classList.remove('is-drag'); });
    });
    zone.addEventListener('drop', function (event) {
      var files = event.dataTransfer && event.dataTransfer.files;
      if (files && files[0]) setFile(files[0]);
    });
  }

  // A file dropped outside the box would otherwise make the browser leave the page.
  ['dragover', 'drop'].forEach(function (name) {
    window.addEventListener(name, function (event) { event.preventDefault(); });
  });

  document.addEventListener('paste', function (event) {
    var clipboard = event.clipboardData || window.clipboardData;
    var active = document.activeElement;
    var editingText = active && (active.tagName === 'TEXTAREA' ||
      (active.tagName === 'INPUT' && active.type !== 'file'));
    var pastedText = clipboard ? (clipboard.getData('text') || clipboard.getData('text/plain') || '') : '';
    // Never steal a text paste that the user aimed at a description box.
    if (editingText && pastedText.trim()) return;
    var items = (clipboard && clipboard.items) || [];
    for (var i = 0; i < items.length; i++) {
      if (items[i].kind === 'file' && items[i].type.indexOf('image/') === 0) {
        setFile(items[i].getAsFile());
        event.preventDefault();
        return;
      }
    }
  });

  if (removeBtn) removeBtn.addEventListener('click', function () { reset(); showError(''); });

  form.addEventListener('submit', function () {
    if (!submit) return;
    submit.disabled = true;
    if (label) label.textContent = 'Checking...';
  });

  // Coming back with the browser's Back button must not leave the button stuck on "Checking..."
  window.addEventListener('pageshow', function () {
    if (!submit) return;
    submit.disabled = false;
    if (label) label.textContent = idleText;
  });
})();
