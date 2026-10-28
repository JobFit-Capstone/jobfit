from libraries.resumes.sections import (
    match_heading,
    merge_bullets,
    parse_projects,
    parse_skills,
    split_sections,
)


def test_headings_are_detected_and_paired_with_their_lines(sample_text):
    sections = split_sections(sample_text)
    assert set(sections) == {"header", "education", "skills", "projects", "activities"}
    assert sections["header"][0] == "Jane Doe"
    assert "California State University, Fullerton" in sections["education"]
    assert sections["activities"] == ["Member, ACM Student Chapter"]


def test_heading_with_small_caps_spacing_still_matches():
    assert match_heading("T ECHNICAL S KILLS") == "skills"


def test_long_lines_are_never_headings():
    assert match_heading("Education " + "x" * 50) is None


def test_unknown_heading_is_absorbed_into_previous_section():
    sections = split_sections("EDUCATION\nCSUF\nWHERE I'VE WORKED\nAcme Corp")
    assert sections["education"] == ["CSUF", "WHERE I'VE WORKED", "Acme Corp"]


def test_lone_bullet_is_merged_with_next_line():
    assert merge_bullets(["•", "Built an API", "• Wrote tests"]) == [
        "• Built an API",
        "• Wrote tests",
    ]


def test_parse_skills(sample_text):
    skills = parse_skills(split_sections(sample_text)["skills"])
    assert skills["Languages"][:2] == ["Python", "C++"]
    assert "PostgreSQL" in skills["Databases"]
    assert "Frameworks & Libraries" in skills


def test_parse_skills_handles_wrapped_values():
    skills = parse_skills(["Languages: Python, C++,", "Java"])
    assert skills["Languages"] == ["Python", "C++", "Java"]


def test_parse_skills_handles_labels_on_their_own_line():
    skills = parse_skills(
        ["Languages", "Python, SQL, C++", "Tools", "Git, PostgreSQL,", "Postman"]
    )
    assert skills == {
        "Languages": ["Python", "SQL", "C++"],
        "Tools": ["Git", "PostgreSQL", "Postman"],
    }


def test_parse_skills_own_line_label_with_a_single_value():
    skills = parse_skills(["Cloud", "AWS", "Tools", "Git, Docker"])
    assert skills == {"Cloud": ["AWS"], "Tools": ["Git", "Docker"]}


def test_parse_projects(sample_text):
    projects = parse_projects(split_sections(sample_text)["projects"])
    assert len(projects) == 2

    jobfit, movies = projects
    assert jobfit.title.startswith("JobFit")
    assert jobfit.stack_raw == "React.js, Python, PostgreSQL"
    assert jobfit.date == "2026"  # trailing date on the title line
    assert len(jobfit.bullets) == 2

    assert movies.date == "May 2026"  # date on its own line
    assert len(movies.bullets) == 1
    assert movies.bullets[0].endswith(
        "protected CRUD routes."
    )  # wrapped bullet joined
