#!/usr/bin/env bash
# ---------------------------------------------------------------------------
# DeepTrace — single-command launcher (backend + frontend)
# Honeyshell Technology Solutions Pvt. Ltd.
#
# Usage:   ./start.sh
# Stop:    Ctrl+C  (both services are terminated together)
#
# What it does, in order:
#   1. Frees ports 8000 (backend) and 5173 (frontend) from stale processes.
#   2. Puts the existing conda env "deepfake-detection" on PATH (no venv,
#      no new env is created or activated globally).
#   3. Checks PostgreSQL reachability (warns, does not block startup).
#   4. Starts FastAPI/uvicorn in backend/ on port 8000.
#   5. Waits until GET /api/health answers (backend fully ready, DB connected).
#   6. Starts the Vite dev server in frontend/ on port 5173.
#   7. Streams both services' logs, prefixed [backend] / [frontend], until Ctrl+C.
# ---------------------------------------------------------------------------
set -u

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BACKEND_DIR="$ROOT/backend"
FRONTEND_DIR="$ROOT/frontend"
BACKEND_PORT=8000
FRONTEND_PORT=5173
BACKEND_URL="http://127.0.0.1:$BACKEND_PORT"
FRONTEND_URL="http://localhost:$FRONTEND_PORT"
LOG_DIR="$ROOT/logs"
mkdir -p "$LOG_DIR"

BACKEND_PID=""
FRONTEND_PID=""

# ---------- output helpers ---------------------------------------------------
info()  { printf '\033[1;34m[ start ]\033[0m %s\n' "$*"; }
warn()  { printf '\033[1;33m[ warn  ]\033[0m %s\n' "$*"; }
fail()  { printf '\033[1;31m[ error ]\033[0m %s\n' "$*"; }

# ---------- cleanup ----------------------------------------------------------
cleanup() {
    local trapped_signal="${1:-EXIT}"
    if [ "$trapped_signal" != "EXIT" ]; then
        echo
        info "Received $trapped_signal — stopping backend and frontend..."
    else
        info "Shutting down services..."
    fi
    for pid in "$FRONTEND_PID" "$BACKEND_PID"; do
        [ -n "$pid" ] && kill -TERM "$pid" 2>/dev/null
    done
    # Give both process trees a moment to exit, then force-kill leftovers.
    sleep 2
    for pid in "$FRONTEND_PID" "$BACKEND_PID"; do
        [ -n "$pid" ] && kill -KILL "$pid" 2>/dev/null
    done
    # Uvicorn --reload and Vite spawn children; sweep them off our ports.
    for port in "$BACKEND_PORT" "$FRONTEND_PORT"; do
        pids="$(port_pids "$port")"
        if [ -n "$pids" ]; then
            kill -TERM $pids 2>/dev/null
            sleep 1
            pids="$(port_pids "$port")"
            [ -n "$pids" ] && kill -KILL $pids 2>/dev/null
        fi
    done
    info "All services stopped."
    exit 0
}
trap 'cleanup INT'  INT
trap 'cleanup TERM' TERM
trap 'cleanup EXIT' EXIT

# ---------- utilities --------------------------------------------------------
port_pids() {
    # PIDs of LISTEN sockets on the given port; empty when the port is free.
    if command -v lsof >/dev/null 2>&1; then
        lsof -t -iTCP:"$1" -sTCP:LISTEN 2>/dev/null
    elif command -v fuser >/dev/null 2>&1; then
        fuser "$1/tcp" 2>/dev/null | tr -s ' '
    else
        ss -lptn "sport = :$1" 2>/dev/null | grep -oP 'pid=\K[0-9]+' | sort -u
    fi
}

free_port() {
    local port="$1" name="$2" pids
    pids="$(port_pids "$port")"
    if [ -n "$pids" ]; then
        warn "Port $port ($name) is already in use by PID(s): $pids — terminating them to avoid conflicts."
        kill -TERM $pids 2>/dev/null
        sleep 2
        pids="$(port_pids "$port")"
        [ -n "$pids" ] && kill -KILL $pids 2>/dev/null
    fi
}

wait_for_http() {
    # $1 = URL, $2 = max seconds, $3 = log file to tail on failure
    local url="$1" max="$2" log="$3" waited=0
    while [ "$waited" -lt "$max" ]; do
        if curl -sf -m 3 -o /dev/null "$url"; then
            return 0
        fi
        sleep 2
        waited=$((waited + 2))
        if [ $((waited % 10)) -eq 0 ]; then
            info "Still waiting for $url ($waited s elapsed)..."
        fi
    done
    echo
    fail "$url did not become ready within ${max}s. Last backend log lines:"
    echo "----- $log (tail) -----"
    tail -n 40 "$log" 2>/dev/null || true
    echo "------------------------"
    return 1
}

# ---------- 0. sanity checks --------------------------------------------------
cd "$ROOT"

if [ ! -d "$BACKEND_DIR/app" ]; then
    fail "Backend not found at $BACKEND_DIR — run this script from the repository root."
    exit 1
