#!/bin/bash
# Test harness for a working setup: connects to the gateway, collects events
# for a bounded time, then exits. Config lives in run.env (git-ignored).
set -u

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
ENV_FILE="${SCRIPT_DIR}/run.env"
[[ -f "${ENV_FILE}" ]] || { echo "missing ${ENV_FILE}"; exit 1; }

# shellcheck disable=SC1090
source "${ENV_FILE}"

ADDRESS="${OWND_ADDRESS:-192.168.101.35}"
MAX_SECONDS="${OWND_MAX_SECONDS:-30}"
LOG_FILE="${SCRIPT_DIR}/run_output.log"

echo "connecting to ${ADDRESS} for up to ${MAX_SECONDS}s ..."
# Use the project venv; system python3 may be too old (e.g. 3.9 lacks PEP 604 unions at runtime).
PYTHON="${PYTHON:-$(dirname "$0")/.venv/bin/python}"

timeout "${MAX_SECONDS}" "$PYTHON" -m OWNd \
    -a "${ADDRESS}" -P "${OWND_PASSWORD}" -v 3 >"${LOG_FILE}" 2>&1
rc=$?
if [[ ${rc} -eq 124 ]]; then
    echo "max runtime reached (expected); output saved to ${LOG_FILE}"
else
    echo "exited with code ${rc}; output saved to ${LOG_FILE}"
fi
exit 0