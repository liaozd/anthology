/* Translation panel: translate transcript segments via the demo's gateway
 * endpoint (server side goes through the unified LLM gateway, cached).
 * One failed segment shows an inline error but does NOT abort the batch. */
(function () {
  "use strict";

  var button = document.getElementById("vvTranslate");
  var langSelect = document.getElementById("vvLang");
  var transcript = document.getElementById("vvTranscript");
  if (!button || !langSelect || !transcript) return;
  var base = "/demos/vosynverse/api/transcript/";

  button.addEventListener("click", function () {
    var lang = langSelect.value;
    var segments = Array.prototype.slice.call(transcript.querySelectorAll(".vv-segment"));
    if (!segments.length) return;
    button.disabled = true;
    button.textContent = "Translating…";

    var chain = Promise.resolve();
    segments.forEach(function (segment) {
      chain = chain.then(function () {
        var out = segment.querySelector(".vv-translation");
        out.classList.remove("d-none");
        out.textContent = "…";
        return fetch(base + segment.dataset.segmentId + "/translate/", window.vvPostInit({ lang: lang }))
          .then(function (r) { return r.json(); })
          .then(function (payload) {
            if (payload.error) throw new Error(payload.error);
            out.textContent = payload.text;
          })
          .catch(function (err) {
            // per-segment error: keep the batch going
            out.textContent = "⚠ " + ((err && err.message) || "Translation failed");
          });
      });
    });

    chain.finally(function () {
      button.disabled = false;
      button.textContent = "Translate";
    });
  });
})();
