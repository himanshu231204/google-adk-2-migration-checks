#!/usr/bin/env bash
# Runs every check on both ADK versions. Needs v1/ and v2/ (see README.md).
set -euo pipefail
cd "$(dirname "$0")"
export TZ=Asia/Kolkata  # any time zone ahead of UTC shows the ordering problem

echo "== Agent overrides and direct event appends"
v1/bin/python check_agents.py
v2/bin/python check_agents.py

echo "== Retries (2.x only)"
v2/bin/python check_retry.py

echo "== Session history after an upgrade"
rm -f sessions.db
v1/bin/python check_sessions.py
v2/bin/python check_sessions.py
v2/bin/python check_sessions.py

echo "== Same database after fix.sql"
v2/bin/python -c "import sqlite3; db = sqlite3.connect('sessions.db'); db.executescript(open('fix.sql').read()); db.close()"
v2/bin/python check_sessions.py
