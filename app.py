import json
import logging
import queue

from flask import Flask, Response, jsonify, render_template, request

import config
import database
from ai_agent import analyze_message
from bluebubbles import send_message

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
log = logging.getLogger(__name__)

app = Flask(__name__)

# ---------- SSE -----------------------------------------------------------

_listeners: list[queue.Queue] = []


def _broadcast(event: str, data: dict) -> None:
    payload = f"event: {event}\ndata: {json.dumps(data)}\n\n"
    dead: list[queue.Queue] = []
    for q in _listeners:
        try:
            q.put_nowait(payload)
        except queue.Full:
            dead.append(q)
    for q in dead:
        _listeners.remove(q)


@app.route("/stream")
def stream():
    def _gen():
        q: queue.Queue = queue.Queue(maxsize=256)
        _listeners.append(q)
        try:
            while True:
                try:
                    msg = q.get(timeout=30)
                    yield msg
                except queue.Empty:
                    yield ": keepalive\n\n"
        finally:
            _listeners.remove(q)

    return Response(_gen(), mimetype="text/event-stream")


# ---------- BlueBubbles webhook -------------------------------------------

@app.route("/webhook", methods=["POST"])
def bb_webhook():
    data = request.get_json(silent=True) or {}
    event_type = data.get("type")

    if event_type != "new-message":
        return jsonify({"ok": True, "skipped": event_type})

    msg_data = data.get("data", {})

    if msg_data.get("isFromMe"):
        return jsonify({"ok": True, "skipped": "own message"})

    chats = msg_data.get("chats", [])
    chat_guid = chats[0].get("guid", "unknown") if chats else "unknown"
    body = msg_data.get("text", "")
    handle = msg_data.get("handle", {})
    sender = handle.get("address", "unknown") if isinstance(handle, dict) else "unknown"

    log.info("iMessage from %s in %s: %s", sender, chat_guid, body)

    if not body.strip():
        return jsonify({"ok": True, "skipped": "empty message"})

    result = analyze_message(sender, body)
    relevance = result["relevance_score"]
    reply_text = result.get("reply")
    should_reply = relevance >= config.RELEVANCE_THRESHOLD and reply_text

    record = database.save_message(
        sender=sender,
        chat_guid=chat_guid,
        body=body,
        relevance_score=relevance,
        ai_reply=reply_text,
        replied=bool(should_reply),
    )

    _broadcast("new_message", record)
    _broadcast("stats", database.get_stats())

    if should_reply:
        send_message(chat_guid, reply_text)
        log.info("Replied in %s (relevance %d): %s", chat_guid, relevance, reply_text)
    else:
        log.info("Skipped %s (relevance %d)", sender, relevance)

    return jsonify({"ok": True})


# ---------- Dashboard & API -----------------------------------------------

@app.route("/")
def dashboard():
    return render_template("dashboard.html")


@app.route("/api/messages")
def api_messages():
    limit = request.args.get("limit", 50, type=int)
    offset = request.args.get("offset", 0, type=int)
    return jsonify(database.get_messages(limit, offset))


@app.route("/api/stats")
def api_stats():
    return jsonify(database.get_stats())


@app.route("/api/config", methods=["GET", "POST"])
def api_config():
    if request.method == "POST":
        data = request.get_json(silent=True) or {}
        if "threshold" in data:
            config.RELEVANCE_THRESHOLD = int(data["threshold"])
        if "user_context" in data:
            config.USER_CONTEXT = str(data["user_context"])
        return jsonify({"ok": True})
    return jsonify({
        "threshold": config.RELEVANCE_THRESHOLD,
        "user_context": config.USER_CONTEXT,
    })


# ---------- Boot ----------------------------------------------------------

if __name__ == "__main__":
    database.init_db()
    log.info("Dashboard  → http://localhost:5000")
    log.info("Webhook    → http://localhost:5000/webhook")
    log.info("Register this webhook URL in BlueBubbles Server settings")
    app.run(host="0.0.0.0", port=5000, debug=True, threaded=True)
