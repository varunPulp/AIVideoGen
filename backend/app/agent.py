"""Small, explainable engine selector based on the installed motion skills."""

from dataclasses import dataclass


@dataclass(frozen=True)
class AgentDecision:
    engine: str
    reason: str
    creative_direction: str


def choose_engine(prompt: str) -> AgentDecision:
    text = prompt.lower()
    onetake_words = ("one continuous", "one take", "continuous camera", "never cut", "carry into", "seamless transition")
    hyperframes_words = ("hyperframes", "html timeline", "kinetic typography", "data visualization", "chart", "captions")
    huashu_words = ("huashu", "launch film", "product launch", "premium cinematic", "explainer", "motion graphics")

    if any(word in text for word in onetake_words):
        return AgentDecision("onetake", "The prompt asks for one continuous camera and visual continuity between beats.", "Design a single composition where each beat grows from the previous beat; avoid slide-like scene swaps.")
    if any(word in text for word in hyperframes_words):
        return AgentDecision("hyperframes", "The prompt fits a deterministic HTML timeline or information-led motion video.", "Use timed clips, readable text, stable composition IDs, and a paused timeline.")
    if any(word in text for word in huashu_words):
        return AgentDecision("huashu", "The prompt asks for a polished launch or explainer film with a strong motion language.", "Build a hook, rising energy, a reveal, and a clear landing with product-specific visuals.")
    return AgentDecision("huashu", "No engine was named, so the launch-film skill is the best default for a general product video.", "Start with a strong hook, use varied shot scale, and make the ending carry the product message.")
