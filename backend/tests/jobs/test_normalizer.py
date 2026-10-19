from datetime import datetime, timezone

from app.libraries.jobs.normalizer import (
    normalize,
)
from app.libraries.jobs.description_parser import html_to_text, parse_job_description


def test_html_to_text_cleans_html_and_preserves_section_breaks(show_normalized_text):
    cleaned = html_to_text(
        "<p>Build&nbsp;reliable APIs &amp; services</p>"
        "<p>Work with distributed teams</p>"
    )

    assert cleaned == "Build reliable APIs & services\n\nWork with distributed teams"
    show_normalized_text("HTML paragraphs", cleaned)


def test_html_to_text_decodes_greenhouse_escaped_html_and_keeps_bullets(
    show_normalized_text,
):
    cleaned = html_to_text(
        "&lt;p&gt;Build &amp;amp; ship&lt;/p&gt;"
        "&lt;ul&gt;&lt;li&gt;Python&lt;/li&gt;&lt;li&gt;SQL&lt;/li&gt;&lt;/ul&gt;"
    )

    assert cleaned == "Build & ship\n\n- Python\n\n- SQL"
    show_normalized_text("Escaped HTML with bullets", cleaned)


def test_description_parser_categorizes_and_preserves_unknown_sections(
    show_normalized_text,
):
    cleaned, sections = parse_job_description(
        "<h2>What You’ll Do</h2><p>Build reliable services.</p>"
        "<h2>Preferred</h2><ul><li>Experience with cloud platforms</li></ul>"
        "<h2>Visa Sponsorship</h2><p>H-1B sponsorship is available.</p>"
        "<h2>About Acme Robotics</h2><p>We build warehouse robots.</p>"
        "<h2>Funding Round</h2><p>Series B company.</p>"
    )

    assert [(section.heading, section.category) for section in sections] == [
        ("What You’ll Do", "responsibilities"),
        ("Preferred", "preferred"),
        ("Visa Sponsorship", "sponsorship"),
        ("About Acme Robotics", "about_company"),
        ("Funding Round", "funding"),
    ]
    assert sections[0].text == "Build reliable services."
    assert sections[1].text == "- Experience with cloud platforms"
    assert "Funding Round\nSeries B company." in cleaned
    assert not any(section.category == "benefits" for section in sections)
    show_normalized_text("Structured description with source headings", cleaned)
    show_normalized_text(
        "Parsed sections",
        [section.model_dump(mode="json") for section in sections],
    )


def test_normalize_greenhouse_returns_clean_text_and_structured_fields(
    show_normalized_text,
):
    job = normalize(
        "greenhouse",
        {
            "id": 123,
            "title": "  Senior Backend Engineer  ",
            "absolute_url": "https://boards.greenhouse.io/acme/jobs/123",
            "location": {"name": "Remote - United States"},
            "departments": [{"name": "Engineering"}, {"name": "Platform"}],
            "content": "&lt;p&gt;Build &amp;amp; maintain APIs&lt;/p&gt;",
            "first_published": "2026-10-01T09:30:00Z",
            "updated_at": "2026-10-02T09:30:00Z",
        },
        token="acme",
        company_name="Acme Inc.",
    )

    assert job.source == "greenhouse"
    assert job.source_job_id == "123"
    assert job.company_name == "Acme Inc."
    assert job.title == "Senior Backend Engineer"
    assert job.location == "Remote - United States"
    assert job.is_remote is True
    assert job.department == "Engineering, Platform"
    assert job.description_text == "Build & maintain APIs"
    show_normalized_text("Normalized Greenhouse job", job.model_dump(mode="json"))
    assert job.apply_url == "https://boards.greenhouse.io/acme/jobs/123"
    assert job.posted_at == datetime(2026, 10, 1, 9, 30, tzinfo=timezone.utc)


def test_normalize_lever_stitches_description_sections_and_metadata(
    show_normalized_text,
):
    job = normalize(
        "lever",
        {
            "id": "lever-7",
            "text": "  Platform Engineer ",
            "hostedUrl": "https://jobs.lever.co/acme/lever-7",
            "applyUrl": "https://jobs.lever.co/acme/lever-7/apply",
            "workplaceType": "remote",
            "categories": {
                "location": "United States",
                "team": "Infrastructure",
                "commitment": "Full-time",
            },
            "description": "<p>Operate cloud services</p>",
            "lists": [{"text": "What you'll do", "content": "<li>Build tooling</li>"}],
            "additional": "<p>Join a small team</p>",
            "createdAt": 1790847000000,
        },
        token="acme",
        company_name=None,
    )

    assert job.source == "lever"
    assert job.source_job_id == "lever-7"
    assert job.company_name == "acme"
    assert job.title == "Platform Engineer"
    assert job.location == "United States"
    assert job.is_remote is True
    assert job.department == "Infrastructure"
    assert job.employment_type == "Full-time"
    assert job.apply_url == "https://jobs.lever.co/acme/lever-7/apply"
    assert job.posting_url == "https://jobs.lever.co/acme/lever-7"
    assert "Operate cloud services" in job.description_text
    assert "What you'll do" in job.description_text
    assert any(
        section.category == "responsibilities"
        for section in job.description_sections
    )
    assert "- Build tooling" in job.description_text
    assert "Join a small team" in job.description_text
    assert any(
        section.heading == "Additional Information"
        and section.category == "other"
        and "Join a small team" in section.text
        for section in job.description_sections
    )
    show_normalized_text("Normalized Lever job", job.model_dump(mode="json"))


def test_normalize_ashby_uses_plain_description_and_resolves_hybrid(
    show_normalized_text,
):
    job = normalize(
        "ashby",
        {
            "id": "ashby-9",
            "title": "Data Engineer",
            "jobUrl": "https://jobs.ashbyhq.com/acme/ashby-9",
            "applyUrl": "https://jobs.ashbyhq.com/acme/ashby-9/application",
            "location": "San Francisco, CA",
            "workplaceType": "hybrid",
            "isRemote": True,
            "department": "Data",
            "employmentType": "Full-time",
            "descriptionHtml": "<p>Build data pipelines</p>",
            "descriptionPlain": "Build data pipelines with Python.",
            "compensation": {"compensationTierSummary": "$150k-$190k"},
            "publishedAt": "2026-10-05T12:00:00Z",
        },
        token="acme",
        company_name="Acme Inc.",
    )

    assert job.source == "ashby"
    assert job.source_job_id == "ashby-9"
    assert job.company_name == "Acme Inc."
    assert job.location == "San Francisco, CA"
    assert job.is_remote is False
    assert job.department == "Data"
    assert job.employment_type == "Full-time"
    assert job.salary_text == "$150k-$190k"
    assert job.description_text == "Build data pipelines with Python."
    show_normalized_text("Normalized Ashby job", job.model_dump(mode="json"))
    assert job.posted_at == datetime(2026, 10, 5, 12, 0, tzinfo=timezone.utc)
