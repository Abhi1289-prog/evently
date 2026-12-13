# Evently — Event Ticket Booking System

A full-stack Event Ticket Booking System built for the Incubyte TDD Kata assessment using **FastAPI**, **PostgreSQL**, **SQLAlchemy 2.x (async)**, **Alembic**, **React**, **Tailwind CSS**, and **Vite**.

---

## 1. Project Overview

**Evently** enables users to discover upcoming events, filter by multiple criteria simultaneously, reserve tickets atomically without overbooking, and perform partial or full ticket cancellations while preserving exact historical pricing. Administrators can create, update, and delete events, define custom categories, and add seat inventory safely.

## 2. Problem Statement

Ticket booking systems fail when inventory updates and booking records are not transactional, when floating-point arithmetic introduces currency rounding errors, or when subsequent event price edits overwrite historical booking prices. Evently solves these problems using:

- Atomic conditional inventory updates and row-level locking (`SELECT ... FOR UPDATE`).
- `Decimal` / `Numeric(10, 2)` monetary calculations with immutable `unit_ticket_price` snapshots per booking.
- Non-destructive partial cancellation tracking (`tickets`, `cancelled_tickets`, `remaining_tickets = tickets - cancelled_tickets`).
- Database-level `CHECK` constraints, `UNIQUE` constraints, foreign keys (`ON DELETE RESTRICT`), and Alembic schema migrations.

## 3. Features

- **Authentication & RBAC:** Registration, login, bcrypt password hashing, JWT bearer tokens, and strict server-side `admin` vs `user` role enforcement.
- **Event Management (Admin):** Create, update, delete (blocked if past or has bookings), and add seats to events (`total_seats` and `seats_available` updated atomically).
- **Dynamic Event Categories:** Consistent lowercase/whitespace-normalized categories shared dynamically between event creation and search filters via `GET /api/events/categories`.
- **Multi-Filter Search:** Database-level filtering by name, venue, category, date range (`start_date`, `end_date`), and price range (`min_price`, `max_price`).
- **Atomic Booking & Price Snapshots:** Prevents concurrent overbooking of the last seat and records `unit_ticket_price` at booking time.
- **Partial & Full Cancellation:** Cancel 1, multiple, or all remaining tickets before an event starts; restores only cancelled seats and recalculates remaining `total_price` using the stored `unit_ticket_price`.
- **Accessible Custom Dialogs:** Replaces browser-native `alert()`, `confirm()`, and `prompt()` with layered, keyboard-accessible (`Escape`) Evently dialogs with loading states and duplicate-submit protection.

## 4. Technology Stack

- **Backend:** Python 3.11+, FastAPI, SQLAlchemy 2.x (Async), Alembic, Pydantic v2, `python-jose`, `passlib[bcrypt]`, `asyncpg`
- **Database:** PostgreSQL 16 (with `aiosqlite` support for local unit tests)
- **Frontend:** React 18, Vite, Tailwind CSS v4, Lucide React
- **Testing:** Pytest, `pytest-asyncio`, HTTPX, Vitest, React Testing Library

## 5. Architecture Overview

```text
frontend/ (React + Vite + Tailwind)
   └── src/App.jsx, src/api.js, src/style.css
          │  HTTPS / JSON + Bearer JWT
          ▼
backend/app/
   ├── api/        (Thin FastAPI routers: auth.py, events.py, bookings.py)
   ├── services/   (Business logic & ACID transactions: event_service.py, booking_service.py)
   ├── schemas/    (Pydantic v2 validation & normalization)
   ├── models/     (SQLAlchemy 2.x ORM models & DB constraints)
   ├── core/       (Settings & JWT/bcrypt security)
   └── db/         (Async engine, Base, session dependency)
```

## 6. Database Design

- **`users`**: `id`, `name`, `email` (unique indexed), `password_hash`, `role` (`admin` | `user`), `created_at`, `updated_at`.
- **`events`**: `id`, `event_code` (unique indexed), `name`, `venue`, `category`, `date_time`, `ticket_price` (`Numeric(10, 2)`), `total_seats`, `seats_available`, `description`, `created_at`, `updated_at`.
  - Constraints: `ticket_price >= 0`, `total_seats >= 0`, `seats_available >= 0`, `seats_available <= total_seats`.
- **`bookings`**: `id`, `user_id` (FK), `event_id` (FK), `tickets` (original count, never decremented), `cancelled_tickets`, `unit_ticket_price` (`Numeric(10, 2)`), `total_price` (`Numeric(10, 2)`), `booked_at`, `status` (`confirmed` | `cancelled`), `created_at`, `updated_at`.
  - Constraints: `tickets >= 1`, `cancelled_tickets >= 0 AND cancelled_tickets <= tickets`, `unit_ticket_price >= 0`, `total_price >= 0`.

## 7. ER Diagram

```mermaid
erDiagram
    USERS ||--o{ BOOKINGS : places
    EVENTS ||--o{ BOOKINGS : receives

    USERS {
        int id PK
        string name
        string email UK
        string password_hash
        enum role
        timestamptz created_at
        timestamptz updated_at
    }

    EVENTS {
        int id PK
        string event_code UK
        string name
        string venue
        string category
        timestamptz date_time
        numeric ticket_price
        int total_seats
        int seats_available
        text description
        timestamptz created_at
        timestamptz updated_at
    }

    BOOKINGS {
        int id PK
        int user_id FK
        int event_id FK
        int tickets
        int cancelled_tickets
        numeric unit_ticket_price
        numeric total_price
        timestamptz booked_at
        enum status
        timestamptz created_at
        timestamptz updated_at
    }
```

