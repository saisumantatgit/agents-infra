#!/bin/bash
# Agent-Assure installer — provisions the Python env the grounding engine and the
# PostToolUse capture hook both run under (.venv/bin/python), then points you at
# plugin registration. Claude-Code-first (v1).

set -e

echo "🔎  Agent-Assure Installer"
echo "=========================="
echo ""

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$SCRIPT_DIR"

# 1. Python env — the hook (pure stdlib, needs >=3.11) and the gate (needs
#    syntok + pyyaml) both run under this single .venv/bin/python.
if ! command -v uv >/dev/null 2>&1; then
    echo "ERROR: 'uv' is required but not found."
    echo "Install it, then re-run:  curl -LsSf https://astral.sh/uv/install.sh | sh"
    exit 1
fi

echo "Provisioning virtual environment (.venv) and installing runtime deps..."
# `uv sync` creates and manages .venv itself and installs [project.dependencies]
# (syntok, pyyaml) per the lockfile. Do NOT pre-create the venv with an explicit
# `uv venv --python ...` — that desyncs the interpreter uv resolves for the
# project and leaves `uv run` pointing at a different, empty environment.
# NOTE (2026-08-30, OI-ENV-01): pytest now lives in [dependency-groups] dev,
# which `uv sync` installs BY DEFAULT — so this line provisions pytest for END
# USERS too, not just developers. That is deliberate: the OI-ENV-01 trap was a
# first-time user running the suite and seeing ~46 bogus ModuleNotFoundErrors,
# and a user who can verify their own install is the point. Cost is ~5 pure-
# Python packages. To ship a leaner end-user env instead, change this line to
# `uv sync --no-dev` — that is Sai's call (Escalation #4), see register D-07.
# The fallback pins markdown-it-py + mdurl: ground_check imports markdown_it (R1,
# PR #71). Without them the sanity check below fails loudly on that import.
uv sync >/dev/null 2>&1 || uv pip install syntok pyyaml markdown-it-py==4.3.0 mdurl==0.1.2 >/dev/null 2>&1

# 2. Sanity check — the engine, the hook, and the gate's deps all import.
echo "Verifying the engine, hook, and dependencies import..."
.venv/bin/python -c "import sys; sys.path.insert(0, '.'); \
import syntok.segmenter, yaml; \
from scripts.ground_check import score_report; \
from scripts.capture_core import make_record, assign_and_append; \
print('  engine + hook + deps: OK')"

echo ""
echo "✅ Agent-Assure environment ready:  $SCRIPT_DIR/.venv"
echo ""
echo "Use as a Claude Code plugin:"
echo "  1. Make this directory discoverable as a plugin (claude --plugin-dir $SCRIPT_DIR,"
echo "     add to your plugin marketplace, or copy into your Claude Code plugins path)."
echo "  2. The PostToolUse capture hook (hooks/hooks.json) then records"
echo "     every retrieved source into .assure/evidence-store.jsonl automatically."
echo "  3. After research, run:   /assure-verify <draft-file>"
echo ""
echo "Session scoping (optional, recommended for audit work):"
echo "  The store is append-only and never rotated, so by default the gate"
echo "  scores against every source it has ever captured. To require that the"
echo "  sources came from THIS session, pass --session-id."
echo ""
echo "  Inside Claude Code the current session id is in CLAUDE_CODE_SESSION_ID"
echo "  (the skill and /assure-verify pass it for you). From that session run:"
echo ""
echo "    .venv/bin/python scripts/ground_check.py \\"
echo "        --draft DRAFT.md --store .assure/evidence-store.jsonl --session-id \"\${CLAUDE_CODE_SESSION_ID}\""
echo ""
echo "  If the variable is empty, stop: do not drop the flag. Never take the id"
echo "  from the store's first line - on a reused store that is the OLDEST session."
echo ""
echo "  Without the flag the report says plainly that session scope is NOT"
echo "  asserted. An empty --session-id is REFUSED rather than ignored, so a"
echo "  store whose records carry no session id cannot be scoped - including"
echo "  the shipped demo store."
echo ""
echo "Manual usage (no plugin):"
echo "  .venv/bin/python scripts/ground_check.py \\"
echo "      --draft DRAFT.md --store .assure/evidence-store.jsonl --json"
echo ""
