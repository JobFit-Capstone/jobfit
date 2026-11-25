"""Server-only, bounded access to the private original-PDF bucket."""

import json
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from uuid import UUID

import jwt

from config.settings import settings

TIMEOUT_SECONDS = 5
MAX_ATTEMPTS = 3
MAX_RETRY_DELAY_SECONDS = 8


class StorageDeletionError(RuntimeError):
    def __init__(self, *, status_code=None):
        super().__init__("Resume PDF deletion failed")
        self.status_code = status_code


class ResumePdfStorage:
    def __init__(self, base_url: str, service_key: str):
        self.base_url = base_url.rstrip("/")
        self._service_key = service_key

    def delete_pdf(self, user_id: UUID, resume_id: UUID) -> None:
        self._require_service_key()
        # IDs are validated UUIDs, never caller-supplied file names or paths.
        request = Request(
            f"{self.base_url}/storage/v1/object/resume-pdfs",
            data=json.dumps({"prefixes": [f"{user_id}/{resume_id}.pdf"]}).encode(),
            method="DELETE",
            headers={"Authorization": f"Bearer {self._service_key}",
                     "apikey": self._service_key, "Content-Type": "application/json"},
        )
        for attempt in range(MAX_ATTEMPTS):
            status = None
            wait = float(2 ** attempt)
            try:
                with urlopen(request, timeout=TIMEOUT_SECONDS) as response:
                    result = json.load(response)
                # The batch-delete API returns [] for an already absent object.
                if not isinstance(result, list):
                    raise StorageDeletionError()
                return
            except HTTPError as exc:
                status = exc.code
                retryable = status == 429 or 500 <= status < 600
                retry_after = exc.headers.get("Retry-After") if exc.headers else None
                if retry_after is not None:
                    try:
                        wait = max(wait, float(retry_after))
                    except ValueError:
                        wait = MAX_RETRY_DELAY_SECONDS + 1
                exc.close()
            except (URLError, TimeoutError):
                retryable = True
            except (ValueError, TypeError):
                raise StorageDeletionError() from None
            if retryable and attempt + 1 < MAX_ATTEMPTS and wait <= MAX_RETRY_DELAY_SECONDS:
                time.sleep(wait)
                continue
            raise StorageDeletionError(status_code=status) from None

    def _require_service_key(self):
        # A public/anon key can silently return [] under RLS. Fail closed rather
        # than treating a permission-filtered response as confirmed deletion.
        if self._service_key.startswith("sb_secret_"):
            return
        try:
            claims = jwt.decode(self._service_key, options={"verify_signature": False})
            if claims.get("role") == "service_role":
                return
        except jwt.PyJWTError:
            pass
        raise StorageDeletionError()


def resume_pdf_storage() -> ResumePdfStorage:
    key = settings.supabase_service_role_key
    return ResumePdfStorage(settings.supabase_url, key.get_secret_value() if key else "")