## 8. API Documentation

| Method | Endpoint | Access | Description |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/auth/register` | Public | Register a new `user` account |
| `POST` | `/api/auth/login` | Public | Authenticate and receive JWT + user profile |
| `GET` | `/api/auth/me` | Authenticated | Return current user profile |
| `POST` | `/api/events` | Admin | Create an event |
| `GET` | `/api/events` | Authenticated | List upcoming events |
| `GET` | `/api/events/categories` | Authenticated | List distinct normalized categories of upcoming events |
| `GET` | `/api/events/search` | Authenticated | Search by `name`, `venue`, `category`, `start_date`, `end_date`, `min_price`, `max_price` |
| `PUT` | `/api/events/{id}` | Admin | Update event details |
| `DELETE` | `/api/events/{id}` | Admin | Delete an upcoming event with no bookings |
| `POST` | `/api/events/{id}/add-seats` | Admin | Increase `seats_available` and `total_seats` |
| `POST` | `/api/events/{id}/book` | Authenticated | Atomically book tickets (`{"tickets": N}`) |
| `GET` | `/api/bookings/me` | Authenticated | List current user's bookings |
| `POST` | `/api/bookings/{id}/cancel` | Owner | Partially or fully cancel tickets (`{"tickets": N}`) |

Interactive Swagger documentation is available at `http://localhost:8000/docs` when the backend is running.

## 9. Environment Configuration

Copy the example environment files and update secrets before running:

```bash
cp backend/.env.example backend/.env
cp frontend/.env.example frontend/.env
```

Never commit `.env` files or real credentials.

## 10. Database Setup & Migration Instructions

Start PostgreSQL using Docker Compose:

```bash
docker compose up -d
```

Run Alembic migrations from `backend/`:

```bash
cd backend
alembic upgrade head
```

- `0001_initial`: Creates `users`, `events`, and `bookings` with indexes and `CHECK` constraints.
- `0002_unit_price_and_total_seats`: Safely inspects existing schemas, adds `cancelled_tickets`, `unit_ticket_price`, and `total_seats` if missing, and backfills recoverable values without inventing unrecoverable historical prices.

Create an admin user securely via CLI:

```bash
cd backend
python -m app.create_admin
```

## 11. Backend Setup & Run Instructions

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

## 12. Frontend Setup & Run Instructions

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`.

## 13. How to Run Tests

### Backend Tests (SQLite async)

```bash
cd backend
pytest -v
```

### Backend PostgreSQL Integration & Concurrency Tests

```bash
cd backend
TEST_DATABASE_URL="postgresql+asyncpg://postgres:postgres@localhost:5432/ticket_booking" pytest -v
```

### Frontend Tests & Production Build

```bash
cd frontend
npm test
npm run build
```

## 14. Test Report

Run `pytest -v` (backend) and `npm test` (frontend) in your local environment with dependencies installed, and paste or attach the generated test output here before final submission.

Test suites included in this repository:
- `backend/tests/test_auth.py` — Registration, duplicate email, password strength, login, unauthorized access.
- `backend/tests/test_events.py` — Admin RBAC, duplicate event code, invalid price/seats/past date, update, delete, add seats, dynamic categories, combined search filters.
- `backend/tests/test_bookings.py` — `unit_ticket_price` & `total_price` calculation, price snapshot preservation after event price change, insufficient seats, past event rejection, concurrent last-seat race.
- `backend/tests/test_cancellations.py` — Partial cancellation, repeated partial cancellations, full cancellation, over-cancellation rejection, ownership check, post-start rejection, inventory restoration.
- `backend/tests/test_postgres_concurrency.py` — PostgreSQL `CHECK` constraint and concurrent booking integration tests.
- `frontend/src/App.test.jsx` — Auth screen, dynamic categories dropdown, partial cancellation display.

## 15. Screenshots

Add screenshots of the running application in `docs/screenshots/` and link them below:

- `docs/screenshots/login.png` — Login & Registration
- `docs/screenshots/events-dashboard.png` — Upcoming Events & Multi-Filter Search
- `docs/screenshots/booking-dialog.png` — Booking Confirmation Dialog
- `docs/screenshots/my-bookings-partial-cancel.png` — My Bookings & Partial Cancellation
- `docs/screenshots/admin-event-modal.png` — Admin Event Creation & Dynamic Categories

## 16. Known Limitations

- Frontend uses client-side polling/refresh on actions rather than WebSockets for live seat count updates across different users' open tabs.
- PostgreSQL-specific concurrency tests require a running PostgreSQL instance via `TEST_DATABASE_URL`.

---

# My AI Usage

### ChatGPT
Used for:
- Understanding backend architecture and database design.
- Reviewing booking and cancellation business logic.
- Debugging SQLAlchemy and PostgreSQL errors.
- Identifying edge cases.
- Improving API implementation.
- Reviewing test cases and implementation quality.
- Refining documentation.

### Gemini
Used for:
- Test-case brainstorming.
- Test file writing assistance.
- Reviewing implementation approaches.
- Debugging and error fixing.
- Exploring alternative solutions.

### Reflection
AI tools accelerated boilerplate generation, edge-case discovery, and test-case structuring, particularly around atomic inventory updates, `Decimal` pricing snapshots, and non-destructive partial cancellation. I reviewed, understood, and validated the architecture, database migrations, business rules, and UI integration, and ensured all logic aligns with the Incubyte assessment requirements.
