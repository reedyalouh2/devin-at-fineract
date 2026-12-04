"""Load config.toml (or config.example.toml for dry runs) and the ids sync_primitives.py saved."""

import json
import pathlib
import tomllib

ROOT = pathlib.Path(__file__).resolve().parents[1]
IDS_FILE = ROOT / "devin" / "ids.json"
BACKLOG_ARM = "reproduce"  # the backlog check: it fixes nothing, so backlog_report.py reports it, not score.py


def load(path=None):
    candidates = [pathlib.Path(path)] if path else [ROOT / "config.toml", ROOT / "config.example.toml"]
    for candidate in candidates:
        if candidate.exists():
            with candidate.open("rb") as f:
                config = tomllib.load(f)
            config["_path"] = str(candidate)
            return config
    raise FileNotFoundError(f"No config found at {', '.join(map(str, candidates))}")


def load_ids(path=IDS_FILE):
    path = pathlib.Path(path)
    return json.loads(path.read_text()) if path.exists() else {"knowledge": {}}


def save_ids(ids, path=IDS_FILE):
    pathlib.Path(path).write_text(json.dumps(ids, indent=2, sort_keys=True) + "\n")
