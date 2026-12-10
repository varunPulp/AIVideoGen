"""Optional Gemini integration.

The API key is read from configuration and is never printed or returned.
"""

import json

from config import Settings
from script_generator import Scene, VideoScript


def generate_script_with_gemini(topic: str, settings: Settings) -> VideoScript:
    if not settings.gemini_api_key:
        raise RuntimeError("GEMINI_API_KEY is not configured.")

    # Import only when the real integration is requested. This keeps mock mode
    # usable even before the SDK is installed.
    from google import genai

    client = genai.Client(api_key=settings.gemini_api_key)
    prompt = f"""Create a short social video script about: {topic}

Return JSON only, with exactly this structure:
{{
  "topic": "{topic}",
  "title": "...",
  "hook": "...",
  "scenes": [
    {{"number": 1, "narration": "...", "visual": "...", "duration_seconds": 5}}
  ],
  "call_to_action": "..."
}}

Create exactly four scenes. Do not wrap the JSON in Markdown code fences.

Use a friendly, clear tone. Do not make guaranteed claims or include private information.
"""
    response = client.models.generate_content(
        model=settings.gemini_model,
        contents=prompt,
    )
    raw_text = response.text or ""
    if not raw_text.strip():
        raise RuntimeError("Gemini returned no text.")

    cleaned = raw_text.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.replace("```json", "", 1).replace("```", "", 1).strip()

    try:
        data = json.loads(cleaned)
        scenes = [Scene(**scene) for scene in data["scenes"]]
        return VideoScript(
            topic=data["topic"],
            title=data["title"],
            hook=data["hook"],
            scenes=scenes,
            call_to_action=data["call_to_action"],
        )
    except (KeyError, TypeError, ValueError, json.JSONDecodeError) as error:
        raise RuntimeError("Gemini returned an invalid script format.") from error
