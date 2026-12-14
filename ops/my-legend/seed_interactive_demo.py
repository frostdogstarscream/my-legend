"""Seed the hand-authored interactive demo (no model or media calls).

Reuses one existing H5 delivery and maps choice points onto timestamps that
already exist in its timeline. The demo proves the model and player; real
branches arrive with D1.
"""
import argparse
import os
import uuid

import httpx
import psycopg
from psycopg.types.json import Jsonb

API = "http://127.0.0.1:8895"


def api_token():
    response = httpx.post(API + "/api/v1/auth/local", json={}, timeout=10)
    response.raise_for_status()
    return response.json()["data"]["accessToken"]


def api(path, token):
    response = httpx.get(API + path, headers={"Authorization": "Bearer " + token}, timeout=30)
    response.raise_for_status()
    return response.json()["data"]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--flow", default="42bd3ec3-08e0-42e1-bb80-ec5af83fedae")
    parser.add_argument("--owner", default="local-developer")
    parser.add_argument("--title", default="竹桥借灯 · 互动演示")
    args = parser.parse_args()

    token = api_token()
    dsn = os.environ["MY_LEGEND_PRODUCTION_DSN"]
    flow = api(f"/api/v1/production-flows/{args.flow}", token)
    stage_id = flow.get("stage_job_id")
    if not stage_id:
        raise SystemExit("flow has no H5 delivery")
    performance = api(f"/api/v1/production-jobs/{stage_id}/h5-performance", token)
    total = int(performance["manifest"]["total_frames"])
    roles = performance["preview"].get("roles") or []

    first = int(total * .35)
    second = int(total * .65)
    ending_a, ending_b, ending_c = int(total * .82), int(total * .93), int(total * .98)

    series_id, episode_id = "demo-" + uuid.uuid4().hex, "demo-" + uuid.uuid4().hex
    choice_one, choice_two = "demo-" + uuid.uuid4().hex, "demo-" + uuid.uuid4().hex

    with psycopg.connect(dsn) as db:
        db.execute("SET LOCAL search_path TO my_legend_production, pg_catalog")
        db.execute("DELETE FROM interactive_series WHERE owner_id=%s AND work_id=%s AND title=%s",
                   (args.owner, flow["work_id"], args.title))
        db.execute("INSERT INTO interactive_series(id,owner_id,work_id,title) VALUES(%s,%s,%s,%s)",
                   (series_id, args.owner, flow["work_id"], args.title))
        db.execute("INSERT INTO interactive_episodes(id,series_id,flow_id,episode_no,title) VALUES(%s,%s,%s,%s,%s)",
                   (episode_id, series_id, args.flow, 1, flow["title"]))
        db.execute("INSERT INTO interactive_choices(id,episode_id,at_frame,prompt,sort_order) VALUES(%s,%s,%s,%s,%s)",
                   (choice_one, episode_id, first, "故事走到岔路口，你想怎么继续？", 0))
        db.execute("INSERT INTO interactive_choices(id,episode_id,at_frame,prompt,sort_order) VALUES(%s,%s,%s,%s,%s)",
                   (choice_two, episode_id, second, "这盏灯，要留下还是带走？", 1))

        branches = [
            (choice_one, "继续听下去", None, first, False, 0),
            (choice_one, "直接看结局一", None, ending_a, True, 1),
            (choice_one, "跳到结尾", None, ending_b, True, 2),
            (choice_two, "把灯留下", None, ending_b, True, 0),
            (choice_two, "带着灯离开", None, ending_c, True, 1),
        ]
        for choice_id, label, target_flow, target_frame, ending, order in branches:
            db.execute("""INSERT INTO interactive_branches(id,choice_id,label,target_flow_id,target_frame,ending,sort_order)
                          VALUES(%s,%s,%s,%s,%s,%s,%s)""",
                       ("demo-" + uuid.uuid4().hex, choice_id, label, target_flow, target_frame, ending, order))

        # Fixed demo traits: values never change with the story.
        for index, role in enumerate(roles[:3]):
            db.execute("""INSERT INTO interactive_traits(id,series_id,character_id,name,power,tags)
                          VALUES(%s,%s,%s,%s,%s,%s)""",
                       ("demo-" + uuid.uuid4().hex, series_id, role["role_id"], role["name"],
                        60 - index * 10, Jsonb(["演示数据", "固定属性"])))

    print(f"seeded series={series_id} episode={episode_id} flow={args.flow} frames={total}")
    print(f"choices at {first} ({first/48000:.1f}s) and {second} ({second/48000:.1f}s)")
    print(f"endings at {ending_a/48000:.1f}s / {ending_b/48000:.1f}s / {ending_c/48000:.1f}s")
    print("Open the flow's play page; the player reads /api/v1/interactive/episodes/<flow_id>.")


if __name__ == "__main__":
    main()
