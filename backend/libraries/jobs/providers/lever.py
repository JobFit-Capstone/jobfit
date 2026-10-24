from urllib.parse import quote

from .base import get_json


class LeverProvider:
    name = "lever"

    def fetch_jobs(self, board_token: str) -> list[dict]:
        url = f"https://api.lever.co/v0/postings/{quote(board_token)}?mode=json"
        return get_json(url)  # Lever returns a bare list
