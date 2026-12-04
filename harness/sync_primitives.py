"""Upload the Knowledge entries in devin/knowledge to Devin, and remember their ids.

    python3 harness/sync_primitives.py            # show the plan; changes nothing
    python3 harness/sync_primitives.py --apply    # create or update entries, save ids to devin/ids.json

Each file is Markdown with a small header:

    ---
    name: ...
    trigger_description: when Devin should recall this
    status: ready            # or draft; drafts are never uploaded
    pinned_repo: owner/repo  # optional
    ---

Entries are matched to Devin's by name, so running this twice updates rather than duplicates.
Skills need no upload: Devin reads .agents/skills from the repositories on its machine.
"""

import argparse
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import config as cfg  # noqa: E402
from devin_client import DevinClient  # noqa: E402
from fake_devin import FakeDevin  # noqa: E402

KNOWLEDGE_DIR = cfg.ROOT / "devin" / "knowledge"
REQUIRED = ("name", "trigger_description", "status")


def parse_entry(text, source="<text>"):
    if not text.startswith("---\n"):
        raise ValueError(f"{source}: must start with a '---' header")
    header, _, body = text[4:].partition("\n---\n")
    meta = {}
    for line in header.splitlines():
        if line.strip():
            key, _, value = line.partition(":")
            meta[key.strip()] = value.strip()
    missing = [k for k in REQUIRED if not meta.get(k)]
    if missing:
        raise ValueError(f"{source}: header is missing {', '.join(missing)}")
    if meta["status"] not in ("ready", "draft"):
        raise ValueError(f"{source}: status must be ready or draft")
    return dict(meta, body=body.strip() + "\n", source=str(source))


def load_entries(directory=KNOWLEDGE_DIR):
    return [parse_entry(p.read_text(), p.name) for p in sorted(pathlib.Path(directory).glob("*.md"))]


def plan(entries, existing):
    """existing: Devin's Knowledge list. Returns [(action, entry, note_id)] with action create/update/same/skip."""
    by_name = {k.get("name"): k for k in existing}
    steps = []
    for entry in entries:
        if entry["status"] != "ready":
            steps.append(("skip", entry, None))
            continue
        current = by_name.get(entry["name"])
        if current is None:
            steps.append(("create", entry, None))
        elif (current.get("body", "").strip() == entry["body"].strip()
              and current.get("trigger_description") == entry["trigger_description"]):
            steps.append(("same", entry, current["id"]))
        else:
            steps.append(("update", entry, current["id"]))
    return steps


def apply(client, steps):
    ids = {}
    for action, entry, note_id in steps:
        args = (entry["name"], entry["body"], entry["trigger_description"], entry.get("pinned_repo"))
        if action == "create":
            note_id = client.create_knowledge(*args)["id"]
        elif action == "update":
            client.update_knowledge(note_id, *args)
        if action != "skip":
            ids[entry["name"]] = note_id
    return ids


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--apply", action="store_true", help="make the changes (default: show the plan)")
    p.add_argument("--offline", action="store_true", help="plan against an empty fake Devin, no API key needed")
    p.add_argument("--config")
    args = p.parse_args(argv)
    devin = cfg.load(args.config)["devin"]

    if args.offline:
        client = DevinClient(api_key="dry-run", api="v1", transport=FakeDevin(api="v1"))
    else:
        client = DevinClient(api=devin["api"], org_id=devin.get("org_id") or None)
    steps = plan(load_entries(), client.list_knowledge())
    for action, entry, _ in steps:
        print(f"{action:7} {entry['name']}  ({entry['source']})")
    if not args.apply:
        print("Nothing changed. Add --apply to upload." if not args.offline else "Offline plan only.")
        return
    if args.offline:
        raise SystemExit("--apply needs the real API; drop --offline.")
    ids = cfg.load_ids()
    ids["knowledge"] = apply(client, steps)
    cfg.save_ids(ids)
    print(f"Saved {len(ids['knowledge'])} Knowledge id(s) to {cfg.IDS_FILE}")


if __name__ == "__main__":
    main()
