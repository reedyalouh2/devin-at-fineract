"""Small client for the Devin API: sessions and Knowledge. Standard library only.

Field names follow docs.devin.ai as of 2026-12. Sessions can use v1 (`/v1/sessions`) or v3
(`/v3/organizations/{org_id}/sessions`); only v3 reports `acus_consumed`, which cost per accepted
fix needs. Knowledge uses the v1 endpoints. Every response is kept raw in the run log, so a
field that moves between API versions is never lost, only left un-normalized.

The API key comes from the DEVIN_API_KEY environment variable and is never written anywhere.
"""

import json
import os
import time
import urllib.error
import urllib.request

BASE_URL = "https://api.devin.ai"

# A session in one of these states needs nothing more from us. Devin reports "blocked" when it is
# waiting for a person, which is also how a finished one-shot task usually ends.
STOPPED = {"blocked", "finished", "expired", "stopped", "suspended", "suspend_requested",
           "suspend_requested_frontend", "error", "failed"}


class DevinError(Exception):
    def __init__(self, status, message):
        super().__init__(f"Devin API {status}: {message}")
        self.status = status


def http_transport(method, url, headers, payload=None, timeout=60):
    """Send one request. Returns (status, parsed JSON or None)."""
    data = json.dumps(payload).encode() if payload is not None else None
    request = urllib.request.Request(url, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            body = response.read()
            return response.status, json.loads(body) if body else None
    except urllib.error.HTTPError as error:
        body = error.read().decode(errors="replace")
        try:
            return error.code, json.loads(body)
        except ValueError:
            return error.code, {"detail": body[:500]}


class DevinClient:
    def __init__(self, api_key=None, api="v3", org_id=None, base_url=BASE_URL, transport=http_transport,
                 sleep=time.sleep):
        self.api_key = api_key or os.environ.get("DEVIN_API_KEY")
        if not self.api_key:
            raise ValueError("Set DEVIN_API_KEY in the environment (never in a file).")
        if api not in ("v1", "v3"):
            raise ValueError("api must be 'v1' or 'v3'")
        if api == "v3" and not org_id:
            raise ValueError("The v3 API needs your organization id (org-...).")
        self.api, self.org_id, self.base_url = api, org_id, base_url.rstrip("/")
        self.transport, self.sleep = transport, sleep

    # ---- plumbing ---------------------------------------------------------------------------

    def _request(self, method, path, payload=None, retry_server_errors=True):
        """A 429 is always retried: the request was turned away. A server error is retried only when the
        caller says repeating the request is harmless."""
        headers = {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json",
                   "User-Agent": "devin-at-fineract"}
        attempts = 5
        for attempt in range(attempts):
            status, data = self.transport(method, self.base_url + path, headers, payload)
            retryable = status == 429 or (status >= 500 and retry_server_errors)
            if retryable and attempt < attempts - 1:
                self.sleep(min(60, 5 * 2 ** attempt))
                continue
            if status >= 400:
                detail = data.get("detail", data) if isinstance(data, dict) else data
                raise DevinError(status, detail)
            return data

    def _sessions_path(self, session_id=None):
        root = "/v1/sessions" if self.api == "v1" else f"/v3/organizations/{self.org_id}/sessions"
        return root if session_id is None else f"{root}/{session_id}"

    # ---- sessions ---------------------------------------------------------------------------

    def create_session(self, prompt, *, title=None, tags=None, knowledge_ids=None, max_acu_limit=None,
                       structured_output_schema=None, playbook_id=None, idempotent=True):
        """knowledge_ids: None means all of the organization's Knowledge, [] means none."""
        payload = {"prompt": prompt}
        optional = {"title": title, "tags": tags, "knowledge_ids": knowledge_ids, "max_acu_limit": max_acu_limit,
                    "structured_output_schema": structured_output_schema, "playbook_id": playbook_id}
        payload.update({k: v for k, v in optional.items() if v is not None})
        if self.api == "v1" and idempotent:
            payload["idempotent"] = True
        # A server error doesn't mean no session started. v1's idempotent flag makes a retry return the same
        # session; v3 has no such flag, so retrying could start a second session that nothing logs or watches.
        safe_to_retry = self.api == "v1" and idempotent
        try:
            data = self._request("POST", self._sessions_path(), payload, retry_server_errors=safe_to_retry)
        except DevinError as error:
            if error.status >= 500 and not safe_to_retry:
                raise DevinError(error.status, f"{error}. The session may have started anyway: look for one "
                                 f"titled {title!r} in Devin before running again.") from error
            raise
        return {"session_id": data.get("session_id") or data.get("devin_id") or data.get("id"),
                "url": data.get("url"), "raw": data}

    def get_session(self, session_id):
        return normalize_session(self._request("GET", self._sessions_path(session_id)))

    # ---- Knowledge (v1) ---------------------------------------------------------------------

    def list_knowledge(self):
        data = self._request("GET", "/v1/knowledge")
        return data.get("knowledge", []) if isinstance(data, dict) else data

    def create_knowledge(self, name, body, trigger_description, pinned_repo=None):
        payload = {"name": name, "body": body, "trigger_description": trigger_description}
        if pinned_repo:
            payload["pinned_repo"] = pinned_repo
        return self._request("POST", "/v1/knowledge", payload)

    def update_knowledge(self, note_id, name, body, trigger_description, pinned_repo=None):
        payload = {"name": name, "body": body, "trigger_description": trigger_description}
        if pinned_repo:
            payload["pinned_repo"] = pinned_repo
        return self._request("PUT", f"/v1/knowledge/{note_id}", payload)


def normalize_session(data):
    """One shape for v1 and v3 session responses. Unknown fields stay in 'raw'."""
    status = str(data.get("status_enum") or data.get("status") or "unknown").lower()
    pull_requests = []
    if isinstance(data.get("pull_request"), dict) and data["pull_request"].get("url"):  # v1
        pull_requests.append(data["pull_request"]["url"])
    for pr in data.get("pull_requests") or []:  # v3
        url = (pr.get("pr_url") or pr.get("url")) if isinstance(pr, dict) else pr
        if url and url not in pull_requests:
            pull_requests.append(url)
    acus = data.get("acus_consumed")
    return {
        "session_id": data.get("session_id") or data.get("devin_id") or data.get("id"),
        "status": status,
        "stopped": status in STOPPED,
        "url": data.get("url"),
        "pull_requests": pull_requests,
        "structured_output": data.get("structured_output"),
        "acus_consumed": float(acus) if isinstance(acus, (int, float)) else None,
        "raw": data,
    }
