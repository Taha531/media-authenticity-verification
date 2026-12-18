#!/usr/bin/env bash
# Restart the Media Authenticity backend. Use after a code or .env change.
#
# Why this is not just "pkill; mediaauth-guard.sh": pkill sends SIGTERM and uvicorn
# shuts down gracefully, so the port is STILL bound for a second or two afterwards.
# The guard checks the port, sees LISTEN, and no-ops - leaving the backend down until
# the next */5 cron run. So wait for the port to actually free up first.
set -u
PORT=8077
pkill -f "[u]vicorn app.main:app" || true

for _ in $(seq 1 30); do
  ss -ltn "sport = :$PORT" | grep -q LISTEN || break
  sleep 1
done

"$HOME/mediaauth/mediaauth-guard.sh"

for i in $(seq 1 60); do
  if [ "$(curl -s -o /dev/null -w "%{http_code}" --max-time 4 "http://127.0.0.1:$PORT/api/models")" = "200" ]; then
    echo "backend up after ${i}s on port $PORT"
    exit 0
  fi
  sleep 1
done
echo "FAILED: still not answering after 60s - check ~/mediaauth/backend/logs/server.log" >&2
exit 1
