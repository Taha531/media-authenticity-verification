#!/usr/bin/env bash
# Start the Media Authenticity backend if it is not already listening.
# Run from cron (@reboot and every 5 min); safe to run concurrently.
set -u
ROOT="$HOME/mediaauth/backend"
PORT=8077
PIDFILE="$ROOT/logs/uvicorn.pid"

mkdir -p "$ROOT/logs"
exec 9>"$ROOT/logs/.guard.lock"
flock -n 9 || exit 0                       # another guard is already working

if [ -s "$PIDFILE" ] && kill -0 "$(cat "$PIDFILE")" 2>/dev/null; then
  exit 0                                   # our process is alive
fi
if ss -ltn "sport = :$PORT" | grep -q LISTEN; then
  exit 0                                   # something is already serving the port
fi

cd "$ROOT" || exit 1
setsid nohup .venv/bin/python -m uvicorn app.main:app \
  --host 127.0.0.1 --port "$PORT" >> logs/server.log 2>&1 < /dev/null &
echo $! > "$PIDFILE"
echo "$(date -Is) guard: started uvicorn pid $(cat "$PIDFILE")" >> logs/server.log
