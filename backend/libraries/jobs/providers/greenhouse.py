from urllib.parse import quote

from .base import get_json


class GreenhouseProvider:
    name = "greenhouse"

    def fetch_jobs(self, board_token: str) -> list[dict]:
        url = (
            "https://boards-api.greenhouse.io/v1/boards/"
            f"{quote(board_token)}/jobs?content=true"
        )
        return get_json(url).get("jobs", [])
