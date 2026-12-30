
import os
import json
from datetime import datetime
from zoneinfo import ZoneInfo

from dotenv import load_dotenv
from groq import Groq

load_dotenv()


def generate_meeting_agenda(
    title: str,
    description: str,
    duration_minutes: int,
    participant_count: int
) -> str:

    api_key = os.getenv("GROQ_API_KEY")
    model = os.getenv("GROQ_MODEL")

    if not api_key or not model:
        raise ValueError("Groq configuration is missing")

    client = Groq(api_key=api_key)

    prompt = f"""
    You are an experienced AI meeting assistant.

    Generate a professional meeting agenda.

    Meeting details:
    - Title: {title}
    - Description: {description or "Not provided"}
    - Duration: {duration_minutes} minutes
    - Participants: {participant_count}

    Requirements:
    1. Include a clear meeting objective.
    2. Create time-based agenda items.
    3. Total agenda time must equal meeting duration.
    4. Include expected outcomes.
    5. Return readable Markdown.
    """

    try:
        response = client.chat.completions.create(
            model=model,
            messages=[
                {
                    "role": "system",
                    "content": "You are a professional AI meeting assistant."
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            temperature=0.3,
            max_tokens=1200
        )

        return response.choices[0].message.content

    finally:
        client.close()


def parse_meeting_request(message: str, timezone: str) -> dict:

    api_key = os.getenv("GROQ_API_KEY")
    model = os.getenv("GROQ_MODEL")

    if not api_key or not model:
        raise ValueError("Groq configuration is missing")

    if not message or not message.strip():
        raise ValueError("Meeting request cannot be empty")

    # 1. Validate timezone
    try:
        user_timezone = ZoneInfo(timezone)
    except Exception:
        raise ValueError(f"Invalid timezone: {timezone}")

    current_time = datetime.now(user_timezone)

    # 2. Initialize Groq client
    client = Groq(api_key=api_key)

    # 3. Build extraction prompt
    prompt = f"""
You are an AI meeting scheduling assistant.

Current date and time: {current_time.isoformat()}
User timezone: {timezone}

User request:
{message}

Extract the meeting requirements from the user request.

Return exactly one valid JSON object with these fields:

{{
    "title": "Meeting title",
    "description": "Meeting description",
    "participants": ["rahul2@gmail.com", "Priya Singh"],
    "duration_minutes": 30,
    "preferred_date": "YYYY-MM-DD or null",
    "preferred_time": "HH:MM or null",
    "timezone": "{timezone}"
}}

STRICT RULES:

1. Never invent participant names or email addresses.
2. Extract participant names exactly as provided.
3. Preserve email addresses exactly as provided.
4. Never convert an email address into a person's name.
5. Never guess participant identity.
6. Participants must always be a JSON array of strings.
7. If no participants are mentioned, return an empty array.
8. Duration must be an integer.
9. If duration is missing, use 30 minutes.
10. Use YYYY-MM-DD for dates.
11. Use 24-hour HH:MM for times.
12. If date or time is missing, return null.
13. Resolve relative dates using the current date and time.
14. Never assume a date or time that the user did not specify.
15. Keep the description concise.
16. Return JSON only. Do not include markdown or explanations.
17. Include every required JSON field.
"""

    try:
        # 4. Generate structured JSON response
        response = client.chat.completions.create(
            model=model,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You extract meeting requirements. "
                        "Return only one compact, valid JSON object. "
                        "Never include explanations or markdown."
                    )
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            temperature=0,
            max_tokens=2048,
            response_format={
                "type": "json_object"
            }
        )

        # 5. Extract response content
        content = response.choices[0].message.content

        if not content:
            raise ValueError("Groq returned an empty response")

        # 6. Parse JSON
        try:
            result = json.loads(content)
        except json.JSONDecodeError as exc:
            raise ValueError(
                f"Groq returned invalid JSON: {content}"
            ) from exc

        # 7. Validate required fields
        required_fields = [
            "title",
            "description",
            "participants",
            "duration_minutes",
            "preferred_date",
            "preferred_time",
            "timezone"
        ]

        for field in required_fields:
            if field not in result:
                raise ValueError(
                    f"Missing required AI response field: {field}"
                )

        if not isinstance(result["participants"], list):
            raise ValueError(
                "AI response participants must be a list"
            )

        if not isinstance(result["duration_minutes"], int):
            raise ValueError(
                "Meeting duration must be an integer"
            )

        if result["duration_minutes"] <= 0:
            raise ValueError(
                "Meeting duration must be greater than zero"
            )

        # 8. Preserve the user's timezone
        result["timezone"] = timezone

        return result

    finally:
        client.close()
