from urllib.parse import quote

from .base import get_json


class AshbyProvider:
    name = "ashby"

    def fetch_jobs(self, board_token: str) -> list[dict]:
        url = (
            "https://api.ashbyhq.com/posting-api/job-board/"
            f"{quote(board_token)}?includeCompensation=true"
        )
        jobs = get_json(url).get("jobs", [])
        return [j for j in jobs if not isinstance(j, dict) or j.get("isListed", True)]
