/*
 * Anthology reusable streaming chat client.
 * Pairs with common/templates/common/chat_panel.html; speaks SSE against a
 * demo chat endpoint that proxies the unified LLM gateway.
 */
(function () {
  "use strict";

  function getCookie(name) {
    var match = document.cookie.match("(^|;)\\s*" + name + "\\s*=\\s*([^;]+)");
    return match ? match.pop() : "";
  }

  function csrfToken() {
    var meta = document.querySelector('meta[name="csrf-token"]');
    return (meta && meta.getAttribute("content")) || getCookie("csrftoken");
  }

  function initChat(container) {
    var form = container.querySelector(".anth-chat-form");
    var input = container.querySelector(".anth-chat-input");
    var log = container.querySelector(".anth-chat-log");
    var endpoint = container.getAttribute("data-chat-endpoint");

    function append(role, text) {
      var div = document.createElement("div");
      div.className = "anth-msg anth-msg-" + role;
      div.textContent = text;
      log.appendChild(div);
      log.scrollTop = log.scrollHeight;
      return div;
    }

    form.addEventListener("submit", function (event) {
      event.preventDefault();
      var message = input.value.trim();
      if (!message) return;
      append("user", message);
      input.value = "";

      var placeholder = append("assistant", "");
      var cursor = document.createElement("span");
      cursor.className = "anth-cursor";
      cursor.textContent = "▋";
      placeholder.appendChild(cursor);

      fetch(endpoint, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "X-CSRFToken": csrfToken(),
        },
        body: JSON.stringify({ message: message }),
      })
        .then(function (response) {
          if (!response.ok) {
            return response
              .json()
              .catch(function () { return null; })
              .then(function (data) {
                var message = (data && data.error && data.error.message) ||
                  "Request failed (" + response.status + ")";
                throw new Error(message);
              });
          }
          return response.body;
        })
        .then(function (body) {
          if (!body) throw new Error("Streaming is not supported in this environment");
          var reader = body.getReader();
          var decoder = new TextDecoder();
          var buffer = "";
          var text = "";

          function handleEvent(rawEvent) {
            var lines = rawEvent.split("\n");
            for (var i = 0; i < lines.length; i++) {
              var line = lines[i];
              if (line.indexOf("data: ") !== 0) continue;
              var data = line.slice(6).trim();
              if (data === "[DONE]") return false;
              try {
                var payload = JSON.parse(data);
                var delta =
                  payload.choices && payload.choices[0] && payload.choices[0].delta;
                if (delta && delta.content) {
                  text += delta.content;
                  placeholder.textContent = text;
                  placeholder.appendChild(cursor);
                  log.scrollTop = log.scrollHeight;
                }
              } catch (err) {
                /* keep-alive or non-JSON line: ignore */
              }
            }
            return true;
          }

          function pump() {
            return reader.read().then(function (result) {
              if (result.done) {
                cursor.remove();
                if (!text) placeholder.textContent = "(empty response)";
                return;
              }
              buffer += decoder.decode(result.value, { stream: true });
              var events = buffer.split("\n\n");
              buffer = events.pop();
              for (var i = 0; i < events.length; i++) {
                if (!handleEvent(events[i])) {
                  try { reader.cancel(); } catch (err) { /* noop */ }
                  cursor.remove();
                  return;
                }
              }
              return pump();
            }).catch(function () {
              cursor.remove();
              if (!text) placeholder.remove();
              append("error", "Connection interrupted, please retry.");
            });
          }
          return pump();
        })
        .catch(function (error) {
          placeholder.remove();
          append("error", error.message || "Request failed, please retry.");
        });
    });
  }

  document.querySelectorAll(".anth-chat[data-chat-endpoint]").forEach(initChat);
})();
