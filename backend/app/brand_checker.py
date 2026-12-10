"""Small local content-safety and brand checker for the first MVP."""

from dataclasses import dataclass
from pathlib import Path

from script_generator import VideoScript


@dataclass
class BrandCheckResult:
    approved: bool
    checks: list[str]
    warnings: list[str]


def load_forbidden_terms(guidelines_path: Path) -> list[str]:
    """Read bullet points beneath the Forbidden terms heading."""
    if not guidelines_path.exists():
        return []

    in_section = False
    terms: list[str] = []
    for raw_line in guidelines_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if line.lower() == "## forbidden terms":
            in_section = True
            continue
        if in_section and line.startswith("## "):
            break
        if in_section and line.startswith("-"):
            term = line[1:].strip().lower()
            if term:
                terms.append(term)
    return terms


def check_script(
    script: VideoScript,
    guidelines_path: Path | None = None,
) -> BrandCheckResult:
    """Run simple rules locally; later this can use an AI evaluator."""
    full_text = " ".join(
        [script.title, script.hook, script.call_to_action]
        + [scene.narration + " " + scene.visual for scene in script.scenes]
    ).lower()

    checks = [
        "The script has a clear title.",
        "The script contains a hook.",
        "The script has at least one scene.",
        "The script has a call to action.",
    ]
    warnings: list[str] = []

    if not script.title.strip():
        warnings.append("The title is empty.")
    if not script.hook.strip():
        warnings.append("The hook is empty.")
    if not script.scenes:
        warnings.append("The script has no scenes.")
    if not script.call_to_action.strip():
        warnings.append("The call to action is empty.")

    if guidelines_path is None:
        guidelines_path = Path(__file__).resolve().parents[1] / "skills" / "brand_guidelines.md"
    for forbidden_term in load_forbidden_terms(guidelines_path):
        if forbidden_term in full_text:
            warnings.append(f"Review forbidden wording: {forbidden_term!r}.")

    return BrandCheckResult(
        approved=not warnings,
        checks=checks,
        warnings=warnings,
    )
