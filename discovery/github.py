"""Minimal GitHub REST client. Standard library only, so it runs anywhere.

Reads a token from GITHUB_TOKEN or GH_TOKEN. Without one, GitHub allows far
fewer requests per hour (and search drops to 10 a minute), but public data
still works.
"""

import json
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request

API = "https://api.github.com"
SEARCH_CAP = 1000  # GitHub never returns more than 1000 results for one search


class GitHub:
    def __init__(self, token=None, sleep=time.sleep, user_agent="devin-at-fineract"):
        self.token = token or os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
        self.user_agent = user_agent
        self._sleep = sleep

    def get(self, path, params=None):
        """GET one JSON resource. Returns (data, headers). Waits out rate limits."""
        url = path if path.startswith("http") else API + path
        if params:
            url += ("&" if "?" in url else "?") + urllib.parse.urlencode(params)
        headers = {
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": self.user_agent,
        }
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        for attempt in range(5):
            try:
                request = urllib.request.Request(url, headers=headers)
                with urllib.request.urlopen(request, timeout=60) as response:
                    return json.load(response), response.headers
            except urllib.error.HTTPError as error:
                if error.code in (403, 429) and attempt < 4 and _is_rate_limit(error):
                    self._sleep(_seconds_until_retry(error.headers))
                    continue
                raise

    def paginate(self, path, params=None, max_pages=1000):
        """Yield items from a list endpoint, following the Link header."""
        params = dict(params or {}, per_page=100)
        url, pages = path, 0
        while url and pages < max_pages:
            data, headers = self.get(url, params if pages == 0 else None)
            yield from data
            url = _next_link(headers.get("Link", ""))
            pages += 1

    def search_issues(self, query):
        """Yield issues/PRs matching a search query (at most 1000; split windows if more)."""
        page = 1
        while True:
            data, _ = self.get("/search/issues", {"q": query, "per_page": 100, "page": page})
            items = data.get("items", [])
            yield from items
            if len(items) < 100 or page * 100 >= min(data.get("total_count", 0), SEARCH_CAP):
                return
            page += 1
            self._sleep(2)  # search is limited to 30 requests a minute

    def search_count(self, query):
        data, _ = self.get("/search/issues", {"q": query, "per_page": 1})
        return data.get("total_count", 0)


def _is_rate_limit(error):
    remaining = error.headers.get("X-RateLimit-Remaining")
    return error.code == 429 or remaining == "0" or error.headers.get("Retry-After") is not None


def _seconds_until_retry(headers):
    if headers.get("Retry-After"):
        return min(int(headers["Retry-After"]), 300)
    reset = headers.get("X-RateLimit-Reset")
    if reset:
        return max(1, min(int(reset) - int(time.time()) + 1, 300))
    return 60


def _next_link(link_header):
    match = re.search(r'<([^>]+)>;\s*rel="next"', link_header)
    return match.group(1) if match else None
