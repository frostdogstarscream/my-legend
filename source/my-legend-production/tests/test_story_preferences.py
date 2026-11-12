"""Creation preferences must reach the story engine unchanged, one episode per flow."""
from types import SimpleNamespace

from my_legend_production.production.contracts import CreativeSource
from my_legend_production.production.story import plan_body


def plan_for(**overrides):
    source = CreativeSource(title="雨夜", idea="一个人在站台等雨停", genre="悬疑推理", character_ids=["role-a"], **overrides)
    context = SimpleNamespace(request=SimpleNamespace(source=source), stage={"job_id": "job-1", "request_hash": "hash-1"})
    return plan_body(context)["creation_preferences"]


def test_legacy_defaults_stay_general_and_closed():
    preferences = plan_for()
    assert preferences["story_mode"] == "general"
    assert preferences["ending_preference"] == "closed"
    assert preferences["target_episodes"] == 1
    assert "tone_style" not in preferences
    assert preferences["target_duration_sec"] == 120


def test_serialized_mode_is_one_episode_with_a_hook():
    preferences = plan_for(story_mode="serialized")
    assert preferences["story_mode"] == "serialized"
    assert preferences["ending_preference"] == "cliffhanger"
    # A series is built from consecutive flows, never from one long job.
    assert preferences["target_episodes"] == 1


def test_style_maps_to_tone_style_and_is_trimmed():
    preferences = plan_for(style="  冷峻、电影感  ")
    assert preferences["tone_style"] == "冷峻、电影感"


def test_blank_style_leaves_the_engine_default():
    preferences = plan_for(style="   ")
    assert "tone_style" not in preferences


def test_custom_duration_and_auto_duration():
    assert plan_for(target_duration_seconds=90)["target_duration_sec"] == 90
    auto = plan_for(target_duration_seconds=None)
    assert "target_duration_sec" not in auto
    assert auto["duration_mode"] == "auto"
