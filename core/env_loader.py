"""Tiny .env loader — stdlib only, no python-dotenv dependency.

Goal: let the operator keep every secret in ONE local file (.env at the project
root, gitignored) and have all scripts + the Streamlit app read it
automatically. On Streamlit Cloud / Render you still use their Secrets/Env UI
(they don't read your local .env), so:

  - REAL environment variables ALWAYS win over .env values (override=False).
    This means a value set in Render's dashboard is never clobbered by a stale
    .env, and the same code works in both places.

Format: standard KEY=VALUE lines. Supports:
  - blank lines and `# comments`
  - optional surrounding single/double quotes on the value
  - `export KEY=VALUE` (the `export ` prefix is ignored)
  - values containing `=` (only the first `=` splits)
"""

from __future__ import annotations

import os
from pathlib import Path

_LOADED = False


def find_env_file(start: Path | None = None) -> Path | None:
    """Walk up from `start` (or this file) looking for a .env at a project root."""
    here = (start or Path(__file__).resolve().parent)
    for parent in [here, *here.parents]:
        candidate = parent / ".env"
        if candidate.is_file():
            return candidate
    return None


def parse_env(text: str) -> dict[str, str]:
    """Parse .env text into a dict. Tolerant of comments, blanks, quotes, export."""
    out: dict[str, str] = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.lower().startswith("export "):
            line = line[len("export "):].lstrip()
        if "=" not in line:
            continue
        key, _, value = line.partition("=")
        key = key.strip()
        if not key:
            continue
        value = value.strip()
        # strip a single matching pair of surrounding quotes
        if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
            value = value[1:-1]
        out[key] = value
    return out


def load_dotenv(
    path: str | Path | None = None,
    *,
    override: bool = False,
    force: bool = False,
) -> dict[str, str]:
    """Load .env into os.environ. Idempotent (runs once unless force=True).

    Args:
        path: explicit .env path; otherwise auto-discovered up the tree.
        override: if True, .env values overwrite existing env vars. Default
            False so real platform env (Render/Cloud) always wins.
        force: re-run even if already loaded this process (used by tests).

    Returns the dict of values found in the .env (whether or not applied).
    """
    global _LOADED
    if _LOADED and not force:
        return {}

    p = Path(path) if path else find_env_file()
    values: dict[str, str] = {}
    if p and p.is_file():
        values = parse_env(p.read_text(encoding="utf-8"))
        for k, v in values.items():
            if override or k not in os.environ:
                os.environ[k] = v
    _LOADED = True
    return values
