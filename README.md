# AI Meeting Scheduler

A FastAPI-based meeting scheduler with SQLite storage and Groq-powered natural-language scheduling.

## Features

- Create, list, retrieve, and cancel meetings
- Manage meeting participants and leave records
- Check participant availability and timezone conversions
- Parse natural-language meeting requests
- Generate a meeting agenda with Groq
- Preview and confirm meeting requests with expiration protection

## Requirements

- Python 3.11 or later
- A Groq API key
- Windows PowerShell (the setup commands below use Windows paths)

## Setup

1. Clone the repository and open it in a terminal:

   ```powershell
   cd "C:\Users\Nazis Bano\3D Objects\ai-meeting-scheduler"
   ```

2. Create and activate a virtual environment:

   ```powershell
   py -m venv venv
   .\venv\Scripts\Activate.ps1
   ```

   If PowerShell blocks script execution, activate it for this terminal with:

   ```powershell
   Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
   .\venv\Scripts\Activate.ps1
   ```

3. Install dependencies:

   ```powershell
   python -m pip install --upgrade pip
   python -m pip install -r requirements.txt
   ```

4. Create the environment file:

   ```powershell
   Copy-Item .env.example .env
   ```

5. Add your Groq credentials to `.env`:

   ```dotenv
   GROQ_API_KEY=your_groq_api_key
   GROQ_MODEL=llama-3.3-70b-versatile
   ```

   `.env` is ignored by Git and must not be committed.

6. Initialize or update the SQLite database:

   ```powershell
   .\venv\Scripts\masonite-orm.exe migrate
   ```

   The database is stored at `meetings.sqlite3` in the project root.

## Run the API

Start the development server:

```powershell
uvicorn app.main:app --reload
```

Open:

- API root: http://127.0.0.1:8000/
- Interactive Swagger UI: http://127.0.0.1:8000/docs
- Alternative ReDoc UI: http://127.0.0.1:8000/redoc

## Main API Routes

| Area | Routes |
|---|---|
| Users | `POST /users`, `GET /users`, `GET /users/{id}` |
| Meetings | `POST /meetings`, `GET /meetings`, `GET /meetings/{id}`, `PATCH /meetings/{id}/cancel` |
| Participants | `POST /meetings/{id}/participants`, `GET /meetings/{id}/participants`, `DELETE /meetings/{id}/participants/{user_id}` |
| Leave | `POST /leave`, `GET /leave`, `GET /leave/user/{user_id}`, `PATCH /leave/{id}/status` |
| Availability | `POST /availability/check` |
| AI agenda | `POST /ai/generate-agenda` |
| AI scheduling | `POST /ai/parse-schedule-request`, `POST /ai/check-schedule`, `POST /ai/prepare-schedule`, `POST /ai/confirm-schedule` |

## AI Scheduling Example

Create a user and use its numeric ID as `organizer_id`.

```json
POST /ai/prepare-schedule
{
  "message": "Schedule a 45 minute project sync with Priya Singh tomorrow at 10:30",
  "timezone": "Asia/Kolkata",
  "organizer_id": 1
}
```

The service checks availability, saves a pending request, and returns a preview with a `request_id`. Confirm or reject it within 15 minutes:

```json
POST /ai/confirm-schedule
{
  "request_id": "the-returned-request-id",
  "confirmed": true
}
```

Set `confirmed` to `false` to reject the pending request.

## Testing

Run the test suite with:

```powershell
python -m pytest
```

The concurrent confirmation test verifies that pending meeting confirmations are serialized.
