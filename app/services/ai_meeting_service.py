import json
import uuid
from datetime import datetime, timedelta, timezone
from threading import Lock
from zoneinfo import ZoneInfo

from app.ai_scheduler import parse_meeting_request
from app.services.user_service import resolve_participant_names
from app.services.availability_service import check_availability
from app.models.pending_meeting_request import PendingMeetingRequest
from app.services.meeting_service import create_meeting
from config.database import DB

_confirmation_lock = Lock()


def process_ai_meeting_request(
    message: str,
    timezone_name: str,
    organizer_id: int
):
    # 1. Extract meeting requirements using Groq
    requirements = parse_meeting_request(
        message=message,
        timezone=timezone_name
    )

    # 2. Resolve participant names into database users
    participant_result = resolve_participant_names(
    requirements["participants"]
)
    # Handle duplicate names
    if participant_result["ambiguities"]:
        return {
        "status": "needs_clarification",
        "message": "Multiple users have the same name. Please select the correct participants.",
        "ambiguities": participant_result["ambiguities"]
    }
    # Handle users not found
    if participant_result["missing_users"]:
        return {
        "status": "users_not_found",
        "message": "Some participants could not be found.",
        "missing_users": participant_result["missing_users"]
    }
    participants = participant_result["participants"]

    participant_ids = [
    participant["user_id"]
    for participant in participants]

    # 3. Include organizer in availability checks
    all_user_ids = list(set(participant_ids + [organizer_id]))

    # 4. Check whether date and time are provided
    preferred_date = requirements.get("preferred_date")
    preferred_time = requirements.get("preferred_time")

    if not preferred_date or not preferred_time:
        return {
            "status": "needs_clarification",
            "message": "Please provide a specific meeting date and time.",
            "meeting_requirements": requirements,
            "participants": participants
        }

    # 5. Convert requested local time into UTC
    local_timezone = ZoneInfo(timezone_name)

    local_start = datetime.strptime(
        f"{preferred_date} {preferred_time}",
        "%Y-%m-%d %H:%M"
    ).replace(tzinfo=local_timezone)

    start_time_utc = local_start.astimezone(timezone.utc)

    duration = requirements["duration_minutes"]

    end_time_utc = start_time_utc + timedelta(minutes=duration)

    # 6. Check availability
    availability = check_availability(
        user_ids=all_user_ids,
        start_time_utc=start_time_utc,
        end_time_utc=end_time_utc
    )

    return {
        "status": (
            "available" if availability["available"]
            else "conflict"
        ),
        "meeting_requirements": requirements,
        "participants": participants,
        "start_time_utc": start_time_utc.isoformat(),
        "end_time_utc": end_time_utc.isoformat(),
        "availability": availability
    }



def prepare_ai_meeting_request(
    message: str,
    timezone_name: str,
    organizer_id: int
):
    # 1. Process the AI scheduling request
    result = process_ai_meeting_request(
        message=message,
        timezone_name=timezone_name,
        organizer_id=organizer_id
    )

    # 2. Do not save requests with conflicts or missing details
    if result["status"] != "available":
        return result

    requirements = result["meeting_requirements"]
    participants = result["participants"]

    # 3. Generate a unique request ID
    request_id = str(uuid.uuid4())

    # 4. Calculate expiration time (15 minutes)
    expires_at = datetime.now(timezone.utc) + timedelta(minutes=15)

    # 5. Prepare participant IDs
    participant_ids = [
        participant["user_id"]
        for participant in participants
    ]

    # 6. Save the proposed meeting
    pending_request = PendingMeetingRequest.create({
        "request_id": request_id,
        "title": requirements.get("title") or "Meeting",
        "description": requirements.get("description") or "",
        "start_time_utc": datetime.fromisoformat(
            result["start_time_utc"]
        ).replace(tzinfo=None),
        "end_time_utc": datetime.fromisoformat(
            result["end_time_utc"]
        ).replace(tzinfo=None),
        "organizer_id": organizer_id,
        "participant_ids": json.dumps(participant_ids),
        "status": "pending",
        "expires_at": expires_at.replace(tzinfo=None)
    })

    # 7. Return meeting preview for user confirmation
    return {
        "status": "awaiting_confirmation",
        "request_id": request_id,
        "expires_at": expires_at.isoformat(),
        "meeting_preview": {
            "title": requirements.get("title") or "Meeting",
            "description": requirements.get("description"),
            "start_time_utc": result["start_time_utc"],
            "end_time_utc": result["end_time_utc"],
            "organizer_id": organizer_id,
            "participants": participants
        }
    }



