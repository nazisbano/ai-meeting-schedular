
from fastapi import FastAPI, HTTPException
from config.database import DB, ensure_meetings_columns
from fastapi import FastAPI
from app.schemas import MeetingConfirmationRequest, UserCreate, UserResponse
from app.services.user_service import (
    create_user,
    get_all_users,
    get_user_by_id,
)
from app.schemas import MeetingCreate, MeetingResponse
from app.services.ai_meeting_service import process_ai_meeting_request
from app.services.meeting_service import (
    create_meeting,
    get_all_meetings,
    get_meeting_by_id,
    cancel_meeting,
)
from app.schemas import ParticipantCreate, ParticipantResponse
from app.services.participant_service import (
    add_participant,
    get_meeting_participants,
    remove_participant
)
from app.services.ai_meeting_service import prepare_ai_meeting_request
from app.schemas import (
    LeaveCreate,
    LeaveResponse,
    LeaveStatusUpdate
)

from app.services.leave_service import (
    apply_leave,
    get_user_leaves,
    get_all_leaves,
    update_leave_status
)
from app.schemas import (
    TimezoneConvertRequest,
    TimezoneConvertResponse
)
from app.schemas import AvailabilityCheckRequest
from app.ai_scheduler import generate_meeting_agenda
from app.schemas import AgendaRequest
from app.services.availability_service import (
    check_availability
)
from app.services.ai_meeting_service import confirm_ai_meeting_request
from app.ai_scheduler import parse_meeting_request
from app.schemas import SchedulePromptRequest

from app.timezones import convert_to_utc
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
from contextlib import asynccontextmanager
from datetime import datetime, timezone


@asynccontextmanager
async def lifespan(_app: FastAPI):
    ensure_meetings_columns()
    yield


app = FastAPI(title="AI Meeting Scheduler", lifespan=lifespan)

@app.get("/")
def root():
    return {"message": "AI Meeting Scheduler running"}

@app.post("/users", response_model=UserResponse, status_code=201)
def create_user_api(payload: UserCreate):
    try:
        user = create_user(payload.model_dump())
        return user

    except ValueError as exc:
        raise HTTPException(
            status_code=409,
            detail=str(exc),
        )

@app.get("/users")
def list_users():
    users = get_all_users()
    return users

@app.get("/users/{user_id}", response_model=UserResponse)
def get_user(user_id: int):
    user = get_user_by_id(user_id)

    if not user:
        raise HTTPException(
            status_code=404,
            detail="User not found",
        )

    return user

def normalize_utc(value: datetime | str | None) -> datetime | None:
    if value is None:
        return None

    if isinstance(value, str):
        value = datetime.fromisoformat(value)

    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)

    return value.astimezone(timezone.utc)


def meeting_to_dict(meeting):
    return {
        "id": meeting.id,
        "title": meeting.title,
        "description": meeting.description,
        "start_time_utc": normalize_utc(meeting.start_time_utc),
        "end_time_utc": normalize_utc(meeting.end_time_utc),
        "created_by": meeting.created_by,
        "status": meeting.status,
    }



@app.post("/meetings", response_model=MeetingResponse, status_code=201)
def create_meeting_api(payload: MeetingCreate):

    try:
        meeting = create_meeting(payload.model_dump())

        return meeting_to_dict(meeting)

    except ValueError as exc:

        detail = exc.args[0]

        if isinstance(detail, dict):
            raise HTTPException(
                status_code=409,
                detail=detail
            )

        raise HTTPException(
            status_code=400,
            detail=str(exc)
        )


@app.get("/meetings")
def list_meetings():

    meetings = get_all_meetings()

    return [
        meeting_to_dict(meeting)
        for meeting in meetings
    ]


@app.get(
    "/meetings/{meeting_id}",
    response_model=MeetingResponse
)
def get_meeting(meeting_id: int):

    meeting = get_meeting_by_id(meeting_id)

    if not meeting:
        raise HTTPException(
            status_code=404,
            detail="Meeting not found"
        )

    return meeting_to_dict(meeting)


@app.patch("/meetings/{meeting_id}/cancel")
def cancel_meeting_api(meeting_id: int):

    meeting = cancel_meeting(meeting_id)

    if not meeting:
        raise HTTPException(
            status_code=404,
            detail="Meeting not found"
        )

    return meeting_to_dict(meeting)



@app.post(
    "/meetings/{meeting_id}/participants",
    response_model=ParticipantResponse,
    status_code=201
)
def add_participant_api(
    meeting_id: int,
    payload: ParticipantCreate
):
    try:
        participant = add_participant(
            meeting_id,
            payload.user_id
        )

        return {
            "id": participant.id,
            "meeting_id": participant.meeting_id,
            "user_id": participant.user_id,
            "status": participant.status
        }

    except ValueError as exc:
        message = str(exc)

        status_code = 404 if message in [
            "Meeting not found",
            "User not found"
        ] else 409

        raise HTTPException(
            status_code=status_code,
            detail=message
        )


@app.get(
    "/meetings/{meeting_id}/participants",
    response_model=list[ParticipantResponse]
)
def list_participants_api(meeting_id: int):
    try:
        participants = get_meeting_participants(meeting_id)

        return [
            {
                "id": p.id,
                "meeting_id": p.meeting_id,
                "user_id": p.user_id,
                "status": p.status
            }
            for p in participants
        ]

    except ValueError as exc:
        raise HTTPException(
            status_code=404,
            detail=str(exc)
        )


