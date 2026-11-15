// Admin overview charts (Chart.js). If Chart.js did not load (offline, blocked CDN) the plain
// HTML bars stay visible instead, so the page never ends up empty.
document.addEventListener("DOMContentLoaded", function () {
  const dataEl = document.getElementById("admin-chart-data");
  if (!dataEl || typeof Chart === "undefined") return;
  const data = JSON.parse(dataEl.textContent);

  const css = getComputedStyle(document.documentElement);
  const color = function (name, fallback) { return css.getPropertyValue(name).trim() || fallback; };
  const palette = {
    signal: color("--signal", "#3158dc"),
    ok: color("--ok", "#1f9d67"),
    warn: "#c28b16",
    muted: color("--muted", "#617086"),
    ink: color("--ink", "#122033"),
    line: color("--line", "#dce3ed"),
  };
  Chart.defaults.font.family = getComputedStyle(document.body).fontFamily;
  Chart.defaults.color = palette.muted;
  Chart.defaults.maintainAspectRatio = false;

  function mount(name, build) {
    const box = document.querySelector('.chart-box[data-chart="' + name + '"]');
    if (!box) return;
    const fallback = box.parentElement.querySelector(".chart-fallback");
    box.hidden = false;
    if (fallback) fallback.hidden = true;
    build(box.querySelector("canvas"));
  }

  // How sessions ended: doughnut. data.status rows are [key, label, count].
  mount("status", function (canvas) {
    const colors = { RESOLVED: palette.ok, ESCALATED: palette.warn, ACTIVE: palette.signal, UNRESOLVED: palette.muted };
    const labels = { ESCALATED: "Referred to a technician" };
    new Chart(canvas, {
      type: "doughnut",
      data: {
        labels: data.status.map(function (r) { return labels[r[0]] || r[1]; }),
        datasets: [{ data: data.status.map(function (r) { return r[2]; }), backgroundColor: data.status.map(function (r) { return colors[r[0]]; }), borderWidth: 2, borderColor: "#fff" }],
      },
      options: { cutout: "62%", plugins: { legend: { position: "bottom", labels: { boxWidth: 12, usePointStyle: true } } } },
    });
  });

  // Problem areas: horizontal bars.
  mount("categories", function (canvas) {
    new Chart(canvas, {
      type: "bar",
      data: {
        labels: data.categories.map(function (c) { return c.label; }),
        datasets: [{ data: data.categories.map(function (c) { return c.count; }), backgroundColor: palette.signal, borderRadius: 6, maxBarThickness: 22 }],
      },
      options: {
        indexAxis: "y",
        plugins: { legend: { display: false } },
        scales: { x: { beginAtZero: true, ticks: { precision: 0 }, grid: { color: palette.line } }, y: { grid: { display: false } } },
      },
    });
  });

  // Sessions per day: line.
  mount("daily", function (canvas) {
    new Chart(canvas, {
      type: "line",
      data: {
        labels: data.daily.map(function (d) { return d.label; }),
        datasets: [{ data: data.daily.map(function (d) { return d.count; }), borderColor: palette.signal, backgroundColor: "rgba(49,88,220,.12)", fill: true, tension: 0.3, pointRadius: 3 }],
      },
      options: {
        plugins: { legend: { display: false } },
        scales: { y: { beginAtZero: true, ticks: { precision: 0 }, grid: { color: palette.line } }, x: { grid: { display: false } } },
      },
    });
  });
});
