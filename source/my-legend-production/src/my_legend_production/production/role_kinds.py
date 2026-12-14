"""Derive lead / support / offstage from the delivery, without an explicit field yet."""

LEAD_LIMIT = 2


def classify_roles(role_ids, visual_ids, voice_only_ids, dialogue_counts, lead_limit=LEAD_LIMIT):
    """Return role_kind per role id.

    - offstage: voice-only, or no visual actor bound for the stage;
    - lead: visual role with the most dialogue (first lead_limit roles);
    - support: remaining visual roles.
    """
    visual_ids, voice_only_ids = set(visual_ids), set(voice_only_ids)
    visual = [role for role in role_ids if role in visual_ids]
    ranked = sorted(visual, key=lambda role: (-dialogue_counts.get(role, 0), role_ids.index(role)))
    leads = set(ranked[:lead_limit])
    return {
        role: ("offstage" if role in voice_only_ids or role not in visual_ids
               else "lead" if role in leads else "support")
        for role in role_ids
    }
