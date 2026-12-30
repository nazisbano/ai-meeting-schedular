
from pydantic import BaseModel, EmailStr, Field, ConfigDict, model_validator
from datetime import date, datetime
from typing import Optional


class UserCreate(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    email: EmailStr
    timezone: str = "UTC"


class UserResponse(BaseModel):
    id: int
    name: str
    email: str
    timezone: str



class MeetingCreate(BaseModel):
    title: str = Field(min_length=3, max_length=255)
    description: Optional[str] = None
    start_time_utc: datetime
    end_time_utc: datetime
    created_by: int

    @model_validator(mode="after")
    def validate_meeting_time(self):
        if self.start_time_utc.tzinfo is None:
            raise ValueError("Start time must include timezone")

        if self.end_time_utc.tzinfo is None:
            raise ValueError("End time must include timezone")

        if self.end_time_utc <= self.start_time_utc:
            raise ValueError("End time must be after start time")

        return self


class MeetingUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=3, max_length=255)
    description: Optional[str] = None


class MeetingResponse(BaseModel):
    id: int
    title: str
    description: Optional[str] = None
    start_time_utc: Optional[datetime]
    end_time_utc: Optional[datetime]
    created_by: Optional[int]
    status: str

class ParticipantCreate(BaseModel):
    user_id: int = Field(gt=0)


class ParticipantResponse(BaseModel):
    id: int
    meeting_id: int
    user_id: int
    status: str


class LeaveCreate(BaseModel):
    user_id: int = Field(gt=0)
    start_date: date
    end_date: date
    reason: str | None = Field(default=None, max_length=500)

    @model_validator(mode="after")
    def validate_dates(self):
        if self.end_date < self.start_date:
            raise ValueError("End date cannot be before start date")
        return self


class LeaveStatusUpdate(BaseModel):
    status: str

    @model_validator(mode="after")
    def validate_status(self):
        if self.status not in ["approved", "rejected"]:
            raise ValueError("Status must be approved or rejected")
        return self


class LeaveResponse(BaseModel):
    id: int
    user_id: int
    start_date: date
    end_date: date
    reason: str | None = None
    status: str




class TimezoneConvertRequest(BaseModel):
    local_datetime: datetime
    timezone: str = Field(
        min_length=1,
        examples=["Asia/Kolkata"]
    )


class TimezoneConvertResponse(BaseModel):
    utc_datetime: datetime
    local_datetime: datetime
    timezone: str


from datetime import datetime
from pydantic import BaseModel, Field, model_validator


class AvailabilityCheckRequest(BaseModel):
    user_ids: list[int] = Field(min_length=1)
    start_time_utc: datetime
    end_time_utc: datetime

    @model_validator(mode="after")
    def validate_times(self):
        if self.start_time_utc.tzinfo is None:
            raise ValueError("Start time must include timezone")

        if self.end_time_utc.tzinfo is None:
            raise ValueError("End time must include timezone")

        if self.end_time_utc <= self.start_time_utc:
            raise ValueError("End time must be after start time")

        if len(self.user_ids) != len(set(self.user_ids)):
            raise ValueError("Duplicate user IDs are not allowed")

        return self


class MeetingCreate(BaseModel):
    title: str = Field(min_length=3, max_length=255)
    description: Optional[str] = None
    start_time_utc: datetime
    end_time_utc: datetime
    created_by: int
    participant_ids: list[int] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_meeting_time(self):
        if self.start_time_utc.tzinfo is None:
            raise ValueError("Start time must include timezone")

        if self.end_time_utc.tzinfo is None:
            raise ValueError("End time must include timezone")

        if self.end_time_utc <= self.start_time_utc:
            raise ValueError("End time must be after start time")

        if self.created_by in self.participant_ids:
            raise ValueError("Organizer cannot be a participant")

        if len(self.participant_ids) != len(set(self.participant_ids)):
            raise ValueError("Duplicate participant IDs are not allowed")

        return self

class AgendaRequest(BaseModel):
    title: str
    description: str | None = None
    duration_minutes: int = Field(gt=0)
    participant_count: int = Field(gt=0)



class SchedulePromptRequest(BaseModel):
    message: str = Field(
        min_length=5,
        description="Natural-language meeting scheduling request"
    )

    timezone: str = Field(
        default="Asia/Kolkata",
        description="Timezone used to interpret the requested meeting time"
    )

    organizer_id: int = Field(
        gt=0,
        description="Database ID of the meeting organizer"
    )

class MeetingConfirmationRequest(BaseModel):
    request_id: str = Field(
        min_length=1,
        description="Unique pending meeting request ID"
    )

    confirmed: bool = Field(
        description="Whether the user confirms the meeting"
    )
