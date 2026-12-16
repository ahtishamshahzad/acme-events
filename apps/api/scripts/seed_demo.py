"""Fill the app database with realistic demo data for the video and for manual testing.

Usage (from ``apps/api``)::

    uv run python -m scripts.seed_demo           # only if the database has no events yet
    uv run python -m scripts.seed_demo --reset   # wipe users/events/registrations first

or from the repo root: ``pnpm --filter api seed`` / ``pnpm --filter api seed:reset``.

Everything is created through ``services`` — the same functions the API routes call — so
the demo data passes the same validation and business rules as real requests. Event dates
are relative to today, so the events are always upcoming whenever the script runs.
"""

import argparse
import asyncio
from datetime import UTC, datetime, time, timedelta, timezone

from sqlalchemy import func, select, text

from app import services
from app.config import settings
from app.db import AsyncSessionLocal, engine, init_db
from app.models import Event
from app.schemas import EventCreate, RegistrationCreate, UserCreate

DEMO_USER = UserCreate(email="demo@acme.com", full_name="Demo Organiser", password="demo-pass-123")

# Pakistan Standard Time (UTC+5): the office's local time for every demo event.
PKT = timezone(timedelta(hours=5))

# (days from today, title, description, location, capacity, attendees to register)
EVENTS: list[tuple[int, str, str, str, int, list[str]]] = [
    (2, "New Joiner Orientation", "Welcome session for this month's new hires.", "HR Hall", 50, []),
    (
        3,
        "Lunch & Learn: PostgreSQL Indexes",
        "How B-tree indexes work and when they help.",
        "Cafeteria",
        40,
        [],
    ),
    (
        5,
        "Security Awareness Training",
        "Phishing, passwords and safe browsing.",
        "Online (Teams)",
        500,
        [],
    ),
    (
        7,
        "Python Async Workshop",
        "Hands-on asyncio, FastAPI and async SQLAlchemy. Bring a laptop.",
        "Training Room 2, Lahore",
        25,
        ["Ayesha Khan", "Bilal Ahmed", "Sana Iqbal", "Usman Tariq", "Hira Javed", "Faisal Qureshi"],
    ),
    (
        9,
        "React 19 Deep Dive",
        "Server components, actions and the new hooks.",
        "Training Room 1, Lahore",
        30,
        ["Nadia Hassan"],
    ),
    (
        10,
        "Team Building: Hiking Day",
        "Margalla Hills trail 3. Transport from the office at 7:00.",
        "Islamabad",
        3,
        ["Omar Siddiqui", "Zainab Ali", "Hamza Sheikh"],  # full: demonstrates the 409 "full" rule
    ),
    (
        12,
        "Cricket Tournament Finals",
        "Engineering vs Sales. Snacks provided.",
        "Sports Complex",
        150,
        [],
    ),
    (
        14,
        "Q1 Product Launch: Acme Cloud",
        "Company-wide launch of Acme Cloud with live demos.",
        "Main Auditorium",
        200,
        ["Ayesha Khan", "Imran Malik", "Maryam Aslam", "Kamran Butt"],
    ),
    (
        16,
        "Python Testing with pytest",
        "Fixtures, parametrize and async tests.",
        "Training Room 2, Lahore",
        25,
        [],
    ),
    (
        21,
        "Leadership Offsite",
        "Strategy session for team leads.",
        "Pearl Continental, Bhurban",
        2,
        ["Ayesha Khan"],  # one seat left: register once more on camera and it becomes full
    ),
    (
        28,
        "Annual Hackathon",
        "48 hours, teams of four, prizes for the top three.",
        "Innovation Lab, Karachi",
        60,
        [],
    ),
    (
        35,
        "Year Planning Conference",
        "Department goals and budgets for next year.",
        "Marriott, Islamabad",
        120,
        [],
    ),
]


def email_for(name: str) -> str:
    """Turn "Ayesha Khan" into "ayesha.khan@acme.com"."""
    return name.lower().replace(" ", ".") + "@acme.com"


async def seed(reset: bool) -> None:
    """Create the demo user, events and registrations.

    Args:
        reset: delete all existing users, events and registrations first.

    Raises:
        SystemExit: if the database already has events and ``reset`` is False.
    """
    await init_db()  # create the tables if the API has never been started
    async with AsyncSessionLocal() as db:
        if reset:
            await db.execute(text("TRUNCATE users, events, registrations RESTART IDENTITY CASCADE"))
            await db.commit()
        elif await db.scalar(select(func.count(Event.id))):
            raise SystemExit(
                "The database already has events. Re-run with --reset to replace them."
            )

        await services.register_user(db, DEMO_USER)

        today = datetime.now(UTC).astimezone(PKT).date()
        for days, title, description, location, capacity, attendees in EVENTS:
            event = await services.create_event(
                db,
                EventCreate(
                    title=title,
                    description=description,
                    event_date=datetime.combine(today + timedelta(days=days), time(10, 0), PKT),
                    location=location,
                    max_capacity=capacity,
                ),
            )
            for name in attendees:
                await services.register_for_event(
                    db,
                    event.id,
                    RegistrationCreate(employee_name=name, employee_email=email_for(name)),
                )
            print(f"  #{event.id:<3} {title} ({len(attendees)}/{capacity})")

    await engine.dispose()
    print(f"\nSeeded {len(EVENTS)} events into {settings.database_url.rsplit('/', 1)[-1]}.")
    print(f"Log in with {DEMO_USER.email} / {DEMO_USER.password}")


def main() -> None:
    """Parse the command line and run the seed."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--reset", action="store_true", help="wipe existing data first")
    asyncio.run(seed(parser.parse_args().reset))


if __name__ == "__main__":
    main()
