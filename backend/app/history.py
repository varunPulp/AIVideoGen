"""Show recent local AI Video Agent records."""

from database import initialize_database, recent_scripts


def main() -> None:
    initialize_database()
    records = recent_scripts()
    if not records:
        print("No scripts have been saved yet.")
        return

    print("Recent scripts:\n")
    for record in records:
        print(f"ID: {record['id']}")
        print(f"Topic: {record['topic']}")
        print(f"Status: {record['approval_status']}")
        print(f"Video: {record['video_path'] or 'not rendered'}")
        print(f"Created: {record['created_at']}\n")


if __name__ == "__main__":
    main()
