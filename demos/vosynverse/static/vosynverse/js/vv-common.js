/* Shared helpers for VosynVerse demo pages (no build chain). */
(function () {
  "use strict";

  window.vvCsrf = function () {
    var meta = document.querySelector('meta[name="csrf-token"]');
    if (meta && meta.getAttribute("content")) return meta.getAttribute("content");
    var match = document.cookie.match("(^|;)\\s*csrftoken\\s*=\\s*([^;]+)");
    return match ? match.pop() : "";
  };

  window.vvPostInit = function (body) {
    return {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "X-CSRFToken": window.vvCsrf(),
      },
      body: JSON.stringify(body),
    };
  };

  window.vvGetCookie = function (name) {
    var match = document.cookie.match("(^|;)\\s*" + name + "\\s*=\\s*([^;]+)");
    return match ? match.pop() : "";
  };

  window.vvSetCookie = function (name, value, maxAgeSeconds) {
    document.cookie =
      name + "=" + value + "; path=/; max-age=" + (maxAgeSeconds || 86400) + "; SameSite=Lax";
  };

  window.vvFmt = function (sec) {
    sec = Math.max(0, Math.floor(parseFloat(sec) || 0));
    return Math.floor(sec / 60) + ":" + String(sec % 60).padStart(2, "0");
  };
})();
