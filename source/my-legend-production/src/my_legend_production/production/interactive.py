"""Read-only interactive episode graph. Playback only; it never creates work."""
from fastapi import Request

from .repository import ProductionError


class InteractiveService:
    def __init__(self, repository):
        self.repo = repository

    def episode(self, flow_id, owner):
        with self.repo.transaction() as db:
            episode = db.execute(
                """SELECT e.id,e.series_id,e.flow_id,e.episode_no,e.title,s.title AS series_title
                   FROM interactive_episodes e JOIN interactive_series s ON s.id=e.series_id
                   WHERE e.flow_id=%s AND s.owner_id=%s""", (flow_id, owner)).fetchone()
            if not episode:
                raise ProductionError("INTERACTIVE_NOT_FOUND")
            choices = db.execute(
                """SELECT id,at_frame,prompt,sort_order FROM interactive_choices
                   WHERE episode_id=%s ORDER BY at_frame,sort_order""", (episode["id"],)).fetchall()
            options = db.execute(
                """SELECT id,choice_id,label,target_flow_id,target_frame,ending,sort_order
                   FROM interactive_branches WHERE choice_id=ANY(%s) ORDER BY sort_order""",
                ([c["id"] for c in choices],)).fetchall() if choices else []
            traits = db.execute(
                """SELECT character_id,name,power,tags FROM interactive_traits
                   WHERE series_id=%s ORDER BY power DESC,name""", (episode["series_id"],)).fetchall()
            by_choice = {}
            for option in options:
                by_choice.setdefault(option["choice_id"], []).append({
                    "id": option["id"], "label": option["label"],
                    "target_flow_id": option["target_flow_id"], "target_frame": option["target_frame"],
                    "ending": option["ending"]})
            return {
                "episode": {"id": episode["id"], "flow_id": episode["flow_id"], "episode_no": episode["episode_no"],
                            "title": episode["title"], "series_title": episode["series_title"]},
                "choices": [{"id": c["id"], "at_frame": c["at_frame"], "prompt": c["prompt"],
                             "options": by_choice.get(c["id"], [])} for c in choices],
                "traits": [{"character_id": t["character_id"], "name": t["name"], "power": t["power"],
                            "tags": t["tags"]} for t in traits],
            }


def register_interactive_routes(router, repository, owner, translate):
    service = InteractiveService(repository)

    @router.get("/interactive/episodes/{flow_id}")
    def episode(flow_id: str, request: Request):
        return translate(lambda: service.episode(flow_id, owner(request)))
