/* VeritasID site — progressive enhancement. No dependencies. */
(function () {
  "use strict";

  /* ---------- footer year ---------- */
  var yearEl = document.getElementById("year");
  if (yearEl) yearEl.textContent = String(new Date().getFullYear());

  /* ---------- mobile nav ---------- */
  var toggle = document.querySelector(".nav-toggle");
  var nav = document.getElementById("site-nav");
  if (toggle && nav) {
    toggle.addEventListener("click", function () {
      var open = nav.classList.toggle("open");
      toggle.setAttribute("aria-expanded", String(open));
    });
    nav.addEventListener("click", function (e) {
      if (e.target.tagName === "A") {
        nav.classList.remove("open");
        toggle.setAttribute("aria-expanded", "false");
      }
    });
  }

  /* ---------- copy buttons ---------- */
  document.querySelectorAll(".copy-btn").forEach(function (btn) {
    btn.addEventListener("click", function () {
      var target = document.getElementById(btn.getAttribute("data-copy"));
      if (!target) return;
      var text = target.textContent;
      var done = function () {
        var original = btn.textContent;
        btn.textContent = "Copied";
        setTimeout(function () { btn.textContent = original; }, 1400);
      };
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(text).then(done, done);
      } else {
        var ta = document.createElement("textarea");
        ta.value = text;
        document.body.appendChild(ta);
        ta.select();
        try { document.execCommand("copy"); } catch (e) { /* noop */ }
        document.body.removeChild(ta);
        done();
      }
    });
  });

  /* ---------- verify demo ---------- */
  var dropzone = document.getElementById("dropzone");
  var fileInput = document.getElementById("file-input");
  var verdictOut = document.getElementById("verdict-out");
  if (!dropzone || !verdictOut) return;

  var MAX_BYTES = 25 * 1024 * 1024;
  var pending = false;

  var SAMPLES = {
    signed: {
      verdict: "valid",
      file: "signed.jpg",
      manifest: { title: "Product launch still", signature_info: { issuer: "demo-anchor" } },
      reason: null
    },
    tampered: {
      verdict: "invalid_signature",
      file: "tampered.jpg",
      manifest: { title: "Product launch still", signature_info: { issuer: "demo-anchor" } },
      reason: "manifest signature does not match stored digest"
    },
    plain: {
      verdict: "no_manifest",
      file: "unsigned.png",
      manifest: null,
      reason: "no C2PA manifest present"
    }
  };

  function verdictClass(v) {
    if (v === "valid") return "v-valid";
    if (v === "invalid_signature" || v === "untrusted_signer") return "v-invalid";
    if (v === "no_manifest" || v === "unsupported_format" || v === "parse_error") return "v-neutral";
    return "v-warning";
  }

  function renderVerdict(data, meta) {
    var payload = {
      verdict: data.verdict,
      manifest_summary: data.manifest_summary || null,
      reason: data.reason || null,
      trust_score: null
    };
    var cls = verdictClass(data.verdict);
    var html =
      '<span class="verdict-status ' + cls + '">' + escapeHtml(data.verdict) + '</span>\n' +
      escapeHtml(JSON.stringify(payload, null, 2)) +
      '\n<span class="verdict-meta">' + escapeHtml(meta) + " · trust_score reserved (Wave 2)</span>";
    verdictOut.innerHTML = html;
  }

  function escapeHtml(s) {
    return String(s).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }

  function simulate(sampleKey) {
    if (pending) return;
    pending = true;
    setButtonsDisabled(true);
    var sample = SAMPLES[sampleKey];
    verdictOut.innerHTML =
      '<span class="verdict-status v-neutral">verifying…</span>\n' +
      '<span class="verdict-meta">simulated latency · demo mode</span>';
    var latency = 350 + Math.floor(Math.random() * 500);
    setTimeout(function () {
      renderVerdict(sample, sample.file + " · " + latency + "ms");
      pending = false;
      setButtonsDisabled(false);
    }, latency);
  }

  function setButtonsDisabled(disabled) {
    document.querySelectorAll(".sample-btn").forEach(function (b) { b.disabled = disabled; });
  }

  /* Try the real API first when the site is served next to a running server;
     fall back to a clearly-labeled simulation otherwise. */
  function tryRealVerify(file, fallback) {
    var controller = typeof AbortController !== "undefined" ? new AbortController() : null;
    var timer = controller ? setTimeout(function () { controller.abort(); }, 4000) : null;
    var form = new FormData();
    form.append("file", file, file.name);
    fetch("/v1/verify", { method: "POST", body: form, signal: controller ? controller.signal : undefined })
      .then(function (res) { return res.json(); })
      .then(function (data) {
        if (timer) clearTimeout(timer);
        renderVerdict({
          verdict: data.verdict,
          manifest_summary: data.manifest_summary,
          reason: data.reason
        }, file.name + " · live API");
        pending = false;
        setButtonsDisabled(false);
      })
      .catch(function () {
        if (timer) clearTimeout(timer);
        fallback();
      });
  }

  function handleFile(file) {
    if (!file) return;
    if (file.type !== "image/jpeg" && file.type !== "image/png") {
      verdictOut.innerHTML =
        '<span class="verdict-status v-neutral">unsupported_format</span>\n' +
        'reason: only image/jpeg and image/png are accepted';
      return;
    }
    if (file.size > MAX_BYTES) {
      verdictOut.innerHTML =
        '<span class="verdict-status v-neutral">too large</span>\n' +
        "reason: file exceeds 25MB cap (" + Math.round(file.size / 1048576) + "MB)";
      return;
    }
    if (pending) return;
    pending = true;
    setButtonsDisabled(true);
    verdictOut.innerHTML =
      '<span class="verdict-status v-neutral">verifying…</span>\n' +
      '<span class="verdict-meta">' + escapeHtml(file.name) + " · " + Math.round(file.size / 1024) + "KB</span>";

    tryRealVerify(file, function () {
      /* API unreachable — simulate a verdict from filename hints so the demo
         still teaches the response shape. */
      var name = file.name.toLowerCase();
      var key = name.indexOf("tamper") !== -1 || name.indexOf("fake") !== -1 ? "tampered"
              : name.indexOf("unsigned") !== -1 || name.indexOf("plain") !== -1 ? "plain"
              : "signed";
      var sample = SAMPLES[key];
      renderVerdict(sample, file.name + " · simulated (API offline)");
      pending = false;
      setButtonsDisabled(false);
    });
  }

  dropzone.addEventListener("click", function (e) {
    if (e.target.closest(".dropzone-link")) return; // label handles it natively
    fileInput.click();
  });
  dropzone.addEventListener("keydown", function (e) {
    if (e.key === "Enter" || e.key === " ") { e.preventDefault(); fileInput.click(); }
  });
  fileInput.addEventListener("change", function () { handleFile(fileInput.files[0]); fileInput.value = ""; });
  ["dragenter", "dragover"].forEach(function (evt) {
    dropzone.addEventListener(evt, function (e) { e.preventDefault(); dropzone.classList.add("dragover"); });
  });
  ["dragleave", "drop"].forEach(function (evt) {
    dropzone.addEventListener(evt, function (e) { e.preventDefault(); dropzone.classList.remove("dragover"); });
  });
  dropzone.addEventListener("drop", function (e) {
    if (e.dataTransfer && e.dataTransfer.files && e.dataTransfer.files[0]) {
      handleFile(e.dataTransfer.files[0]);
    }
  });

  document.querySelectorAll(".sample-btn").forEach(function (btn) {
    btn.addEventListener("click", function () { simulate(btn.getAttribute("data-sample")); });
  });
})();
