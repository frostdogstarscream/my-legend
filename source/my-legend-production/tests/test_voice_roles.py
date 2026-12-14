"""Voice selection must not collapse every character onto one voice."""
from my_legend_production.production.audio import FEMALE_VOICES, MALE_VOICES, select_voices
from my_legend_production.production.contracts import VoicePolicy


def delivery(roles, narrator="narrator"):
    utterances = [{"kind": "dialogue", "speaker_role_id": role} for role in roles]
    utterances.append({"kind": "narration", "narrator_id": narrator})
    return {"episodes": [{"episode_id": "ep1", "scenes": [{"scene_id": "sc1", "utterances": utterances}]}]}


def test_v2_gives_different_characters_different_voices():
    source = delivery(["wardrobe-gufeng-58-night-female", "wardrobe-gufeng-58-baseline-female",
                       "wardrobe-gufeng-58-baseline-male"])
    voices = select_voices(source, VoicePolicy())
    first, second, male = (voices["wardrobe-gufeng-58-night-female"],
                           voices["wardrobe-gufeng-58-baseline-female"],
                           voices["wardrobe-gufeng-58-baseline-male"])
    assert first != second
    assert first in FEMALE_VOICES and second in FEMALE_VOICES
    assert male in MALE_VOICES
    assert voices["narrator"] == "longsanshu_v3.1"


def test_selection_is_stable_for_the_same_cast():
    source = delivery(["role-b", "role-a"])
    assert select_voices(source, VoicePolicy()) == select_voices(source, VoicePolicy())


def test_pool_is_reused_only_after_exhaustion():
    females = [f"wardrobe-gufeng-{index}-female" for index in range(len(FEMALE_VOICES) + 2)]
    voices = select_voices(delivery(females), VoicePolicy())
    assigned = [voices[role] for role in females]
    assert set(assigned[:len(FEMALE_VOICES)]) == set(FEMALE_VOICES)
    assert set(assigned[len(FEMALE_VOICES):]) <= set(FEMALE_VOICES)


def test_v1_keeps_legacy_collapse_for_stored_requests():
    source = delivery(["wardrobe-gufeng-58-night-female", "wardrobe-gufeng-58-baseline-female"])
    voices = select_voices(source, VoicePolicy(policy_version="stable-role/1"))
    assert voices["wardrobe-gufeng-58-night-female"] == "longwan_v3.1"
    assert voices["wardrobe-gufeng-58-baseline-female"] == "longwan_v3.1"