fi
if [ ! -f "$FRONTEND_DIR/package.json" ]; then
    fail "Frontend package.json not found at $FRONTEND_DIR."
    exit 1
fi
if [ ! -d "$FRONTEND_DIR/node_modules" ]; then
    info "node_modules missing — installing frontend dependencies (one-time)..."
    (cd "$FRONTEND_DIR" && npm install --no-audit --no-fund) || {
        fail "npm install failed — check your Node.js setup."; exit 1; }
fi

# ---------- 1. conda environment (existing env only; no venv, no creation) ----
CONDA_BASE="${CONDA_BASE:-$HOME/miniconda3}"
ENV_BIN="$CONDA_BASE/envs/deepfake-detection/bin"
if [ -x "$ENV_BIN/python" ]; then
    export PATH="$ENV_BIN:$PATH"
    info "Using existing conda environment 'deepfake-detection' ($ENV_BIN)."
else
    if command -v conda >/dev/null 2>&1; then
        CONDA_BASE="$(conda info --base)"
        ENV_BIN="$CONDA_BASE/envs/deepfake-detection/bin"
        if [ -x "$ENV_BIN/python" ]; then
            export PATH="$ENV_BIN:$PATH"
            info "Using existing conda environment 'deepfake-detection' ($ENV_BIN)."
        fi
    fi
fi
if [ -x "$ENV_BIN/python" ]; then
    :
else
    fail "Conda environment 'deepfake-detection' not found under $CONDA_BASE.
Create it first with:  conda env create -f environment.yml"
    exit 1
fi
PY="$ENV_BIN/python"

# ---------- 2. ports ----------------------------------------------------------
free_port "$BACKEND_PORT" "backend/uvicorn"
free_port "$FRONTEND_PORT" "frontend/vite"

# ---------- 3. PostgreSQL check ------------------------------------------------
if command -v pg_isready >/dev/null 2>&1 && pg_isready -q 2>/dev/null; then
    info "PostgreSQL is reachable on port 5432."
else
    warn "PostgreSQL did not answer pg_isready. The backend will retry connecting;
          if it cannot connect, analyses and login will fail. Verify your .env DATABASE_URL."
fi

# ---------- 4. backend ----------------------------------------------------------
info "Starting backend (FastAPI/uvicorn) on port $BACKEND_PORT..."
(
    cd "$BACKEND_DIR"
    exec "$PY" -m uvicorn app.main:app --host 127.0.0.1 --port "$BACKEND_PORT"
) > "$LOG_DIR/backend.log" 2>&1 &
BACKEND_PID=$!

# ---------- 5. wait for backend readiness --------------------------------------
info "Waiting for backend health endpoint $BACKEND_URL/api/health ..."
if ! wait_for_http "$BACKEND_URL/api/health" 120 "$LOG_DIR/backend.log"; then
    fail "Backend failed to start. Full log: $LOG_DIR/backend.log"
    exit 1
fi
info "Backend is ready: $BACKEND_URL  (API docs: $BACKEND_URL/api/docs)"

# ---------- 6. frontend -------------------------------------------------------
info "Starting frontend (Vite dev server) on port $FRONTEND_PORT..."
(
    cd "$FRONTEND_DIR"
    exec npm run dev
) > "$LOG_DIR/frontend.log" 2>&1 &
FRONTEND_PID=$!

if ! wait_for_http "$FRONTEND_URL" 90 "$LOG_DIR/frontend.log"; then
    fail "Frontend failed to start. Full log: $LOG_DIR/frontend.log"
    exit 1
fi

# ---------- 7. run until Ctrl+C -------------------------------------------------
echo
echo "  ------------------------------------------------------------------"
info " DeepTrace is running."
info "   Frontend UI : $FRONTEND_URL"
info "   Backend API : $BACKEND_URL"
info "   API docs    : $BACKEND_URL/api/docs"
info "   Logs        : $LOG_DIR/backend.log , $LOG_DIR/frontend.log"
info " Press Ctrl+C here to stop BOTH services."
echo "  ------------------------------------------------------------------"
echo

# Stream both logs with prefixes until interrupted, restarting neither.
tail -n 0 -f "$LOG_DIR/backend.log" 2>/dev/null | sed -u 's/^/[backend]  /' &
TAIL_B=$!
tail -n 0 -f "$LOG_DIR/frontend.log" 2>/dev/null | sed -u 's/^/[frontend] /' &
TAIL_F=$!

DIED=""
while [ -z "$DIED" ]; do
    sleep 2
    if ! kill -0 "$BACKEND_PID" 2>/dev/null; then DIED="backend"; fi
    if [ -z "$DIED" ] && ! kill -0 "$FRONTEND_PID" 2>/dev/null; then DIED="frontend"; fi
done

kill -TERM "$TAIL_B" "$TAIL_F" 2>/dev/null
echo
if [ "$DIED" = "backend" ]; then
    fail "The backend exited unexpectedly. Last log lines:"
    tail -n 40 "$LOG_DIR/backend.log" || true
else
    fail "The frontend exited unexpectedly. Last log lines:"
    tail -n 40 "$LOG_DIR/frontend.log" || true
fi
exit 1
