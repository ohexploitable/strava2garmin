"""
Bundles everything sync.py needs between runs into one JSON file, so a
stateless machine (e.g. a scheduled cloud run) can restore it, run the sync,
and save it back.

  python state.py unpack s2g_state.json   # state file -> .env + token files
  python state.py pack   s2g_state.json   # .env + token files -> state file
"""

import json
import sys
from pathlib import Path

ENV_FILE = Path(".env")
STRAVA_TOKEN_FILE = Path(".strava_token.json")
GARMIN_TOKEN_FILE = Path(".garmin_tokens") / "garmin_tokens.json"
ENV_KEYS = ["STRAVA_CLIENT_ID", "STRAVA_CLIENT_SECRET", "GARMIN_EMAIL", "GARMIN_PASSWORD"]


def read_env():
    env = {}
    for line in ENV_FILE.read_text().splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            env[k.strip()] = v.strip()
    return {k: env[k] for k in ENV_KEYS if k in env}


def pack(path):
    state = {"env": read_env()}
    if STRAVA_TOKEN_FILE.exists():
        token = json.loads(STRAVA_TOKEN_FILE.read_text())
        token.pop("athlete", None)
        state["strava_token"] = token
    if GARMIN_TOKEN_FILE.exists():
        state["garmin_tokens"] = json.loads(GARMIN_TOKEN_FILE.read_text())
    Path(path).write_text(json.dumps(state, indent=1))
    Path(path).chmod(0o600)


def unpack(path):
    state = json.loads(Path(path).read_text())
    missing = [k for k in ENV_KEYS if not state.get("env", {}).get(k)]
    if missing:
        sys.exit(f"State file is missing: {', '.join(missing)}")
    ENV_FILE.write_text("".join(f"{k}={state['env'][k]}\n" for k in ENV_KEYS))
    ENV_FILE.chmod(0o600)
    if state.get("strava_token"):
        STRAVA_TOKEN_FILE.write_text(json.dumps(state["strava_token"]))
        STRAVA_TOKEN_FILE.chmod(0o600)
    if state.get("garmin_tokens"):
        GARMIN_TOKEN_FILE.parent.mkdir(mode=0o700, exist_ok=True)
        GARMIN_TOKEN_FILE.write_text(json.dumps(state["garmin_tokens"]))
        GARMIN_TOKEN_FILE.chmod(0o600)


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] not in ("pack", "unpack"):
        sys.exit(__doc__)
    {"pack": pack, "unpack": unpack}[sys.argv[1]](sys.argv[2])
