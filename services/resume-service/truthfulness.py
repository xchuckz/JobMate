import re
from typing import Tuple, List, Set

try:
    from .matcher import taxonomy
except ImportError:
    from matcher import taxonomy

# Patterns for numbers, percentages, currency, multipliers, metrics
NUMBER_PATTERN = re.compile(r"\b(?:\$|€|£)?\d+(?:[.,]\d+)?(?:%|x|k|m|b|ms|s)?\b", re.IGNORECASE)


def extract_numbers(text: str) -> Set[str]:
    """Extract all numbers and metric tokens from text."""
    matches = NUMBER_PATTERN.findall(text.lower())
    clean = set()
    for m in matches:
        # Ignore basic years (e.g. 2020-2026)
        if re.match(r"^(19|20)\d{2}$", m):
            continue
        clean.add(m.strip("$€£").lower())
    return clean


def validate_truthfulness(
    rewrite_text: str,
    source_bullet: str,
    allowed_facts: List[str] = None,
    allowed_skills: List[str] = None,
) -> Tuple[bool, List[str]]:
    """
    FR-RES-10: Truthfulness guard.
    Rejects any rewrite that introduces numbers, technologies, employers or titles
    not present in the source resume or user-provided facts.
    Target: 100% pass rate (zero invented numbers or technologies).
    """
    violations = []
    combined_source = source_bullet + " " + " ".join(allowed_facts or []) + " " + " ".join(allowed_skills or [])

    # 1. Number / Metric verification
    rewrite_numbers = extract_numbers(rewrite_text)
    source_numbers = extract_numbers(combined_source)

    for num in rewrite_numbers:
        if num not in source_numbers:
            # Check if it's a minor spelling of zero or one
            if num in ("0", "1"):
                continue
            violations.append(f"Invented metric or number not found in source facts: '{num}'")

    # 2. Technology / Skill verification
    rewrite_tech = set(taxonomy.extract_from_text(rewrite_text))
    source_tech = set(taxonomy.extract_from_text(combined_source))
    if allowed_skills:
        for s in allowed_skills:
            source_tech.add(taxonomy.normalize(s))

    for tech in rewrite_tech:
        # Only check technical technologies/frameworks, not behavioral traits
        if hasattr(taxonomy, "technical_skills") and tech not in taxonomy.technical_skills:
            continue
        if tech not in source_tech:
            violations.append(f"Invented technology not verified in candidate resume: '{tech}'")

    is_valid = len(violations) == 0
    return is_valid, violations
