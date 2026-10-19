import json
import time
from typing import Protocol
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

USER_AGENT = "JobFitBot/0.1"
RETRY_CODES = {429, 500, 502, 503, 504}


class BoardNotFound(Exception):
    """404: bad token, or the company moved to another ATS."""


class JobProvider(Protocol):
    name: str

    def fetch_jobs(self, board_token: str) -> list[dict]:
        """Return the raw job dicts published on one company's board."""
        ...


def get_json(url: str, timeout: int = 15, retries: int = 3):
    """GET a URL and parse JSON, retrying on transient failures."""
    req = Request(url, headers={"User-Agent": USER_AGENT})
    for attempt in range(1, retries + 1):
        try:
            with urlopen(req, timeout=timeout) as resp:
                return json.load(resp)
        except HTTPError as exc:  # must come before URLError (it's a subclass)
            if exc.code == 404:
                raise BoardNotFound(url) from exc
            if exc.code not in RETRY_CODES or attempt == retries:
                raise
        except URLError:
            if attempt == retries:
                raise
        time.sleep(1.5 * 2 ** (attempt - 1))
