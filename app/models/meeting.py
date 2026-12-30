
from masoniteorm.models import Model
from masoniteorm.relationships import belongs_to, has_many, belongs_to_many


class Meeting(Model):
    __table__ = "meetings"

    __fillable__ = [
        "title",
        "description",
        "start_time_utc",
        "end_time_utc",
        "created_by",
        "status",
    ]

    @belongs_to("created_by", "id")
    def creator(self):
        from app.models.user import User
        return User

    @has_many("id", "meeting_id")
    def participants(self):
        from app.models.participant import Participant
        return Participant

    @belongs_to_many(
        "meeting_participants",
        "meeting_id",
        "user_id",
        "id",
        "id"
    )
    def users(self):
        from app.models.user import User
        return User
