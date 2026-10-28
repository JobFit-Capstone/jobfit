import re

from dtos.resume_dtos import ProjectEntry

# canonical section name -> headings that map to it
SECTION_ALIASES = {
    "summary": {"summary", "professional summary", "profile", "objective"},
    "experience": {
        "experience",
        "work experience",
        "professional experience",
        "employment",
        "work history",
    },
    "education": {"education", "academic background"},
    "skills": {"skills", "technical skills", "technologies", "core competencies"},
    "projects": {"projects", "personal projects", "selected projects"},
    "certifications": {"certifications", "certificates", "licenses"},
    "activities": {
        "extracurricular activities",
        "activities",
        "leadership",
        "leadership & activities",
        "involvement",
    },
}

# PDFs often turn "•" into other glyphs, so accept the common lookalikes
BULLETS = ("•", "·", "●", "▪", "◦", "-", "–", "*")
_BULLET_CHARS = "".join(BULLETS) + " "

_MONTH = r"(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)[a-z]*\.?"
_TERM = r"(?:Spring|Summer|Fall|Winter)"
DATE_RE = rf"(?:{_MONTH}\s+\d{{4}}|{_TERM}\s+\d{{4}}|\d{{4}})"
_ONLY_DATE = re.compile(rf"^{DATE_RE}(?:\s*[-–]\s*(?:{DATE_RE}|Present))?$", re.I)
_TRAILING_DATE = re.compile(rf"\s+({DATE_RE})$", re.I)


def _normalize(line: str) -> str:
    # drops spaces/punctuation so small-caps artifacts ("TECHNICAL SKILLS") still match
    return re.sub(r"[^a-z&]", "", line.lower())


_LOOKUP = {
    _normalize(alias): name
    for name, aliases in SECTION_ALIASES.items()
    for alias in aliases
}


def match_heading(line: str) -> str | None:
    if len(line) > 40:  # real headings are short
        return None
    return _LOOKUP.get(_normalize(line))


def merge_bullets(lines: list[str]) -> list[str]:
    """Join a lone bullet character with the line that follows it."""
    merged, i = [], 0
    while i < len(lines):
        if lines[i] in BULLETS and i + 1 < len(lines):
            merged.append(f"{lines[i]} {lines[i + 1]}")
            i += 2
        else:
            merged.append(lines[i])
            i += 1
    return merged


def split_sections(text: str) -> dict[str, list[str]]:
    """Pair each detected heading with the lines beneath it."""
    sections: dict[str, list[str]] = {"header": []}  # name, contact info, etc.
    current = "header"

    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        name = match_heading(line)
        if name:
            current = name
            sections.setdefault(current, [])
        else:
            sections[current].append(line)

    return {name: merge_bullets(lines) for name, lines in sections.items()}


def parse_skills(lines: list[str]) -> dict[str, list[str]]:
    """'Languages: Python, C++' -> {'Languages': ['Python', 'C++']}

    Also accepts the label on its own line ('Languages' then 'Python, C++'),
    which is how PDFs often extract a two-column skills table.
    """
    # Only look for own-line labels when no line uses "Label:", so a wrapped
    # value in the colon format is never mistaken for a label
    colon_labels = any(":" in line for line in lines)
    result: dict[str, list[str]] = {}
    current = None
    for prev, line in zip([""] + lines, lines):
        if ":" in line:
            label, _, rest = line.partition(":")
            current = label.strip()
            result[current] = []
            line = rest
        elif (
            not colon_labels
            and "," not in line
            # a label needs values before the next one, and a trailing comma means the line wrapped
            and (current is None or (result[current] and not prev.endswith(",")))
        ):
            current = line
            result[current] = []
            continue
        if current:  # also handles values that wrap onto the next line
            result[current] += [s.strip() for s in line.split(",") if s.strip()]
    return result


def parse_projects(lines: list[str]) -> list[ProjectEntry]:
    """Each project: {title, stack_raw, date, bullets}."""
    projects: list[ProjectEntry] = []
    current: ProjectEntry | None = None
    for line in lines:
        if line.startswith(BULLETS):
            if current:
                current.bullets.append(line.lstrip(_BULLET_CHARS).strip())
        elif " | " in line:
            date = None
            m = _TRAILING_DATE.search(line)
            if m:
                date, line = m.group(1), line[: m.start()]
            title, _, stack = line.partition(" | ")
            current = ProjectEntry(
                title=title.strip(), stack_raw=stack.strip(), date=date
            )
            projects.append(current)
        elif current and _ONLY_DATE.match(line):
            current.date = line
        elif current and current.bullets:  # wrapped bullet continuation
            current.bullets[-1] += " " + line
    return projects
