"""A stateful agent: every step is checkpointed in SQLite so a crashed or restarted process resumes where it stopped.
Usage: python agent.py <db> <session> [--crash-after N]"""
import json, sqlite3, sys, time, hashlib

STEPS = ["fetch_notes", "count_words", "find_todos", "summarise", "write_report"]
NOTES = {"mon.txt": "Fixed login bug. TODO: add test for expired token.", "tue.txt": "Paired on search. TODO: cache results. TODO: docs.",
         "wed.txt": "Shipped search cache. Reviewed two PRs."}

class Crash(Exception): pass

def db(path):
    c = sqlite3.connect(path)
    c.executescript("""create table if not exists sessions(id text primary key, state text, step int, status text, updated real);
                       create table if not exists events(session text, step int, name text, ts real, detail text);
                       create table if not exists memory(key text primary key, value text);""")
    return c

def do(name, st):
    if name == "fetch_notes": st["notes"] = NOTES
    elif name == "count_words": st["words"] = sum(len(t.split()) for t in st["notes"].values())
    elif name == "find_todos": st["todos"] = [t.split("TODO:")[1].strip(" .") for v in st["notes"].values() for t in v.split(". ") if "TODO:" in t]
    elif name == "summarise": st["summary"] = f"{len(st['notes'])} days, {st['words']} words, {len(st['todos'])} open TODOs"
    elif name == "write_report": st["report"] = st["summary"] + "\n- " + "\n- ".join(st["todos"])
    return st

def run(path, session, crash_after=None):
    c = db(path); row = c.execute("select state, step, status from sessions where id=?", (session,)).fetchone()
    if row and row[2] == "done": return json.loads(row[0]), "already done"
    st, step = (json.loads(row[0]), row[1]) if row else ({}, 0)
    resumed = bool(row)
    if resumed: c.execute("insert into events values(?,?,?,?,?)", (session, step, "resume", time.time(), f"from step {step}"))
    runs = int((c.execute("select value from memory where key='runs'").fetchone() or ["0"])[0])
    c.execute("insert or replace into memory values('runs', ?)", (str(runs + 1),)); c.commit()
    done_now = 0
    while step < len(STEPS):
        if crash_after is not None and done_now == crash_after: raise Crash(f"simulated crash before {STEPS[step]}")
        st = do(STEPS[step], st); step += 1; done_now += 1
        with c:  # step result and checkpoint commit together, so a step is never half-recorded
            c.execute("insert or replace into sessions values(?,?,?,?,?)", (session, json.dumps(st), step, "running", time.time()))
            c.execute("insert into events values(?,?,?,?,?)", (session, step, STEPS[step - 1], time.time(), hashlib.sha1(json.dumps(st, sort_keys=True).encode()).hexdigest()[:8]))
    with c: c.execute("update sessions set status='done' where id=?", (session,))
    return st, "resumed" if resumed else "fresh"

if __name__ == "__main__":
    a = sys.argv; crash = int(a[a.index("--crash-after") + 1]) if "--crash-after" in a else None
    try: st, how = run(a[1], a[2], crash); print(how, "->", st["summary"])
    except Crash as e: print("CRASH:", e); sys.exit(3)
