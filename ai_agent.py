import json
import logging

from google import genai

import config

log = logging.getLogger(__name__)

_client: genai.Client | None = None


def _get_client() -> genai.Client:
    global _client
    if _client is None:
        _client = genai.Client(api_key=config.GEMINI_API_KEY)
    return _client


_SYSTEM_PROMPT = """\
You are an AI assistant that screens incoming iMessages for a user.

USER PROFILE:
{user_context}

RELEVANCE THRESHOLD: {threshold}/10

YOUR JOB:
1. Read the incoming iMessage.
2. Rate its relevance to the user on a scale of 0-10.
3. If relevance >= {threshold}, compose a short, natural reply as if you were the user.
4. If relevance < {threshold}, do NOT compose a reply.

RESPOND WITH VALID JSON ONLY — no markdown fences, no extra text:
{{
  "relevance_score": <int 0-10>,
  "reason": "<one-sentence explanation>",
  "reply": "<reply text or null if not relevant>"
}}
"""


def analyze_message(sender: str, body: str) -> dict:
    """Return {"relevance_score": int, "reason": str, "reply": str|None}."""
    client = _get_client()
    system = _SYSTEM_PROMPT.format(
        user_context=config.USER_CONTEXT,
        threshold=config.RELEVANCE_THRESHOLD,
    )
    user_msg = f"From: {sender}\nMessage: {body}"

    try:
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=user_msg,
            config=genai.types.GenerateContentConfig(
                system_instruction=system,
                temperature=0.4,
            ),
        )
        text = response.text.strip()
        if text.startswith("```"):
            text = text.split("\n", 1)[1].rsplit("```", 1)[0].strip()
        result = json.loads(text)
    except Exception:
        log.exception("Gemini call failed — defaulting to no-reply")
        result = {"relevance_score": 0, "reason": "AI analysis failed", "reply": None}

    result.setdefault("relevance_score", 0)
    result.setdefault("reason", "")
    result.setdefault("reply", None)
    return result
