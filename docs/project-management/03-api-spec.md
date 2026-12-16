# API Spec + Acceptance Scenarios

Every scenario below should become **at least one pytest test**. This list is your coverage checklist for B5.

## Endpoints

| Method | Path | Auth | Success | Errors | Tag |
|---|---|---|---|---|---|
| POST | `/auth/register` | — | 201 `UserRead` | 409 email taken, 422 | Auth |
| POST | `/auth/login` | — (form data) | 200 `Token` | 401 bad credentials, 422 | Auth |
| GET | `/auth/me` | Bearer | 200 `UserRead` | 401 | Auth |
| POST | `/events` | Bearer | 201 `EventRead` | 401, 422 | Events |
| GET | `/events?skip&limit&title&date` | — | 200 `Page[EventRead]` | 422 bad params | Events |
| GET | `/events/{id}` | — | 200 `EventRead` | 404 | Events |
| PUT | `/events/{id}` | Bearer | 200 `EventRead` | 401, 404, 409 capacity below current registrations, 422 | Events |
| DELETE | `/events/{id}` | Bearer | 204 | 401, 404 | Events |
| POST | `/events/{id}/registrations` | — | 201 `RegistrationRead` | 404, 409 duplicate, 409 full, 422 | Registrations |
| GET | `/events/{id}/registrations?skip&limit` | — | 200 `Page[RegistrationRead]` | 404 | Registrations |
| DELETE | `/registrations/{id}` | — | 204 | 404 | Registrations |
| GET | `/health` | — | 200 `{"status":"ok"}` | — | Health |

Error body is always `{"detail": "<human readable message>"}`. FastAPI's 422 keeps its own list format.

## Schemas (Pydantic, in the `schemas/` package)

- `EventBase`: `title` (1–200 chars, whitespace stripped, not blank), `description` (≤ 2000, optional), `event_date` (datetime), `location` (1–200), `max_capacity` (int, `gt=0`, `le=10000`)
- `EventCreate(EventBase)`: adds the rule that `event_date` must be in the future
- `EventUpdate`: same fields, used by **PUT**, so all fields are required (PUT replaces the whole resource)
- `EventRead(EventBase)`: `id`, `registered_count`, `seats_left`, `created_at`; `model_config = ConfigDict(from_attributes=True)`
- `RegistrationCreate`: `employee_name` (1–120), `employee_email` (`EmailStr`, lower-cased by a validator)
- `RegistrationRead`: `id`, `event_id`, `employee_name`, `employee_email`, `registered_at`
- `Page[T]` (generic): `items: list[T]`, `total`, `skip`, `limit`
- `UserCreate`: `email` (EmailStr), `full_name`, `password` (min 8). `UserRead`: no password. `Token`: `access_token`, `token_type="bearer"`

Add `json_schema_extra={"examples": [...]}` (or `Field(examples=[...])`) to the Create schemas. That gives M7 its example payloads.

## Acceptance scenarios (Gherkin)

```gherkin
Feature: Event management
  Scenario: Create an event while logged in
    Given I am authenticated
    When I POST /events with a valid future event
    Then the status is 201 and the body has an id and the same title

  Scenario: Create without a token
    When I POST /events with no Authorization header
    Then the status is 401

  Scenario Outline: Invalid event data is rejected
    Given I am authenticated
    When I POST /events with <field> = <value>
    Then the status is 422
    Examples:
      | field        | value          |
      | title        | ""             |
      | title        | "   "          |
      | max_capacity | 0              |
      | max_capacity | -5             |
      | event_date   | "not-a-date"   |
      | event_date   | a past date    |
      | (missing)    | location       |

  Scenario: Get, update and delete
    Given an event exists
    Then GET /events/{id} returns 200 with that event
    And PUT /events/{id} with new valid data returns 200 with the new values
    And DELETE /events/{id} returns 204 with an empty body
    And GET /events/{id} afterwards returns 404

  Scenario: Unknown event
    When I GET, PUT or DELETE /events/999999
    Then the status is 404 with a clear "Event 999999 not found" message

  Scenario: Lowering capacity below current registrations
    Given an event with capacity 3 and 2 registrations
    When I PUT the event with max_capacity 1
    Then the status is 409

Feature: Registrations
  Scenario: Register for an event
    Given an event with free seats
    When I POST /events/{id}/registrations with a name and email
    Then the status is 201 and seats_left goes down by 1

  Scenario: Duplicate registration
    Given "ali@acme.com" is registered for the event
    When "ALI@acme.com" registers again for the same event
    Then the status is 409 "already registered"

  Scenario: Same person, different events
    Then registering "ali@acme.com" for another event returns 201

  Scenario: Capacity reached
    Given an event with max_capacity 2 and 2 registrations
    When a third employee registers
    Then the status is 409 "event is full"

  Scenario: Non-existent event
    When I POST /events/999999/registrations
    Then the status is 404

  Scenario: Invalid registration data
    When I register with an invalid email or a blank name
    Then the status is 422

  Scenario: Cancel a registration
    Given a registration exists
    When I DELETE /registrations/{id}
    Then the status is 204 and the seat is free again
    And DELETE again returns 404

  Scenario: Deleting an event removes its registrations
    Given an event with registrations
    When the event is deleted
    Then GET /registrations for that event returns 404

Feature: Pagination and search
  Scenario: Pagination
    Given 15 events exist
    When I GET /events?skip=10&limit=10
    Then items has 5 events and total is 15

  Scenario: Bounds
    When I GET /events?limit=0 or limit=1000 or skip=-1
    Then the status is 422

  Scenario: Title search is partial and case-insensitive
    Given events "Python Workshop" and "Team Lunch"
    When I GET /events?title=python
    Then only "Python Workshop" is returned

  Scenario: Date filter, combined with title and pagination
    When I GET /events?date=2026-11-20&title=py&skip=0&limit=5
    Then only events on that date whose title contains "py" are returned

Feature: Authentication
  Scenario: Sign up and log in
    When I POST /auth/register then POST /auth/login with the same credentials
    Then I receive a bearer access_token
  Scenario: Wrong password → 401
  Scenario: Duplicate sign-up email → 409
  Scenario: Expired or tampered token on POST /events → 401
  Scenario: GET /events without a token → 200 (reads are public)
  Scenario: Password is stored hashed (DB value != plain password)
```
