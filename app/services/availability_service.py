
from datetime import datetime, date, timezone, timedelta
from zoneinfo import ZoneInfo

from app.models.user import User
from app.models.meeting import Meeting
from app.models.leave import Leave
from app.models.participant import Participant


def normalize_utc(value):
    """Convert database datetime into timezone-aware UTC."""

    if isinstance(value, str):
        value = datetime.fromisoformat(value)

    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)

    return value.astimezone(timezone.utc)


def parse_date(value):
    if isinstance(value, date):
        return value

    return date.fromisoformat(str(value)[:10])


def check_availability(
    user_ids: list[int],
    start_time_utc: datetime,
    end_time_utc: datetime
):
    start_time_utc = normalize_utc(start_time_utc)
    end_time_utc = normalize_utc(end_time_utc)

    conflicts = []

    # Load existing records
    all_meetings = Meeting.all()
    all_participants = Participant.all()

    for user_id in user_ids:

        user = User.find(user_id)

        if not user:
            raise ValueError(f"User {user_id} not found")

        # --------------------------------
        # 1. Check approved leaves
        # --------------------------------

        user_timezone = ZoneInfo(user.timezone or "UTC")

        local_start = start_time_utc.astimezone(user_timezone)
        local_end = end_time_utc.astimezone(user_timezone)

        leaves = (
            Leave
            .where("user_id", user_id)
            .where("status", "approved")
            .get()
        )

        for leave in leaves:

            leave_start = parse_date(leave.start_date)
            leave_end = parse_date(leave.end_date)

            if (
                leave_start <= local_end.date()
                and leave_end >= local_start.date()
            ):
                conflicts.append({
                    "user_id": user_id,
                    "type": "approved_leave",
                    "reason": "User has approved leave",
                    "start_date": str(leave_start),
                    "end_date": str(leave_end)
                })

        # --------------------------------
        # 2. Check existing meetings
        # --------------------------------

        for meeting in all_meetings:

            if meeting.status != "scheduled":
                continue

            # Check whether user is organizer
            is_creator = meeting.created_by == user_id

            # Check whether user is a participant
            is_participant = any(
                p.meeting_id == meeting.id
                and p.user_id == user_id
                for p in all_participants
            )

            if not is_creator and not is_participant:
                continue

            existing_start = normalize_utc(
                meeting.start_time_utc
            )

            existing_end = normalize_utc(
                meeting.end_time_utc
            )

            # Standard interval overlap condition
            if (
                existing_start < end_time_utc
                and existing_end > start_time_utc
            ):
                conflicts.append({
                    "user_id": user_id,
                    "type": "meeting_overlap",
                    "reason": "User has another scheduled meeting",
                    "meeting_id": meeting.id
                })

    return {
        "available": len(conflicts) == 0,
        "conflicts": conflicts
    }
