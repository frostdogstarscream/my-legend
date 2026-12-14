"""Interactive episode graph: owner scope, ordering and fixed traits."""
import pytest

from my_legend_production.production.interactive import InteractiveService
from my_legend_production.production.repository import ProductionError
from test_production_queue import env  # noqa: F401  (pytest fixture)


def seed(repo):
    with repo.transaction() as db:
        db.execute("INSERT INTO interactive_series(id,owner_id,work_id,title) VALUES('s1','alice','w1','演示剧')")
        db.execute("INSERT INTO interactive_episodes(id,series_id,flow_id,episode_no,title) VALUES('e1','s1','flow-1',1,'第一集')")
        db.execute("INSERT INTO interactive_choices(id,episode_id,at_frame,prompt,sort_order) VALUES('c2','e1',900,'第二问',1)")
        db.execute("INSERT INTO interactive_choices(id,episode_id,at_frame,prompt,sort_order) VALUES('c1','e1',300,'第一问',0)")
        db.execute("""INSERT INTO interactive_branches(id,choice_id,label,target_frame,ending,sort_order)
                      VALUES('b2','c1','结局',1200,true,1)""")
        db.execute("""INSERT INTO interactive_branches(id,choice_id,label,target_frame,ending,sort_order)
                      VALUES('b1','c1','继续',300,false,0)""")
        db.execute("""INSERT INTO interactive_traits(id,series_id,character_id,name,power,tags)
                      VALUES('t1','s1','role-a','林岚',60,'["演示数据"]')""")


def test_graph_is_ordered_and_scoped(env):
    repo, _ = env
    seed(repo)
    data = InteractiveService(repo).episode("flow-1", "alice")
    assert data["episode"]["title"] == "第一集"
    assert [c["id"] for c in data["choices"]] == ["c1", "c2"]
    assert [o["id"] for o in data["choices"][0]["options"]] == ["b1", "b2"]
    assert data["choices"][0]["options"][1]["ending"] is True
    assert data["traits"][0]["power"] == 60
    assert data["traits"][0]["tags"] == ["演示数据"]


def test_other_owner_and_missing_flow_are_not_found(env):
    repo, _ = env
    seed(repo)
    service = InteractiveService(repo)
    for flow_id, owner in (("flow-1", "bob"), ("missing", "alice")):
        with pytest.raises(ProductionError) as caught:
            service.episode(flow_id, owner)
        assert caught.value.code == "INTERACTIVE_NOT_FOUND"
