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

**Assumptions:** bookings need 1 hour notice; cancelling and rescheduling need 10 minutes notice; one shift per day; doctors work every day, including weekends and public holidays; past appointments cannot be changed. All doctors break for lunch from 13:00 to 14:00.

**Errors:** 404 unknown record, 409 conflict with current state, 422 invalid input or time.

**Not built, and next for growth:** authentication (at present anyone who knows an ID can cancel or view, so this is not safe for real patient data), Alembic migrations (tables are created at startup), rate limiting, reminders.

## 2. Endpoints
| Method | Path |
|---|---|
| GET | `/doctors` |
| GET | `/doctors/{id}/availability?date=YYYY-MM-DD` |
| POST | `/patients` |
| POST | `/appointments` |
| PATCH | `/appointments/{id}/cancel` |
| PATCH | `/appointments/{id}/reschedule` |
| GET | `/patients/{id}/appointments` |

### Run locally (Windows PowerShell)
```
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m pytest
uvicorn app.main:app --reload
```
Open http://127.0.0.1:8000/docs

## 3. DEPLOYMENT & CI/CD
1. The app and PostgreSQL database run on Render.
2. GitHub Actions runs the tests against PostgreSQL on every pull request.
3. Merging into `main` runs the tests again and, if they pass, calls the Render deploy hook.
4. Render's own auto-deploy is off.
5. The free web service sleeps when idle, and the free database expires 30 days after creation.

## 4. AI reflection

1. **What AI was used for:** I used Claude across all four sections. It suggested the tools, generated the first version of the design, code, tests, pipeline, and guided deployment. It did most of the drafting. I chose to adopt those suggestions, set up GitHub and Render, added the deploy secret, suggested, applied & tested the lunch break, and tested the booking flow on the live app. Claude also drafted my first README.md design which I later edited.
2. **A suggestion that improved the work:** a partial unique index so the database blocks double bookings, where a code check alone could let two simultaneous requests pass. My prompt was general: I uploaded the assessment PDF and asked Claude to recommend what’s best for this project and go for the best suggestions/options.
3. **Something incomplete, and the fix:** while testing live, I saw the 409 response marked "Undocumented". I fixed it by applying change, which declares the 404 and 409 responses on the appointments router.
4. **Two decisions made without AI:** (a) The clinic opens on weekends and holidays, because patients may need care on any day. (b) Cancellations need 10 minutes notice, so the clinic knows before the slot starts. Claude helped implement both.
