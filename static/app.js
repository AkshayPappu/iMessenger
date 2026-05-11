/* ---------- DOM refs ---------- */
const $messages     = document.getElementById("messages");
const $total        = document.getElementById("stat-total");
const $replied      = document.getElementById("stat-replied");
const $skipped      = document.getElementById("stat-skipped");
const $avg          = document.getElementById("stat-avg");
const $threshold    = document.getElementById("threshold");
const $thresholdVal = document.getElementById("threshold-value");
const $context      = document.getElementById("user-context");
const $save         = document.getElementById("save-config");
const $configStatus = document.getElementById("config-status");
const $sseDot       = document.getElementById("sse-dot");
const $sseLabel     = document.getElementById("sse-label");

/* ---------- Helpers ---------- */
function relColor(score) {
  if (score >= 7) return "#22c55e";
  if (score >= 4) return "#eab308";
  return "#ef4444";
}

function fmtTime(iso) {
  const d = new Date(iso);
  return d.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })
       + " " + d.toLocaleDateString([], { month: "short", day: "numeric" });
}

function shortChat(guid) {
  if (!guid || guid === "unknown") return "";
  // "iMessage;-;+1234567890" → "+1234567890"
  // "iMessage;-;chat123456" → "chat123456"
  const parts = guid.split(";-;");
  return parts.length > 1 ? parts[1] : guid;
}

function buildCard(m) {
  const card = document.createElement("div");
  card.className = "msg-card";
  const pct = Math.round((m.relevance_score / 10) * 100);
  const chatLabel = shortChat(m.chat_guid);
  card.innerHTML = `
    <div class="msg-header">
      <span class="msg-from">${esc(m.sender)}</span>
      ${chatLabel ? `<span class="msg-chat">${esc(chatLabel)}</span>` : ""}
      <span class="msg-time">${fmtTime(m.created_at)}</span>
    </div>
    <div class="msg-body">${esc(m.body)}</div>
    <div class="msg-footer">
      <span class="badge ${m.replied ? "badge-replied" : "badge-skipped"}">
        ${m.replied ? "Replied" : "Skipped"}
      </span>
      <span>Relevance ${m.relevance_score}/10</span>
      <span class="relevance-bar">
        <span class="relevance-fill" style="width:${pct}%;background:${relColor(m.relevance_score)}"></span>
      </span>
    </div>
    ${m.ai_reply ? `<div class="msg-reply">${esc(m.ai_reply)}</div>` : ""}
  `;
  return card;
}

function esc(s) {
  const el = document.createElement("span");
  el.textContent = s || "";
  return el.innerHTML;
}

function clearEmpty() {
  const empty = $messages.querySelector(".empty-state");
  if (empty) empty.remove();
}

/* ---------- Stats ---------- */
function updateStats(s) {
  $total.textContent   = s.total;
  $replied.textContent = s.replied;
  $skipped.textContent = s.total - s.replied;
  $avg.textContent     = Number(s.avg_relevance).toFixed(1);
}

/* ---------- Initial load ---------- */
async function boot() {
  const [msgs, stats, cfg] = await Promise.all([
    fetch("/api/messages").then(r => r.json()),
    fetch("/api/stats").then(r => r.json()),
    fetch("/api/config").then(r => r.json()),
  ]);

  if (msgs.length) {
    clearEmpty();
    msgs.reverse().forEach(m => $messages.prepend(buildCard(m)));
  }
  updateStats(stats);

  $threshold.value    = cfg.threshold;
  $thresholdVal.textContent = cfg.threshold;
  $context.value      = cfg.user_context;
}

boot();

/* ---------- SSE ---------- */
function connectSSE() {
  const es = new EventSource("/stream");

  es.addEventListener("new_message", e => {
    clearEmpty();
    const m = JSON.parse(e.data);
    $messages.prepend(buildCard(m));
  });

  es.addEventListener("stats", e => {
    updateStats(JSON.parse(e.data));
  });

  es.onopen = () => {
    $sseDot.className  = "dot connected";
    $sseLabel.textContent = "Live";
  };

  es.onerror = () => {
    $sseDot.className  = "dot disconnected";
    $sseLabel.textContent = "Reconnecting\u2026";
  };
}

connectSSE();

/* ---------- Config panel ---------- */
$threshold.addEventListener("input", () => {
  $thresholdVal.textContent = $threshold.value;
});

$save.addEventListener("click", async () => {
  $configStatus.textContent = "";
  const resp = await fetch("/api/config", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      threshold: Number($threshold.value),
      user_context: $context.value,
    }),
  });
  if (resp.ok) {
    $configStatus.textContent = "Saved!";
    setTimeout(() => ($configStatus.textContent = ""), 2000);
  } else {
    $configStatus.style.color = "#ef4444";
    $configStatus.textContent = "Save failed";
  }
});
