/* Transcript panel (click-to-seek + active highlight) and playback progress
 * memory (per visitor session, throttled POST). */
(function () {
  "use strict";

  var player = document.getElementById("vvPlayer");
  var stage = document.getElementById("vvStage");
  if (!player || !stage) return;
  var transcript = document.getElementById("vvTranscript");
  var segments = transcript
    ? Array.prototype.slice.call(transcript.querySelectorAll(".vv-segment"))
    : [];

  // Click a segment -> seek + play (seek queues even before metadata loads).
  segments.forEach(function (segment) {
    var timeEl = segment.querySelector(".vv-segment-time");
    if (timeEl) timeEl.textContent = window.vvFmt(segment.dataset.start);
    segment.addEventListener("click", function () {
      player.currentTime = parseFloat(segment.dataset.start);
      updateHighlight(player.currentTime);
      var playing = player.play();
      if (playing && playing.catch) playing.catch(function () { /* autoplay policy */ });
    });
  });

  // Highlight the segment covering the current time.
  function updateHighlight(t) {
    if (!segments.length) return;
    var active = null;
    segments.forEach(function (segment) {
      var inRange =
        t >= parseFloat(segment.dataset.start) && t < parseFloat(segment.dataset.end);
      segment.classList.toggle("active", inRange);
      if (inRange) active = segment;
    });
    if (active && transcript) {
      var target = active.offsetTop - transcript.offsetTop - transcript.clientHeight / 2;
      if (Math.abs(transcript.scrollTop - target) > transcript.clientHeight / 2) {
        transcript.scrollTop = target;
      }
    }
  }

  player.addEventListener("timeupdate", function () {
    updateHighlight(player.currentTime);
  });
  player.addEventListener("seeked", function () {
    updateHighlight(player.currentTime);
  });
  player.addEventListener("loadedmetadata", function () {
    updateHighlight(player.currentTime);
  });

  // Playback progress memory: resume on load, throttled save while playing.
  var progressUrl = stage.getAttribute("data-progress-url");
  if (!progressUrl) return;

  fetch(progressUrl)
    .then(function (r) { return r.json(); })
    .then(function (data) {
      var saved = data.position;
      if (
        saved && saved > 5 && isFinite(player.duration) &&
        saved < player.duration - 2
      ) {
        player.currentTime = saved;
      }
    })
    .catch(function () { /* progress is best-effort */ });

  var lastSent = 0;
  function sendProgress(force) {
    var now = Date.now();
    if (!force && now - lastSent < 4500) return;
    lastSent = now;
    fetch(progressUrl, window.vvPostInit({ position: player.currentTime || 0 }))
      .catch(function () { /* best-effort */ });
  }

  // pause/pagehide are the "final" saves: bypass the throttle.
  player.addEventListener("pause", function () { sendProgress(true); });
  player.addEventListener("timeupdate", function () { sendProgress(false); });
  window.addEventListener("pagehide", function () { sendProgress(true); });
})();
