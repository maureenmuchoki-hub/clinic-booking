# Clinic Booking API

**Live URL:** https://clinic-booking-30f9.onrender.com (interactive docs at `/docs`)

## 1. System design

**Models**
- `Doctor`, `Patient` (unique phone).
- `WorkingHours`: one shift per doctor per weekday.
- `Appointment`: doctor, patient, start time, status (`booked`/`cancelled`), cancel reason.

**Components:** routers (HTTP), `slots.py` (booking rules), SQLAlchemy models, PostgreSQL (SQLite locally).

**Key decisions and trade-offs**
- **Slots are computed, not stored.** No job to pre-generate rows; changing hours is one update. The cost is calculating on each request, which is trivial at this size.
- **Double booking is prevented by the database** with a partial unique index on `(doctor_id, starts_at)` for booked rows. A check-then-insert in code can race; the index cannot. A clash returns 409.
- **Cancel is a status change**, so history is kept and the slot frees itself.
- **Reschedule updates the row in one transaction**, so a failed move keeps the original. Trade-off: previous times are not recorded; an audit table would fix that.
- **Times** are stored as UTC and returned in Africa/Nairobi time. A time sent without an offset is read as Nairobi time.

**Assumptions:** bookings need 1 hour notice; one shift per day; seeded hours are Monday to Friday; past appointments cannot be changed. All doctors break for lunch from 13:00 to 14:00, so no bookings are taken then.

**Errors:** 404 unknown record, 409 conflict with current state, 422 invalid input or time.

**Not built, and next for growth:** authentication (at present anyone who knows an ID can cancel or view, so this is not safe for real patient data), Alembic migrations (tables are created at startup), holidays and breaks, rate limiting, reminders.

## Endpoints
| Method | Path |
|---|---|
| GET | `/doctors` |
| GET | `/doctors/{id}/availability?date=YYYY-MM-DD` |
| POST | `/patients` |
| POST | `/appointments` |
| PATCH | `/appointments/{id}/cancel` |
| PATCH | `/appointments/{id}/reschedule` |
| GET | `/patients/{id}/appointments` |

## Run locally (Windows PowerShell)
```
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m pytest
uvicorn app.main:app --reload
```
Open http://127.0.0.1:8000/docs

## CI/CD
GitHub Actions runs the tests against PostgreSQL on every pull request. A merge (push) to `main` runs them again and, if they pass, calls the Render deploy hook. Render's own auto-deploy is off.

Note: the free web service sleeps when idle (first request is slow) and the free database expires 30 days after creation.

## AI reflection
_Draft: complete the TODOs from your own experience._

1. **What AI was used for:** Claude produced the first version of the design notes, API code, tests, CI/CD workflow, Render config and this README. TODO: say what you then reviewed, changed or debugged.
2. **A suggestion that improved the work:** enforcing no double booking with a partial unique index instead of checking first in code. Prompt: I uploaded the assessment PDF and wrote "I really need this to help me pass my assessment. Please help". TODO: confirm you understand why it matters, or use a better example of your own.
3. **Something wrong or incomplete:** TODO: record a real one from your review or deployment.
4. **Two decisions made without AI:** TODO: for example hosting, notice period or seeded hours, but only if you actually decide them.
