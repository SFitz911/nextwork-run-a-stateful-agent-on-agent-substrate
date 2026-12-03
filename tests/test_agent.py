import os, sys, sqlite3, pytest
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
import agent

def test_resume_matches_clean_run(tmp_path):
    clean, how = agent.run(str(tmp_path / "a.db"), "s")
    assert how == "fresh" and clean["todos"] == ["add test for expired token", "cache results", "docs"]
    p = str(tmp_path / "b.db")
    for n in range(4):
        with pytest.raises(agent.Crash): agent.run(p, "s", crash_after=1)   # one step per process, then a crash
    st, how = agent.run(p, "s")
    assert st == clean
    names = [r[0] for r in sqlite3.connect(p).execute("select name from events where name != 'resume'")]
    assert names == agent.STEPS   # every step ran exactly once despite four crashes

def test_done_session_is_not_rerun_and_memory_persists(tmp_path):
    p = str(tmp_path / "c.db"); agent.run(p, "s"); st, how = agent.run(p, "s")
    assert how == "already done"
    agent.run(p, "other")
    assert sqlite3.connect(p).execute("select value from memory where key='runs'").fetchone()[0] == "2"
