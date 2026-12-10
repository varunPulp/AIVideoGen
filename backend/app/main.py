"""First safe starting point for the AI Video Agent backend."""

from config import settings
from brand_checker import check_script
from database import count_scripts, initialize_database, save_feedback, save_script, topic_already_used, update_script_status
from gemini_service import generate_script_with_gemini
from script_generator import create_script, script_as_json
from video_renderer import render_storyboard


def main() -> None:
    initialize_database()
    print("AI Video Agent backend is starting...")
    print("Security check: showing credential presence only:")
    for name, configured in settings.security_summary().items():
        print(f"- {name}: {'yes' if configured else 'no'}")

    topic = input("\nWhat should the video be about? ").strip()
    if not topic:
        print("No topic entered. Please try again.")
        return

    if topic_already_used(topic):
        print("This exact topic already exists in your local history.")
        continue_anyway = input("Continue anyway? [y/N] ").strip().lower()
        if continue_anyway != "y":
            print("Cancelled to avoid repeating a previous topic.")
            return

    script = None
    if settings.gemini_api_key:
        try:
            script = generate_script_with_gemini(topic, settings)
            print("\nGemini draft:\n")
            print(script_as_json(script))
        except Exception as error:
            print(f"Gemini was not used: {error}")
            print("Falling back to the local mock generator.\n")

    if script is None:
        script = create_script(topic)
        print("\nLocal structured draft:\n")
        print(script_as_json(script))

    result = check_script(script)
    print("\nBrand check:")
    for check in result.checks:
        print(f"- PASS: {check}")
    for warning in result.warnings:
        print(f"- WARNING: {warning}")
    print(f"Overall status: {'APPROVED' if result.approved else 'NEEDS REVIEW'}")

    script_id = save_script(script, result.approved)
    print(f"Saved script record: {script_id}")

    if result.approved:
        decision = input("\nApprove [a], reject with feedback [r], or cancel [c]? ").strip().lower()
        if decision == "a":
            update_script_status(script_id, "APPROVED")
            should_render = input("Render a local storyboard MP4? [y/N] ").strip().lower()
            if should_render != "y":
                print("Approved script saved without rendering.")
                print(f"SQLite records stored: {count_scripts()}")
                return
            update_script_status(script_id, "RENDERING")
            output_path = render_storyboard(script)
            update_script_status(script_id, "COMPLETED", output_path)
            print(f"Local video saved to: {output_path}")
        elif decision == "r":
            feedback = input("What should be changed? ").strip()
            if feedback:
                save_feedback(script_id, feedback)
                update_script_status(script_id, "REJECTED")
                print("Feedback saved. The script was not rendered.")
            else:
                update_script_status(script_id, "CANCELLED")
                print("No feedback entered; script cancelled.")
        else:
            update_script_status(script_id, "CANCELLED")
            print("Script cancelled before rendering.")

    print(f"SQLite records stored: {count_scripts()}")


if __name__ == "__main__":
    main()
