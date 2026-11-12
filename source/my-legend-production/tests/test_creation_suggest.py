"""AI-assisted creation options: one bounded call, normalized output, public errors."""
import json

import pytest

from my_legend_production.production.creation_suggest import SuggestionRequest, model_from_environment, suggest
from my_legend_production.production.repository import ProductionError


class FakeModel:
    def __init__(self, content):
        self.content = content
        self.closed = False
        self.calls = []

    def complete(self, system, payload, schema, timeout):
        self.calls.append((system, payload, schema, timeout))
        return {"content": self.content, "requested_model": "m1", "returned_model": "m1", "finish_reason": "stop"}

    def close(self):
        self.closed = True


def request(**overrides):
    base = dict(idea="雨夜，两个陌生人在车站等车", genre="悬疑推理", story_mode="serialized",
                style="", target_duration_seconds=120, character_names=["林岚", "周野"])
    base.update(overrides)
    return SuggestionRequest(**base)


def test_valid_suggestion_is_returned_and_model_is_closed():
    model = FakeModel(json.dumps({"title": "雨停之前", "genre": "悬疑推理", "story_mode": "serialized",
                                  "style": "冷峻", "duration_seconds": 150, "reason": "雨夜适合慢节奏悬疑。"},
                                 ensure_ascii=False))
    result = suggest(request(), model)
    assert result["title"] == "雨停之前"
    assert result["style"] == "冷峻"
    assert result["target_duration_seconds"] == 150
    assert result["story_mode"] == "serialized"
    assert result["reason"] == "雨夜适合慢节奏悬疑。"
    assert model.closed is True
    assert model.calls[0][1]["idea"].startswith("雨夜")


def test_fenced_json_is_accepted():
    model = FakeModel('```json\n{"genre": "生活治愈", "duration_seconds": 90}\n```')
    result = suggest(request(), model)
    assert result["genre"] == "生活治愈"
    assert result["target_duration_seconds"] == 90


def test_out_of_range_values_fall_back_to_the_request():
    model = FakeModel(json.dumps({"title": "", "genre": "玄幻", "story_mode": "movie",
                                  "style": "", "duration_seconds": 240, "reason": ""}, ensure_ascii=False))
    result = suggest(request(genre="冒险成长", story_mode="viral_drama", target_duration_seconds=180), model)
    assert result["genre"] == "冒险成长"
    assert result["story_mode"] == "viral_drama"
    assert result["target_duration_seconds"] == 180
    assert result["title"] == ""
    assert result["reason"]


def test_frame_absent_still_falls_back():
    model = FakeModel("{}")
    result = suggest(request(genre="生活治愈", target_duration_seconds=90), model)
    assert result["genre"] == "生活治愈"
    assert result["target_duration_seconds"] == 90


def test_invalid_json_is_a_public_error_and_still_closes():
    model = FakeModel("抱歉，我无法完成")
    with pytest.raises(ProductionError) as caught:
        suggest(request(), model)
    assert caught.value.code == "SUGGESTION_INVALID"
    assert model.closed is True


def test_missing_environment_disables_the_feature(monkeypatch):
    for name in ("MY_LEGEND_SUGGEST_MODEL_BASE_URL", "MY_LEGEND_SUGGEST_MODEL_ID", "MY_LEGEND_SUGGEST_MODEL_KEY"):
        monkeypatch.delenv(name, raising=False)
    with pytest.raises(ProductionError) as caught:
        model_from_environment()
    assert caught.value.code == "SUGGESTION_MODEL_NOT_CONFIGURED"
