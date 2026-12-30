import os
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta

os.environ.setdefault("DATABASE_URL", "sqlite:///./test.db")

import pytest
from fastapi.testclient import TestClient
from app.database import Base, engine
from app.main import app
from app.slots import now


@pytest.fixture
def client():
    Base.metadata.drop_all(engine)
    with TestClient(app) as c:
        c.post("/patients", json={"name": "Test", "phone": "0700000000"})
        yield c


def monday(hour, minute=0):
    day = now() + timedelta(days=7 - now().weekday())
    return day.replace(hour=hour, minute=minute, second=0, microsecond=0).isoformat()


def book(client, at):
    return client.post("/appointments", json={"doctor_id": 1, "patient_id": 1, "starts_at": at})


def free(client):
    r = client.get("/doctors/1/availability", params={"date": monday(9)[:10]})
    return r.json()["available_slots"]


def test_booking_removes_slot_and_blocks_double_booking(client):
    assert len(free(client)) == 14
    assert book(client, monday(9)).status_code == 201
    assert monday(9) not in free(client)
    assert book(client, monday(9)).status_code == 409


@pytest.mark.parametrize("at", [monday(8), monday(13), monday(17), monday(9, 15),
                                "2020-01-06T09:00:00+03:00"])
def test_invalid_times_rejected(client, at):
    assert book(client, at).status_code == 422


def test_unknown_ids(client):
    r = client.post("/appointments", json={"doctor_id": 99, "patient_id": 1, "starts_at": monday(9)})
    assert r.status_code == 404
    assert client.patch("/appointments/99/cancel", json={"reason": "x"}).status_code == 404


def test_cancel_frees_slot_and_cannot_repeat(client):
    appt = book(client, monday(9)).json()["id"]
    url = f"/appointments/{appt}/cancel"
    assert client.patch(url, json={"reason": "  "}).status_code == 422
    assert client.patch(url, json={"reason": "travel"}).status_code == 200
    assert client.patch(url, json={"reason": "travel"}).status_code == 409
    r = client.patch(f"/appointments/{appt}/reschedule", json={"starts_at": monday(10)})
    assert r.status_code == 409
    assert book(client, monday(9)).status_code == 201


def test_reschedule(client):
    first = book(client, monday(9)).json()["id"]
    book(client, monday(10))
    url = f"/appointments/{first}/reschedule"
    assert client.patch(url, json={"starts_at": monday(10)}).status_code == 409
    assert monday(9) not in free(client)  # failed move keeps the original
    assert client.patch(url, json={"starts_at": monday(11)}).status_code == 200
    assert monday(9) in free(client) and monday(11) not in free(client)


def test_upcoming_sorted(client):
    book(client, monday(11))
    book(client, monday(9))
    times = [a["starts_at"] for a in client.get("/patients/1/appointments").json()]
    assert times == [monday(9), monday(11)]


def test_open_on_weekends(client):
    saturday = now() + timedelta(days=12 - now().weekday())
    r = client.get("/doctors/1/availability", params={"date": saturday.date().isoformat()})
    assert len(r.json()["available_slots"]) == 14


def test_cancel_needs_ten_minutes_notice(client, monkeypatch):
    appt = book(client, monday(9)).json()["id"]
    url = f"/appointments/{appt}/cancel"
    fake = datetime.fromisoformat(monday(8, 55))
    monkeypatch.setattr("app.routers.appointments.now", lambda: fake)
    assert client.patch(url, json={"reason": "late"}).status_code == 409
    fake = datetime.fromisoformat(monday(8, 45))
    assert client.patch(url, json={"reason": "in time"}).status_code == 200


def test_reschedule_needs_ten_minutes_notice(client, monkeypatch):
    appt = book(client, monday(9)).json()["id"]
    fake = datetime.fromisoformat(monday(8, 55))
    monkeypatch.setattr("app.routers.appointments.now", lambda: fake)
    r = client.patch(f"/appointments/{appt}/reschedule", json={"starts_at": monday(11)})
    assert r.status_code == 409


def test_simultaneous_bookings_only_one_wins(client):
    at = monday(9)
    with ThreadPoolExecutor(max_workers=10) as pool:
        codes = list(pool.map(lambda _: book(client, at).status_code, range(10)))
    assert sorted(codes) == [201] + [409] * 9