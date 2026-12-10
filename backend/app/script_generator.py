"""Local mock script generator used before connecting an AI API."""

from dataclasses import asdict, dataclass
import json


@dataclass
class Scene:
    number: int
    narration: str
    visual: str
    duration_seconds: int


@dataclass
class VideoScript:
    topic: str
    title: str
    hook: str
    scenes: list[Scene]
    call_to_action: str


def create_script(topic: str) -> VideoScript:
    """Create a predictable sample script from a topic."""
    clean_topic = topic.strip()
    return VideoScript(
        topic=clean_topic,
        title=f"3 Simple Ideas About {clean_topic}",
        hook=f"What if understanding {clean_topic} could become simple in 30 seconds?",
        scenes=[
            Scene(1, f"Let us quickly understand {clean_topic}.", "Clean title animation with modern graphics.", 5),
            Scene(2, f"The first important idea is the basic meaning of {clean_topic}.", "Simple animated explanation with icons.", 8),
            Scene(3, f"The second idea is how {clean_topic} can help in everyday life.", "Person demonstrating the idea in a bright workspace.", 8),
            Scene(4, f"The final idea is to start with one small practical step.", "Confident person taking action with an optimistic camera move.", 6),
        ],
        call_to_action=f"Follow for more simple explanations about {clean_topic}.",
    )


def script_as_json(script: VideoScript) -> str:
    """Convert the script into readable JSON for later APIs and databases."""
    return json.dumps(asdict(script), indent=2)
