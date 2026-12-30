
from app.models.leave import Leave
from app.models.user import User


def apply_leave(data: dict):

    user = User.find(data["user_id"])

    if not user:
        raise ValueError("User not found")

    leave = Leave.create({
        "user_id": data["user_id"],
        "start_date": data["start_date"].isoformat(),
        "end_date": data["end_date"].isoformat(),
        "reason": data.get("reason"),
        "status": "pending"
    })

    return leave


def get_user_leaves(user_id: int):

    user = User.find(user_id)

    if not user:
        raise ValueError("User not found")

    return Leave.where("user_id", user_id).get()


def get_all_leaves():
    return Leave.all()


def update_leave_status(leave_id: int, status: str):

    leave = Leave.find(leave_id)

    if not leave:
        raise ValueError("Leave not found")

    leave.status = status
    leave.save()

    return leave
