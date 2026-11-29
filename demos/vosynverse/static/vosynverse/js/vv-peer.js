/* Peer Play: host-authoritative sync via 2s polling, chat, reactions.
 * Host writes state through api/peer/<code>/control/ (host cookie); guests
 * follow server state. Guest correction rules (design D3):
 *  - play-state mismatch -> apply (pause snaps to server position exactly);
 *  - server position CHANGED since last poll -> host seeked, follow it;
 *  - steady playback -> no correction (avoids stutter from poll latency);
 *  - hard drift > 6s while both playing -> resync (late join / lost poll).
 * Production mapping: Django Channels consumers.
 * Two modes: detail page (start a session) and session page (run it). */
(function () {
  "use strict";

  // --- detail page mode: start a session ------------------------------------
  var startButton = document.getElementById("vvPeerStart");
  if (startButton) {
    startButton.addEventListener("click", function () {
      var name = window.vvGetCookie("vv_peer_name") || "Host";
      window.vvSetCookie("vv_peer_name", name, 60 * 60 * 24);
      fetch("/demos/vosynverse/api/peer/start/", window.vvPostInit({
        media_id: startButton.getAttribute("data-media-id"),
        name: name,
      }))
        .then(function (r) { return r.json(); })
        .then(function (payload) {
          if (payload.url) window.location.assign(payload.url);
        });
    });
    return; // session-page logic below does not apply here
  }

  // --- session page mode ------------------------------------------------------
  var stage = document.getElementById("vvStage");
  if (!stage) return;
  var code = stage.getAttribute("data-peer-code");
  var player = document.getElementById("vvPlayer");
  if (!code || !player) return;

  var reactionLayer = document.getElementById("vvReactionLayer");
  var chatLog = document.getElementById("vvChatLog");
  var chatForm = document.getElementById("vvChatForm");
  var chatInput = document.getElementById("vvChatInput");
  var chatUrl = "/demos/vosynverse/api/peer/" + code + "/chat/";
  var chatSendUrl = "/demos/vosynverse/api/peer/" + code + "/chat-send/";
  var stateUrl = "/demos/vosynverse/api/peer/" + code + "/state/";
  var controlUrl = "/demos/vosynverse/api/peer/" + code + "/control/";
  var reactionUrl = "/demos/vosynverse/api/peer/" + code + "/reaction/";
  var endUrl = "/demos/vosynverse/api/peer/" + code + "/end/";

  function nickname() {
    return window.vvGetCookie("vv_peer_name") || "Guest";
  }

  var isHost = !!window.vvGetCookie("vv_host_" + code);
  var ended = false;
  var lastChatId = 0;
  var lastServerPosition = 0;

  var roleBadge = document.getElementById("vvRoleBadge");
  if (roleBadge) roleBadge.textContent = isHost ? "Host · " + nickname() : "Guest · " + nickname();

  // Inline join overlay (no window.prompt: automation- and popup-friendly).
  var joinOverlay = document.getElementById("vvJoinOverlay");
  function ensureNickname() {
    if (joinOverlay) {
      if (window.vvGetCookie("vv_peer_name")) joinOverlay.classList.add("d-none");
      else joinOverlay.classList.remove("d-none");
    }
  }
  if (joinOverlay) {
    joinOverlay.addEventListener("submit", function (event) {
      event.preventDefault();
      var input = document.getElementById("vvJoinName");
      var name = (input.value || "").trim().slice(0, 40) || "Guest";
      window.vvSetCookie("vv_peer_name", name, 60 * 60 * 24);
      joinOverlay.classList.add("d-none");
      if (roleBadge) roleBadge.textContent = isHost ? "Host · " + name : "Guest · " + name;
    });
  }
  ensureNickname();

  // --- host: broadcast own actions -----------------------------------------
  if (isHost) {
    player.addEventListener("play", function () {
      fetch(controlUrl, window.vvPostInit({ playing: true, position: player.currentTime || 0 }));
    });
    player.addEventListener("pause", function () {
      fetch(controlUrl, window.vvPostInit({ playing: false, position: player.currentTime || 0 }));
    });
    player.addEventListener("seeked", function () {
      fetch(controlUrl, window.vvPostInit({ playing: !player.paused, position: player.currentTime || 0 }));
    });
    // keep the server position fresh for late joiners while playing
    setInterval(function () {
      if (!player.paused && !ended) {
        fetch(controlUrl, window.vvPostInit({ playing: true, position: player.currentTime || 0 }));
      }
    }, 5000);
    var endButton = document.getElementById("vvPeerEnd");
    if (endButton) {
      endButton.classList.remove("d-none");
      endButton.addEventListener("click", function () {
        fetch(endUrl, window.vvPostInit({})).then(function () {
          ended = true;
          showEnded();
        });
      });
    }
  }

  // --- reactions ------------------------------------------------------------
  document.querySelectorAll(".vv-react").forEach(function (button) {
    button.addEventListener("click", function () {
      fetch(reactionUrl, window.vvPostInit({ emoji: button.getAttribute("data-emoji") }));
    });
  });

  function floatReaction(name, emoji) {
    if (!reactionLayer) return;
    var bubble = document.createElement("div");
    bubble.className = "vv-reaction-float";
    bubble.style.left = (10 + Math.random() * 70) + "%";
    bubble.textContent = emoji + " " + name;
    reactionLayer.appendChild(bubble);
    setTimeout(function () { bubble.remove(); }, 2500);
  }

  // --- chat -------------------------------------------------------------------
  function appendChat(message) {
    if (!chatLog) return;
    var line = document.createElement("div");
    line.className = "vv-chat-line";
    var name = document.createElement("span");
    name.className = "vv-chat-name";
    name.textContent = message.name;
    line.appendChild(name);
    line.appendChild(document.createTextNode(message.text));
    chatLog.appendChild(line);
    chatLog.scrollTop = chatLog.scrollHeight;
  }

  if (chatForm) {
    chatForm.addEventListener("submit", function (event) {
      event.preventDefault();
      var text = (chatInput.value || "").trim();
      if (!text) return;
      chatInput.value = "";
      fetch(chatSendUrl, window.vvPostInit({ text: text }));
    });
  }

  // --- sync polling -----------------------------------------------------------
  function applyState(state) {
    if (state.status === "ended") {
      ended = true;
      showEnded();
      return;
    }
    (state.recent_reactions || []).forEach(function (r) { floatReaction(r.name, r.emoji); });

    if (!isHost) {
      var local = player.currentTime || 0;
      var serverPos = state.position;
      var localPlaying = !player.paused;
      if (state.playing !== localPlaying) {
        // play-state mismatch: adopt the host state fully
        if (state.playing) {
          if (Math.abs(local - serverPos) > 2.5 && isFinite(player.duration)) {
            player.currentTime = serverPos;
          }
          player.play().catch(function () { /* autoplay policy */ });
        } else {
          player.pause();
          if (isFinite(player.duration)) player.currentTime = serverPos;
        }
      } else if (state.playing && localPlaying) {
        // both playing: follow only when the host seeked or we are way off
        var hostSeeked = Math.abs(serverPos - lastServerPosition) > 1.5;
        if ((hostSeeked || Math.abs(local - serverPos) > 6) && isFinite(player.duration)) {
          player.currentTime = serverPos;
        }
      } else if (!state.playing && !localPlaying) {
        // both paused: follow host seeks while paused
        if (serverPos !== lastServerPosition && Math.abs(local - serverPos) > 1.0 && isFinite(player.duration)) {
          player.currentTime = serverPos;
        }
      }
    }
    lastServerPosition = state.position;
  }

  function showEnded() {
    var overlay = document.getElementById("vvEndedOverlay");
    if (overlay) overlay.classList.remove("d-none");
    try { player.pause(); } catch (err) { /* noop */ }
  }

  function poll() {
    if (ended) return;
    fetch(stateUrl)
      .then(function (r) { return r.json(); })
      .then(applyState)
      .catch(function () { /* transient */ });
    fetch(chatUrl + "?after=" + lastChatId)
      .then(function (r) { return r.json(); })
      .then(function (payload) {
        (payload.messages || []).forEach(function (m) {
          lastChatId = Math.max(lastChatId, m.id);
          appendChat(m);
        });
      })
      .catch(function () { /* transient */ });
  }

  poll();
  setInterval(poll, 2000);
})();
