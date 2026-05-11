import logging

import requests

import config

log = logging.getLogger(__name__)


def send_message(chat_guid: str, text: str) -> dict | None:
    """Send an iMessage reply via the BlueBubbles REST API."""
    url = f"{config.BB_SERVER_URL}/api/v1/message/text"
    params = {"password": config.BB_PASSWORD}
    payload = {
        "chatGuid": chat_guid,
        "text": text,
        "method": "private-api",
    }

    try:
        resp = requests.post(url, json=payload, params=params, timeout=15)
        resp.raise_for_status()
        return resp.json()
    except requests.RequestException:
        log.exception("Failed to send message via BlueBubbles")
        return None
