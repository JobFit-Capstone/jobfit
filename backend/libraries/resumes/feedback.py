"""Observable strengths and editing suggestions from parsed resume sections."""

import re

from dtos.feedback_dtos import ResumeFeedback, ResumeFinding
from libraries.resumes.sections import BULLETS, match_heading
from libraries.scoring.similarity import tfidf_score

ACTION = re.compile(
    r"\b(?:built|developed|designed|created|implemented|led|managed|automated|"
    r"improved|delivered|analyzed|tested|deployed|maintained|migrated|used|"
    r"reduced|increased|processed|configured|integrated|optimized|trained|"
    r"wrote|launched|resolved|supported|coordinated|produced)\b", re.I,
)
VAGUE = re.compile(r"^(?:helped with|responsible for|worked on|assisted with)\b", re.I)
OUTCOME = re.compile(
    r"\b\d[\d,.]*\s*\+?\s*(?:%|users?\b|hours?\b|minutes?\b|seconds?\b|"
    r"customers?\b|records?\b|job postings?\b|jobs?\b|endpoints?\b|products?\b|tables?\b|requests?\b)",
    re.I,
)


def _complete_bullets(lines: list[str]) -> list[str]:
    """Keep wrapped PDF bullet lines together, stopping at the next entry."""
    result: list[str] = []
    current: list[str] = []
    for line in lines:
        line = line.strip()
        if not line:
            continue
        bullet = line.startswith(tuple(BULLETS))
        entry = (
            " | " in line or match_heading(line) is not None
            or re.search(r"(?:19|20)\d{2}(?:\s*[-–—]\s*(?:Present|(?:19|20)\d{2}))?$", line)
            or (len(line.split()) <= 8 and line.istitle() and not ACTION.match(line))
        )
        if bullet or entry:
            if current:
                result.append(" ".join(current))
                current = []
            if bullet:
                current = [line]
        elif current:
            current.append(line)
        elif ACTION.match(line) or VAGUE.match(line):
            current = [line]
    if current:
        result.append(" ".join(current))
    return result


def resume_feedback(sections: dict[str, list[str]], posting: str = "") -> ResumeFeedback:
    feedback = ResumeFeedback()
    examples = _complete_bullets(sections.get("experience", [])) + _complete_bullets(sections.get("projects", []))
    actions = [line for line in examples if ACTION.match(line.lstrip(" " + "".join(BULLETS)))]
    def relevant(lines: list[str]) -> str | None:
        # Prefer wording relevant to this posting; ties retain resume order.
        return max(lines, key=lambda line: tfidf_score(line, posting)) if posting and lines else next(iter(lines), None)

    outcome = relevant([line for line in actions if OUTCOME.search(line)])
    if outcome:
        feedback.strengths.append(ResumeFinding(
            title="Concrete contribution",
            message="This bullet states your contribution and gives its scale or outcome.",
            evidence=outcome,
        ))
    elif sections.get("skills"):
        feedback.strengths.append(ResumeFinding(
            title="Easy-to-find skills",
            message="Your dedicated Skills section makes relevant tools easy to find.",
            evidence=sections["skills"][0],
        ))

    vague = relevant([line for line in examples if VAGUE.match(line.lstrip(" " + "".join(BULLETS)))])
    if vague:
        feedback.improvements.append(ResumeFinding(
            title="Clarify your contribution",
            message="Name what you did, what you worked on, and the result or audience if known.",
            evidence=vague,
        ))
    opportunity = relevant([line for line in actions if not OUTCOME.search(line)])
    if opportunity:
        feedback.improvements.append(ResumeFinding(
            title="Strong start, but add an outcome",
            message="The action is clear. Add a result, scale, or audience you can substantiate; otherwise keep the claim as it is.",
            evidence=opportunity,
        ))
    if not examples:
        feedback.improvements.append(ResumeFinding(
            title="Make your experience easy to find",
            message="Put relevant examples under a clear Experience or Projects heading and describe what you did.",
        ))
    if not sections.get("skills"):
        feedback.improvements.append(ResumeFinding(
            title="Make skills easy to scan",
            message="Consider a clearly labeled Skills section for relevant tools you can demonstrate.",
        ))
    return feedback
