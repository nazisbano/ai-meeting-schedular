
from datetime import timezone

from app.models.meeting import Meeting
from app.models.user import User
from app.models.participant import Participant

from app.services.availability_service import check_availability


def create_meeting(data: dict):

    organizer_id = data["created_by"]
    participant_ids = data.get("participant_ids", [])

    # Include organizer in availability check
    all_user_ids = [organizer_id] + participant_ids

    # Check availability before creating meeting
    availability = check_availability(
        user_ids=all_user_ids,
        start_time_utc=data["start_time_utc"],
        end_time_utc=data["end_time_utc"]
    )

    if not availability["available"]:
        raise ValueError({
            "message": "Meeting participants have conflicts",
            "conflicts": availability["conflicts"]
        })

    # Convert times to naive UTC for database storage
    data["start_time_utc"] = (
        data["start_time_utc"]
        .astimezone(timezone.utc)
        .replace(tzinfo=None)
    )

    data["end_time_utc"] = (
        data["end_time_utc"]
        .astimezone(timezone.utc)
        .replace(tzinfo=None)
    )

    # Remove participant IDs before inserting meeting
    data.pop("participant_ids", None)

    data["status"] = "scheduled"

    meeting = Meeting.create(data)

    # Add participants
    for user_id in participant_ids:
        Participant.create({
            "meeting_id": meeting.id,
            "user_id": user_id,
            "status": "invited"
        })

    return meeting


def get_all_meetings():
    return Meeting.all().all()


def get_meeting_by_id(meeting_id: int):
    return Meeting.find(meeting_id)


def cancel_meeting(meeting_id: int):
    meeting = Meeting.find(meeting_id)

    if not meeting:
        return None

    meeting.status = "cancelled"
    meeting.save()

    return meeting
