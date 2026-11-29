/* TTS controls via the browser's native Web Speech API (zero backend cost).
 * Unsupported browsers: controls are hidden with an explanatory hint. */
(function () {
  "use strict";

  var speakAll = document.getElementById("vvSpeakAll");
  var hint = document.getElementById("vvTtsHint");

  if (!("speechSynthesis" in window)) {
    if (speakAll) speakAll.classList.add("d-none");
    document.querySelectorAll(".vv-speak").forEach(function (b) { b.classList.add("d-none"); });
    if (hint) hint.textContent = "Read aloud is not supported in this browser";
    return;
  }

  function resetLabels() {
    if (speakAll) speakAll.textContent = "Read aloud";
  }

  function speak(text) {
    window.speechSynthesis.cancel();
    var utterance = new SpeechSynthesisUtterance(text);
    utterance.onend = resetLabels;
    utterance.onerror = resetLabels;
    window.speechSynthesis.speak(utterance);
  }

  function stop() {
    window.speechSynthesis.cancel();
    resetLabels();
  }

  document.querySelectorAll(".vv-speak").forEach(function (button) {
    button.addEventListener("click", function (event) {
      event.stopPropagation(); // don't trigger the segment's seek
      if (window.speechSynthesis.speaking) {
        stop();
        return;
      }
      speak(button.getAttribute("data-speak") || "");
    });
  });

  if (speakAll) {
    speakAll.addEventListener("click", function () {
      if (window.speechSynthesis.speaking) {
        stop();
        return;
      }
      var reading = document.querySelector(".vv-reading");
      var text = reading
        ? reading.textContent
        : Array.prototype.slice
            .call(document.querySelectorAll(".vv-segment-text"))
            .map(function (el) { return el.textContent; })
            .join(" ");
      speak(text);
      speakAll.textContent = "Stop";
    });
  }

  window.addEventListener("beforeunload", stop);
})();
