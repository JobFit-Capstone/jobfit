from datetime import date
import pytest

from libraries.jobs.requirements import compare_requirements
from libraries.resumes.feedback import resume_feedback
from libraries.resumes.sections import split_sections


RESUME = """Experience
Engineer, Example Labs
January 2021 - January 2024
- Built a React dashboard for 30 users.
- Helped with status updates.
Analyst, Example Studio
January 2022 - January 2024
Education
Bachelor of Science in Computer Science
Skills
Languages: SQL
"""


def findings(posting, resume=RESUME):
    return compare_requirements(posting, resume, split_sections(resume), today=date(2026, 1, 1))


def test_skill_feedback_reports_examples_mentions_and_unverified_gaps():
    items = findings("Required Qualifications\n- React, SQL and Docker.\nPreferred\n- Python.")
    by_label = {item.label: item for item in items}
    assert by_label["react"].status == "supported"
    assert by_label["react"].resume_excerpts == ["- Built a React dashboard for 30 users."]
    assert by_label["sql"].status == "limited"
    assert by_label["docker"].status == "unverified"
    assert by_label["python"].priority == "preferred"


def test_experience_does_not_double_count_dates_or_infer_skill_specific_duration():
    items = findings(
        "Required\n- 3+ years of professional experience.\n- 4 years of work experience.\n"
        "- 3 years of experience with React.\n- 3 years of experience with SQL."
    )
    durations = [item for item in items if item.kind == "experience"]
    assert [item.status for item in durations] == ["supported", "limited", "limited", "limited"]
    assert len(durations[0].resume_excerpts) == 2


def test_education_evidence_is_conservative_about_field_and_completion():
    items = findings("Required\n- Bachelor's degree in Mathematics.\n- Master's degree.")
    assert [item.status for item in items] == ["limited", "unverified"]
    assert items[0].resume_excerpts == ["Bachelor of Science in Computer Science"]
    item, = findings("Required\n- Bachelor's degree in Computer Science.")
    assert item.status == "supported"
    item, = findings("Required\n- Bachelor's degree.",
                     resume="Education\nBachelor of Science, expected 2027")
    assert item.status == "limited"


def test_resume_feedback_quotes_the_bullet_that_supports_each_finding():
    feedback = resume_feedback(split_sections(RESUME))
    assert feedback.strengths[0].evidence == "- Built a React dashboard for 30 users."
    assert feedback.improvements[0].evidence == "- Helped with status updates."


def test_feedback_merges_strong_start_and_missing_outcome_and_keeps_full_wrapped_bullet():
    first = "- Built a recommendation engine " + "using supported project details " * 12
    continuation = "and maintained the service after launch."
    feedback = resume_feedback({"projects": ["Project | Python 2026", first, continuation], "skills": ["Python"]})
    item = next(item for item in feedback.improvements if item.title == "Strong start, but add an outcome")
    assert item.evidence == first.strip() + " " + continuation
    assert len(item.evidence) > 240
    assert not any(strength.evidence == item.evidence for strength in feedback.strengths)


def test_wrapped_bullet_stops_before_a_new_project_entry():
    feedback = resume_feedback({"projects": ["- Built an API.", "Movie Watchlist | Node.js 2026", "- Delivered a dashboard for 30 users."]})
    assert feedback.improvements[0].evidence == "- Built an API."
    assert feedback.strengths[0].evidence == "- Delivered a dashboard for 30 users."


@pytest.mark.parametrize("ending", ["in under 3 seconds.", "for 500+ job postings.", "with 8 endpoints."])
def test_existing_time_and_scale_metrics_are_not_reported_as_missing(ending):
    bullet = "- Built a recommendation engine " + ending
    feedback = resume_feedback({"projects": [bullet]})
    assert feedback.strengths[0].evidence == bullet
    assert not any(item.evidence == bullet for item in feedback.improvements)


def test_outcome_suggestion_prioritizes_the_postings_frontend_and_realtime_work():
    movie = "- Built a TMDB API movie catalogue with filters."
    realtime = "- Built front-end interfaces for real-time collaboration."
    sections = {"projects": [movie, realtime]}
    assert resume_feedback(sections).improvements[0].evidence == movie
    feedback = resume_feedback(sections, "Build front-end interfaces for real-time collaboration and scalable systems.")
    assert feedback.improvements[0].evidence == realtime


def test_scoring_and_evidence_share_ruby_and_contextual_go():
    from libraries.scoring.skills import DEFAULT_SKILLS, EVIDENCE_SKILLS, extract_skills

    posting = "Required Qualifications\n- Ruby, Python, Go, C++ and PostgreSQL."
    result = compare_requirements(posting, "Skills\nPython, C++, PostgreSQL", {"skills": ["Python, C++, PostgreSQL"]}, EVIDENCE_SKILLS)
    by_label = {item.label: item for item in result}
    assert by_label["ruby"].status == "unverified"
    assert by_label["go"].status == "unverified"
    assert "go" in DEFAULT_SKILLS
    assert "ruby" in DEFAULT_SKILLS
    assert extract_skills("Go the extra mile and go to the office.", EVIDENCE_SKILLS) == []
    assert extract_skills("Languages: Go. Built services using Golang.", EVIDENCE_SKILLS) == ["go"]



def test_requirement_evidence_uses_the_same_canonical_aliases_as_scoring():
    from libraries.scoring.skills import keyword_score

    posting = "Required Qualifications\n- PostgreSQL and JavaScript."
    resume = "Experience\n- Built Postgres and JS services for 30 users."
    score, matching, missing = keyword_score(resume, posting)
    items = compare_requirements(posting, resume, split_sections(resume))
    assert score == 100
    assert matching == ["javascript", "postgresql"] and missing == []
    assert {item.label for item in items} == set(matching)
    assert all(item.status == "supported" for item in items)
    assert all(item.resume_excerpts == ["- Built Postgres and JS services for 30 users."] for item in items)
