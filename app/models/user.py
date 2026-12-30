
from masoniteorm.models import Model
from masoniteorm.relationships import has_many, belongs_to_many


class User(Model):
    __table__ = "users"

    __fillable__ = ["name", "email", "timezone"]

    @has_many("user_id", "id")
    def leaves(self):
        from app.models.leave import Leave
        return Leave

    @has_many("created_by", "id")
    def created_meetings(self):
        from app.models.meeting import Meeting
        return Meeting

    @has_many("user_id", "id")
    def meeting_participants(self):
        from app.models.participant import Participant
        return Participant

    @belongs_to_many(
        "meeting_participants",
        "user_id",
        "meeting_id",
        "id",
        "id"
    )
    def meetings(self):
        from app.models.meeting import Meeting
        return Meeting
