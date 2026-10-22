"""Run the parsing pipeline on a real PDF and print what each stage produces.

Usage (from the backend/ directory):
    python -m scripts.inspect_resume path/to/resume.pdf
"""

import json
import sys
from pathlib import Path

from libraries.resumes.parser import extract_text
from libraries.resumes.sections import parse_projects, parse_skills, split_sections


def main(path: str) -> None:
    parsed = extract_text(Path(path).read_bytes())
    print(f"pages={parsed.page_count} words={parsed.word_count}\n")

    print("=== RAW TEXT ===")
    print(parsed.text, "\n")

    sections = split_sections(parsed.text)
    print("=== SECTIONS (heading -> lines under it) ===")
    for name, lines in sections.items():
        print(f"\n[{name.upper()}]  ({len(lines)} lines)")
        for line in lines:
            print(f"   {line}")
    print()

    if "skills" in sections:
        print("=== SKILLS ===")
        print(json.dumps(parse_skills(sections["skills"]), indent=2), "\n")
    if "projects" in sections:
        print("=== PROJECTS ===")
        projects = parse_projects(sections["projects"])
        print(json.dumps([project.model_dump() for project in projects], indent=2))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: python -m scripts.inspect_resume <resume.pdf>")
    main(sys.argv[1])