@app.delete("/meetings/{meeting_id}/participants/{user_id}")
def remove_participant_api(
    meeting_id: int,
    user_id: int
):
    try:
        remove_participant(meeting_id, user_id)

        return {
            "message": "Participant removed successfully"
        }

    except ValueError as exc:
        raise HTTPException(
            status_code=404,
            detail=str(exc)
        )


@app.post(
    "/leaves",
    response_model=LeaveResponse,
    status_code=201
)
def apply_leave_api(payload: LeaveCreate):
    try:
        leave = apply_leave(payload.model_dump())

        return {
            "id": leave.id,
            "user_id": leave.user_id,
            "start_date": leave.start_date,
            "end_date": leave.end_date,
            "reason": leave.reason,
            "status": leave.status
        }

    except ValueError as exc:
        raise HTTPException(
            status_code=404,
            detail=str(exc)
        )


@app.get(
    "/users/{user_id}/leaves",
    response_model=list[LeaveResponse]
)
def list_user_leaves_api(user_id: int):
    try:
        leaves = get_user_leaves(user_id)

        return [
            {
                "id": leave.id,
                "user_id": leave.user_id,
                "start_date": leave.start_date,
                "end_date": leave.end_date,
                "reason": leave.reason,
                "status": leave.status
            }
            for leave in leaves
        ]

    except ValueError as exc:
        raise HTTPException(
            status_code=404,
            detail=str(exc)
        )


@app.get(
    "/leaves",
    response_model=list[LeaveResponse]
)
def list_all_leaves_api():
    leaves = get_all_leaves()

    return [
        {
            "id": leave.id,
            "user_id": leave.user_id,
            "start_date": leave.start_date,
            "end_date": leave.end_date,
            "reason": leave.reason,
            "status": leave.status
        }
        for leave in leaves
    ]


@app.patch(
    "/leaves/{leave_id}/status",
    response_model=LeaveResponse
)
def update_leave_status_api(
    leave_id: int,
    payload: LeaveStatusUpdate
):
    try:
        leave = update_leave_status(
            leave_id,
            payload.status
        )

        return {
            "id": leave.id,
            "user_id": leave.user_id,
            "start_date": leave.start_date,
            "end_date": leave.end_date,
            "reason": leave.reason,
            "status": leave.status
        }

    except ValueError as exc:
        raise HTTPException(
            status_code=404,
            detail=str(exc)
        )



@app.post(
    "/timezone/convert",
    response_model=TimezoneConvertResponse
)
def convert_timezone_api(
    payload: TimezoneConvertRequest
):
    if payload.local_datetime.tzinfo is not None:
        raise HTTPException(
            status_code=422,
            detail="Please provide a local datetime without timezone offset"
        )

    try:
        utc_datetime = convert_to_utc(
            payload.local_datetime,
            payload.timezone
        )

    except ZoneInfoNotFoundError:
        raise HTTPException(
            status_code=400,
            detail="Invalid timezone"
        )

    return {
        "utc_datetime": utc_datetime,
        "local_datetime": payload.local_datetime,
        "timezone": payload.timezone
    }


@app.post("/availability/check")
def check_availability_api(
    payload: AvailabilityCheckRequest
):
    try:
        return check_availability(
            user_ids=payload.user_ids,
            start_time_utc=payload.start_time_utc,
            end_time_utc=payload.end_time_utc
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=404,
            detail=str(exc)
        )

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Unable to check meeting availability"
        )

@app.post("/ai/generate-agenda")
def generate_agenda(request: AgendaRequest):

    try:
        agenda = generate_meeting_agenda(
            title=request.title,
            description=request.description,
            duration_minutes=request.duration_minutes,
            participant_count=request.participant_count
        )

        return {
            "success": True,
            "meeting_title": request.title,
            "generated_agenda": agenda
        }

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to generate meeting agenda: {str(e)}"
        )


@app.post("/ai/parse-schedule-request")
def parse_schedule_request(request: SchedulePromptRequest):

    try:
        result = parse_meeting_request(
            message=request.message,
            timezone=request.timezone
        )

        return {
            "success": True,
            "message": "Meeting requirements extracted successfully",
            "meeting_requirements": result
        }

    except ValueError as e:
        raise HTTPException(
            status_code=400,
            detail=str(e)
        )

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"AI scheduling request failed: {str(e)}"
        )

@app.post("/ai/check-schedule")
def check_ai_schedule(request: SchedulePromptRequest):
    try:
        result = process_ai_meeting_request(
            message=request.message,
            timezone_name=request.timezone,
            organizer_id=request.organizer_id
        )

        return {
            "success": True,
            "result": result
        }

    except ValueError as e:
        raise HTTPException(
            status_code=400,
            detail=str(e)
        )

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"AI scheduling failed: {str(e)}"
        )

@app.post("/ai/prepare-schedule")
def prepare_schedule(request: SchedulePromptRequest):
    try:
        result = prepare_ai_meeting_request(
            message=request.message,
            timezone_name=request.timezone,
            organizer_id=request.organizer_id
        )

        return {
            "success": True,
            "result": result
        }

    except ValueError as e:
        raise HTTPException(
            status_code=400,
            detail=str(e)
        )

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Meeting preparation failed: {str(e)}"
        )

@app.post("/ai/confirm-schedule")
def confirm_schedule(request: MeetingConfirmationRequest):
    try:
        result = confirm_ai_meeting_request(
            request_id=request.request_id,
            confirmed=request.confirmed
        )

        return {
            "success": True,
            "result": result
        }

    except ValueError as e:
        raise HTTPException(
            status_code=400,
            detail=str(e)
        )

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Meeting confirmation failed: {str(e)}"
        )

