
from datetime import datetime, timezone
from zoneinfo import ZoneInfo


def convert_to_utc(
    local_datetime: datetime,
    timezone_name: str
) -> datetime:

    user_timezone = ZoneInfo(timezone_name)

    localized_datetime = local_datetime.replace(
        tzinfo=user_timezone
    )

    return localized_datetime.astimezone(timezone.utc)


def convert_from_utc(
    utc_datetime: datetime,
    timezone_name: str
) -> datetime:

    target_timezone = ZoneInfo(timezone_name)

    if utc_datetime.tzinfo is None:
        utc_datetime = utc_datetime.replace(
            tzinfo=timezone.utc
        )

    return utc_datetime.astimezone(target_timezone)
