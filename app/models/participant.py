
from masoniteorm.models import Model
from masoniteorm.relationships import belongs_to


class Participant(Model):
    __table__ = "meeting_participants"

    __fillable__ = [
        "meeting_id",
        "user_id",
        "status",
    ]

    @belongs_to("meeting_id", "id")
    def meeting(self):
        from app.models.meeting import Meeting
        return Meeting

    @belongs_to("user_id", "id")
    def user(self):
        from app.models.user import User
        return User
