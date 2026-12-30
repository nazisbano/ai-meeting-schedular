
from app.models.meeting import Meeting
from app.models.user import User
from app.models.participant import Participant


def add_participant(meeting_id: int, user_id: int):

    # Check whether meeting exists
    meeting = Meeting.find(meeting_id)

    if not meeting:
        raise ValueError("Meeting not found")

    # Check whether user exists
    user = User.find(user_id)

    if not user:
        raise ValueError("User not found")

    # Prevent duplicate participants
    existing = (
        Participant
        .where("meeting_id", meeting_id)
        .where("user_id", user_id)
        .first()
    )

    if existing:
        raise ValueError("User is already a participant")

    participant = Participant.create({
        "meeting_id": meeting_id,
        "user_id": user_id,
        "status": "invited"
    })

    return participant


def get_meeting_participants(meeting_id: int):

    meeting = Meeting.find(meeting_id)

    if not meeting:
        raise ValueError("Meeting not found")

    return (
        Participant
        .where("meeting_id", meeting_id)
        .get()
    )


def remove_participant(meeting_id: int, user_id: int):

    participant = (
        Participant
        .where("meeting_id", meeting_id)
        .where("user_id", user_id)
        .first()
    )

    if not participant:
        raise ValueError("Participant not found")

    participant.delete()

    return True
