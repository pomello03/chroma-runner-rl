#!/usr/bin/env bash
set -euo pipefail

# Risolve la directory del progetto in un percorso assoluto: il comando resta
# valido anche quando viene lanciato da una directory diversa.
PROJECT_ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
PYTHON_BIN="${PYTHON_BIN:-python3}"

exec "${PYTHON_BIN}" "${PROJECT_ROOT}/run.py" "$@"
