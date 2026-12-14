"""Lead / support / offstage derivation from cast and dialogue counts."""
from my_legend_production.production.role_kinds import classify_roles


def test_top_two_visual_roles_are_leads_and_voice_only_is_offstage():
    kinds = classify_roles(["a", "b", "c", "d"], {"a", "b", "c"}, {"d"},
                           {"a": 5, "b": 5, "c": 1, "d": 8})
    assert kinds == {"a": "lead", "b": "lead", "c": "support", "d": "offstage"}


def test_visual_role_without_dialogue_can_be_support():
    kinds = classify_roles(["a", "b", "c"], {"a", "b", "c"}, set(), {"a": 5, "b": 4})
    assert kinds["a"] == "lead"
    assert kinds["b"] == "lead"
    assert kinds["c"] == "support"


def test_role_without_a_visual_actor_is_offstage_even_with_more_lines():
    kinds = classify_roles(["a", "x"], {"a"}, set(), {"a": 2, "x": 9})
    assert kinds["x"] == "offstage"
    assert kinds["a"] == "lead"


def test_ties_follow_cast_order():
    kinds = classify_roles(["b", "a"], {"a", "b"}, set(), {"a": 4, "b": 4})
    assert kinds["b"] == "lead" and kinds["a"] == "lead"
    kinds = classify_roles(["b", "a", "c"], {"a", "b", "c"}, set(), {"a": 4, "b": 4, "c": 4})
    assert kinds["b"] == "lead" and kinds["a"] == "lead" and kinds["c"] == "support"
