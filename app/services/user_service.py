
from app.models.user import User


def create_user(data: dict):
    existing_user = User.where(
        "email", data["email"]
    ).first()

    if existing_user:
        raise ValueError("Email already registered")

    user = User.create(data)

    return user


def get_all_users():
    return [
        {
            "id": user.id,
            "name": user.name,
            "email": user.email,
            "timezone": user.timezone,
        }
        for user in User.all().all()
    ]


def get_user_by_id(user_id: int):
    return User.find(user_id)


def resolve_participant_names(participant_identifiers: list[str]):
    """
    Resolve participants using email or name.

    Email: identifies a user uniquely.
    Name: accepted only when exactly one user matches.
    Duplicate names: returned for clarification.
    """

    all_users = User.all().all()

    resolved_users = []
    ambiguities = []
    missing_users = []

    for identifier in participant_identifiers:

        identifier = identifier.strip()

        # 1. First try exact email match
        matching_users = [
            user for user in all_users
            if user.email.strip().casefold() == identifier.casefold()
        ]

        # 2. If no email match, try exact name match
        if not matching_users:
            matching_users = [
                user for user in all_users
                if user.name.strip().casefold() == identifier.casefold()
            ]

        # 3. User not found
        if not matching_users:
            missing_users.append(identifier)
            continue

        # 4. Multiple users with the same name
        if len(matching_users) > 1:
            ambiguities.append({
                "requested_identifier": identifier,
                "matches": [
                    {
                        "user_id": user.id,
                        "name": user.name,
                        "email": user.email
                    }
                    for user in matching_users
                ]
            })
            continue

        # 5. Unique user found
        user = matching_users[0]

        resolved_users.append({
            "user_id": user.id,
            "name": user.name,
            "email": user.email,
            "timezone": user.timezone
        })

    return {
        "resolved": not ambiguities and not missing_users,
        "participants": resolved_users,
        "ambiguities": ambiguities,
        "missing_users": missing_users
    }