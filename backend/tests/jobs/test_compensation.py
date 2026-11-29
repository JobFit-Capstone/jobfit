import pytest

from dtos.job_dtos import JobOut
from libraries.jobs.compensation import display_salary
from models.job import Job


@pytest.mark.parametrize(("description", "expected"), [
    ("Annual Base Salary Range:\n$153,000 - $376,000 USD", "$153,000 - $376,000 USD per year"),
    ("Hourly pay range: $25.50–$40.00", "$25.50–$40.00 per hour"),
    ("Pay: $25 to $40 per hour", "$25 to $40 per hour"),
    ("Manage a $100,000–$200,000 annual budget.", None),
    ("Annual salary: $90,000–$110,000\nAnnual salary: $95,000–$120,000", None),
])
def test_display_salary_extracts_unambiguous_pay(description, expected):
    assert display_salary(None, description) == expected


def test_job_response_preserves_structured_salary():
    from uuid import uuid4

    job = Job(
        id=uuid4(), title="Engineer", description="Annual salary: $90,000–$110,000",
        salary_text="$100,000–$125,000 per year",
    )
    assert JobOut.model_validate(job).model_dump()["salary_text"] == job.salary_text
