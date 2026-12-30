
from masoniteorm.models import Model
from masoniteorm.relationships import belongs_to


class Leave(Model):
    __table__ = "leaves"

    __fillable__ = [
        "user_id",
        "start_date",
        "end_date",
        "reason",
        "status",
    ]

    @belongs_to("user_id", "id")
    def user(self):
        from app.models.user import User
        return User
