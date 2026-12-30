
import json
import threading
import time
import urllib.request
import urllib.error
from concurrent.futures import ThreadPoolExecutor

URL = "http://127.0.0.1:8000/ai/confirm-schedule"

REQUEST_ID = "780036fa-dacc-4102-88d5-143bc15fd169"


def confirm_meeting():
    payload = {
        "request_id": REQUEST_ID,
        "confirmed": True
    }

    request = urllib.request.Request(
        URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST"
    )

    try:
        with urllib.request.urlopen(request) as response:
            return response.status, response.read().decode()

    except urllib.error.HTTPError as error:
        return error.code, error.read().decode()

    except Exception as error:
        return "ERROR", str(error)


def test_confirmation_calls_are_serialized(monkeypatch):
    from app.services import ai_meeting_service

    active_calls = 0
    max_active_calls = 0
    calls_lock = threading.Lock()

    def fake_confirmation(request_id, confirmed):
        nonlocal active_calls, max_active_calls
        with calls_lock:
            active_calls += 1
            max_active_calls = max(max_active_calls, active_calls)

        time.sleep(0.05)

        with calls_lock:
            active_calls -= 1
        return {"request_id": request_id, "confirmed": confirmed}

    monkeypatch.setattr(
        ai_meeting_service,
        "_confirm_ai_meeting_request",
        fake_confirmation,
    )

    with ThreadPoolExecutor(max_workers=2) as executor:
        results = list(executor.map(
            lambda _: ai_meeting_service.confirm_ai_meeting_request(
                REQUEST_ID, True
            ),
            range(2),
        ))

    assert results == [
        {"request_id": REQUEST_ID, "confirmed": True},
        {"request_id": REQUEST_ID, "confirmed": True},
    ]
    assert max_active_calls == 1


if __name__ == "__main__":

    with ThreadPoolExecutor(max_workers=2) as executor:
        results = list(executor.map(
            lambda _: confirm_meeting(),
            range(2)
        ))

    for index, result in enumerate(results, start=1):
        print(f"\nRequest {index}:")
        print("HTTP Status:", result[0])
        print("Response:", result[1])
