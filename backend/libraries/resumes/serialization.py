"""Create a one-record JSONL export from already parsed resume data."""

import json
from uuid import UUID

from dtos.resume_dtos import ParsedResume


def resume_jsonl(resume_id: UUID, filename: str | None, parsed: ParsedResume) -> str:
    record = {
        "schema_version": 1,
        "resume_id": str(resume_id),
        "filename": filename,
        "parsed_resume": parsed.model_dump(mode="json"),
    }
    return json.dumps(record, ensure_ascii=False, allow_nan=False) + "\n"
