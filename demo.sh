#!/bin/sh
# Crash mid-run in one process, resume in a new one, then show the event log.
set -e; D=${1:-docs/demo.db}; rm -f "$D"; PY=${PY:-python3}
$PY agent.py "$D" weekly --crash-after 2 || echo "(process exited with $?)"
$PY agent.py "$D" weekly
$PY agent.py "$D" weekly
$PY -c "import sqlite3,sys;c=sqlite3.connect(sys.argv[1]);[print(r) for r in c.execute('select step,name,detail from events')];print('runs', c.execute(\"select value from memory where key='runs'\").fetchone()[0])" "$D"
