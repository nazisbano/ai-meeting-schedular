
from masoniteorm.models import Model


class PendingMeetingRequest(Model):
    __table__ = "pending_meeting_requests"

    __fillable__ = [
        "request_id",
        "title",
        "description",
        "start_time_utc",
        "end_time_utc",
        "organizer_id",
        "participant_ids",
        "status",
        "expires_at",
    ]
