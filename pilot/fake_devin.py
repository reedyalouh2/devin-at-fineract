"""An in-memory stand-in for the Devin API, for dry runs and tests.

It checks every request the way the real API would reject it (empty prompt, bad ACU cap, oversized or
non-self-contained schema), then plays a session forward: "working" for a few polls, then "blocked",
which is how Devin reports a finished one-shot task. Everything it returns says DRY RUN, so a dry-run
record can never be mistaken for evidence.
"""

import hashlib
import json
import re

from schema_check import schema_size_ok

SESSIONS = re.compile(r"/v1/sessions|/v3/organizations/[^/]+/sessions")


class FakeDevin:
    def __init__(self, polls_to_finish=2, fork_repo="your-user/fineract", api="v3"):
        self.polls_to_finish, self.fork_repo, self.api = polls_to_finish, fork_repo, api
        self.sessions, self.knowledge, self.requests = {}, {}, []

    def __call__(self, method, url, headers, payload=None):
        self.requests.append({"method": method, "url": url, "payload": payload})
        if not headers.get("Authorization", "").startswith("Bearer "):
            return 401, {"detail": "missing API key"}
        path = re.sub(r"^https?://[^/]+", "", url)
        if SESSIONS.fullmatch(path) and method == "POST":
            return self._create(payload)
        match = re.fullmatch(r"(?:/v1/sessions|/v3/organizations/[^/]+/sessions)/([^/]+)", path)
        if match and method == "GET":
            return self._get(match.group(1))
        if path == "/v1/knowledge" and method == "GET":
            return 200, {"knowledge": list(self.knowledge.values()), "folders": []}
        if path == "/v1/knowledge" and method == "POST":
            note_id = f"note-dryrun-{len(self.knowledge) + 1:03d}"
            self.knowledge[note_id] = dict(payload, id=note_id)
            return 200, self.knowledge[note_id]
        match = re.fullmatch(r"/v1/knowledge/([^/]+)", path)
        if match and method == "PUT" and match.group(1) in self.knowledge:
            self.knowledge[match.group(1)].update(payload)
            return 200, self.knowledge[match.group(1)]
        return 404, {"detail": f"dry run doesn't emulate {method} {path}"}

    def _create(self, payload):
        problems = []
        if not isinstance(payload.get("prompt"), str) or not payload["prompt"].strip():
            problems.append("prompt must be a non-empty string")
        limit = payload.get("max_acu_limit")
        if limit is not None and (not isinstance(limit, int) or isinstance(limit, bool) or limit <= 0):
            problems.append("max_acu_limit must be a positive integer")
        if "knowledge_ids" in payload and not isinstance(payload["knowledge_ids"], list):
            problems.append("knowledge_ids must be a list")
        schema = payload.get("structured_output_schema")
        if schema is not None:
            if not schema_size_ok(schema):
                problems.append("structured_output_schema is over 64 KB")
            if "$ref" in json.dumps(schema):
                problems.append("structured_output_schema must be self-contained (no $ref)")
        if problems:
            return 422, {"detail": [{"msg": p} for p in problems]}
        session_id = f"devin-dryrun{len(self.sessions) + 1:04d}"
        self.sessions[session_id] = {"payload": payload, "polls": 0}
        return 200, {"session_id": session_id, "url": f"https://app.devin.ai/sessions/{session_id}",
                     "is_new_session": True}

    def _get(self, session_id):
        if session_id not in self.sessions:
            return 404, {"detail": "session not found"}
        session = self.sessions[session_id]
        session["polls"] += 1
        payload = session["payload"]
        done = session["polls"] >= self.polls_to_finish
        ticket = (re.search(r"FINERACT-\d+", payload["prompt"]) or [None])[0] or "FINERACT-0"
        data = {"session_id": session_id, "url": f"https://app.devin.ai/sessions/{session_id}",
                "title": payload.get("title"), "tags": payload.get("tags", []),
                "status_enum" if self.api == "v1" else "status": "blocked" if done else "working"}
        if done:
            slug = f"devin/{ticket}-dry-run"
            schema = payload.get("structured_output_schema")
            if schema and schema.get("title") == "Fineract reproduction result":
                data["structured_output"] = sample_reproduction(ticket)
            elif schema:
                data["structured_output"] = sample_result(ticket, slug)
            else:
                data["pull_request" if self.api == "v1" else "pull_requests"] = (
                    {"url": f"https://github.com/{self.fork_repo}/pull/0"} if self.api == "v1"
                    else [{"pr_url": f"https://github.com/{self.fork_repo}/pull/0"}])
        if self.api == "v3":
            digest = int(hashlib.sha256(session_id.encode()).hexdigest(), 16)
            cap = payload.get("max_acu_limit") or 10
            # A session that reaches its cap is stopped before it can report, so one that reports spent less.
            data["acus_consumed"] = round(min(cap * 0.9, 1.5 + digest % 60 / 10), 1) if done else 0.5
        return 200, data


def sample_result(ticket, branch):
    """A schema-valid result, clearly labelled as a dry run."""
    return {
        "ticket": ticket,
        "outcome": "ready_for_review",
        "summary": "DRY RUN: no Devin session ran. This record only shows the shape of a real result.",
        "root_cause": "DRY RUN",
        "branch": branch,
        "proposed_pr_title": f"{ticket}: Fix the behaviour described in the ticket",
        "commits": [{"sha": "0000000", "subject": f"{ticket}: Fix the behaviour described in the ticket"}],
        "files_changed": [],
        "reproduced": {"status": "no", "evidence": "DRY RUN"},
        "tests": {"added": [], "ran": [{"command": "DRY RUN", "result": "not_run"}]},
        "pre_review_check": {"ran": False, "blocked": False, "blocking_rules": [], "warnings_explained": []},
        "confidence": "low",
        "questions_for_human": [],
        "friction": [{"category": "other", "detail": "DRY RUN"}],
    }


def sample_reproduction(ticket):
    """A schema-valid reproduction result. The verdict rotates with the ticket number, so a dry run of
    several tickets shows every section of the backlog report."""
    number = int(ticket.split("-")[1])
    result = {"ticket": ticket, "confidence": "low", "friction": [{"category": "other", "detail": "DRY RUN"}],
              "summary": "DRY RUN: no Devin session ran. This record only shows the shape of a real result."}
    verdict = ("reproduced", "not_reproduced", "needs_info")[number % 3]
    result["verdict"] = verdict
    if verdict == "reproduced":
        result.update(fix_size="small", evidence={
            "branch": f"devin/repro/{ticket}", "test": "DryRunTest#testDryRun",
            "command": "DRY RUN", "output": "DRY RUN: expected <1.00> but was <1.01>"})
    elif verdict == "not_reproduced":
        result.update(evidence={"branch": f"devin/repro/{ticket}", "test": "DryRunTest#testDryRun",
                                "command": "DRY RUN", "output": "DRY RUN: test passed"},
                      likely_fixed_by={"commit": "0000000", "subject": "DRY RUN", "reason": "DRY RUN"})
    else:
        result["questions_for_reporter"] = ["DRY RUN: which loan product settings were used?"]
    return result
