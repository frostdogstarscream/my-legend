"""One bounded model call that proposes creation options. It never starts a job."""
from __future__ import annotations

import json
import os
from typing import Literal

from pydantic import Field

from .contracts import Contract
from .repository import ProductionError

GENRES = ["国风奇幻", "冒险成长", "悬疑推理", "生活治愈", "都市情感", "科幻"]
MODES = ["viral_drama", "serialized"]
DURATIONS = [90, 120, 150, 180]
DEFAULT_GENRE = GENRES[0]
DEFAULT_DURATION = 120

SYSTEM = (
    "你是短剧策划助手。根据用户的一句话灵感，选择最合适的创作选项。"
    "只输出一个 JSON 对象，不要输出解释或 Markdown。"
    "字段：title（不超过20字，可留空）、genre（必须从给定列表选择）、"
    "story_mode（viral_drama=单集短剧，serialized=连载长剧）、"
    "style（不超过20字）、duration_seconds（只能是 90/120/150/180）、reason（不超过60字）。"
)


class SuggestionRequest(Contract):
    idea: str = Field(min_length=1, max_length=2000)
    genre: str = Field(default="", max_length=80)
    story_mode: Literal["viral_drama", "serialized"] | None = None
    style: str = Field(default="", max_length=80)
    target_duration_seconds: int | None = Field(default=None, ge=60, le=600)
    character_names: list[str] = Field(default_factory=list, max_length=6)


def model_from_environment():
    base_url = os.environ.get("MY_LEGEND_SUGGEST_MODEL_BASE_URL")
    model_id = os.environ.get("MY_LEGEND_SUGGEST_MODEL_ID")
    key = os.environ.get("MY_LEGEND_SUGGEST_MODEL_KEY")
    if not (base_url and model_id and key):
        raise ProductionError("SUGGESTION_MODEL_NOT_CONFIGURED")
    from .visual_model import VisualModel
    return VisualModel(base_url, key, model_id, max_tokens=800, read_timeout=30, error_prefix="SUGGESTION_MODEL")


def _json_object(text):
    text = (text or "").strip()
    if text.startswith("```"):
        text = text.strip("`").strip()
        if text[:4].lower() == "json":
            text = text[4:].strip()
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end <= start:
        raise ValueError("no object")
    value = json.loads(text[start:end + 1])
    if not isinstance(value, dict):
        raise ValueError("not an object")
    return value


def _text(value, limit, fallback=""):
    if not isinstance(value, str):
        return fallback
    return value.strip()[:limit] or fallback


def _enum(value, options, fallback):
    return value if value in options else fallback


def _duration(value, fallback):
    try:
        number = int(value)
    except (TypeError, ValueError):
        return fallback
    return number if number in DURATIONS else fallback


def suggest(body, model):
    """Return one normalized suggestion; any provider problem becomes a public code."""
    try:
        payload = {
            "idea": body.idea,
            "genres": GENRES,
            "modes": {"viral_drama": "单集短剧", "serialized": "连载长剧"},
            "durations": DURATIONS,
            "current": {"genre": body.genre, "story_mode": body.story_mode,
                        "style": body.style, "duration_seconds": body.target_duration_seconds},
            "characters": [name[:40] for name in body.character_names],
        }
        schema = {"title": "string", "genre": "one of genres", "story_mode": "one of modes",
                  "style": "string", "duration_seconds": "one of durations", "reason": "string"}
        result = model.complete(SYSTEM, payload, schema, 30)
        try:
            value = _json_object(result.get("content"))
        except (ValueError, json.JSONDecodeError):
            raise ProductionError("SUGGESTION_INVALID") from None
        fallback_genre = body.genre if body.genre in GENRES else DEFAULT_GENRE
        return {
            "title": _text(value.get("title"), 20),
            "genre": _enum(_text(value.get("genre"), 80), GENRES, fallback_genre),
            "story_mode": _enum(_text(value.get("story_mode"), 20), MODES, body.story_mode or "viral_drama"),
            "style": _text(value.get("style"), 20, body.style),
            "target_duration_seconds": _duration(value.get("duration_seconds"),
                                                 body.target_duration_seconds if body.target_duration_seconds in DURATIONS else DEFAULT_DURATION),
            "reason": _text(value.get("reason"), 60, "已根据灵感选择题材与节奏。"),
            "model": {"requested": result.get("requested_model"), "returned": result.get("returned_model"),
                      "finish_reason": result.get("finish_reason")},
        }
    finally:
        close = getattr(model, "close", None)
        if close:
            close()