def confirm_ai_meeting_request(request_id: str, confirmed: bool):
    with _confirmation_lock:
        return _confirm_ai_meeting_request(request_id, confirmed)


def _confirm_ai_meeting_request(request_id: str, confirmed: bool):
    expired = False

    with DB.transaction():

        # 1. Find the pending request
        pending_request = (
            PendingMeetingRequest
            .where("request_id", request_id)
            .first()
        )

        if not pending_request:
            raise ValueError("Meeting request not found")

        # 2. Check expiration
        expires_at = pending_request.expires_at

        if isinstance(expires_at, str):
            expires_at = datetime.fromisoformat(expires_at)

        if expires_at.tzinfo is not None:
            expires_at = expires_at.astimezone(
                timezone.utc
            ).replace(tzinfo=None)

        now = datetime.now(timezone.utc).replace(tzinfo=None)

        if expires_at <= now:

            PendingMeetingRequest.where(
                "request_id", request_id
            ).where(
                "status", "pending"
            ).update({
                "status": "expired"
            })

            expired = True

        else:

            # 3. Handle rejection atomically
            if not confirmed:

                updated = (
                    PendingMeetingRequest
                    .where("request_id", request_id)
                    .where("status", "pending")
                    .update({"status": "rejected"})
                )

                if updated != 1:
                    raise ValueError(
                        "Meeting request is already being processed or completed"
                    )

                result = {
                    "status": "rejected",
                    "message": "Meeting request rejected. No meeting was created."
                }

            else:

                # 4. Atomically claim the request
                claimed = (
                    PendingMeetingRequest
                    .where("request_id", request_id)
                    .where("status", "pending")
                    .update({"status": "processing"})
                )

                if claimed != 1:
                    raise ValueError(
                        "Meeting request is already being processed or completed"
                    )

                # 5. Fetch the claimed request
                pending_request = (
                    PendingMeetingRequest
                    .where("request_id", request_id)
                    .first()
                )

                # 6. Convert stored UTC times
                start_time = pending_request.start_time_utc
                end_time = pending_request.end_time_utc

                if isinstance(start_time, str):
                    start_time = datetime.fromisoformat(start_time)

                if isinstance(end_time, str):
                    end_time = datetime.fromisoformat(end_time)

                if start_time.tzinfo is None:
                    start_time = start_time.replace(
                        tzinfo=timezone.utc
                    )
                else:
                    start_time = start_time.astimezone(timezone.utc)

                if end_time.tzinfo is None:
                    end_time = end_time.replace(
                        tzinfo=timezone.utc
                    )
                else:
                    end_time = end_time.astimezone(timezone.utc)

                # 7. Restore participant IDs
                participant_ids = json.loads(
                    pending_request.participant_ids
                )

                # 8. Create the actual meeting
                # Availability is checked again.
                meeting = create_meeting({
                    "title": pending_request.title,
                    "description": pending_request.description,
                    "start_time_utc": start_time,
                    "end_time_utc": end_time,
                    "created_by": pending_request.organizer_id,
                    "participant_ids": participant_ids
                })

                # 9. Mark request as confirmed
                pending_request.status = "confirmed"
                pending_request.save()

                result = {
                    "status": "confirmed",
                    "message": "Meeting successfully created",
                    "meeting_id": meeting.id,
                    "meeting_title": meeting.title
                }

    # Raise outside the transaction so the expired status commits.
    if expired:
        raise ValueError("Meeting confirmation request has expired")

    return result
