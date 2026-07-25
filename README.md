# LeadPulse — Lead Management Platform

A lead capture + management app for a small sales team, built with **Django REST
Framework** (backend) and **React** (frontend). Built for Digital Heroes' Task A
(Full Stack Development).

## What this covers

- Public, unauthenticated lead capture form
- Authenticated app with two enforced roles: **admin** and **member**
- Lead pipeline (new → contacted → qualified → won/lost), assignment, timestamped
  notes, and a full activity trail
- A documented JSON API with pagination, filtering, and search
- Automated tests covering auth rules and two core flows
- Deployable to free tiers: Render (backend + Postgres) and Vercel (frontend)

## Role rules (enforced server-side, not just in the UI)

| Action | Admin | Member |
|---|---|---|
| View all leads | ✅ | ✅ |
| Create a lead (admin dashboard) | ✅ | ❌ |
| Update a lead assigned to them | ✅ | ✅ |
| Update a lead **not** assigned to them | ✅ | ❌ (403) |
| Reassign a lead | ✅ | ❌ (400) |
| Delete a lead | ✅ | ❌ (403) |
| Manage users / view user list | ✅ | ❌ (403) |

The frontend hides controls a member can't use, but every rule above is also
checked in `core/permissions.py` and `core/serializers.py` — the client-side
hiding is a UX nicety, not the actual boundary.

## Local setup

### Backend

```bash
cd backend
python -m venv venv && source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo      # creates admin@demo.com / member@demo.com
python manage.py runserver
```

API now runs at `http://localhost:8000/api/`.

### Frontend

```bash
cd frontend
npm install
cp .env.example .env.local      # points at localhost:8000 by default
npm run dev
```

App runs at `http://localhost:5173`. `/` is the public capture form,
`/login` is the team login (use the seeded demo accounts), `/dashboard`
is the authenticated lead list.

## Deploying on free tiers

**Backend (Render):**
1. Push this repo to GitHub.
2. In Render, "New +" → "Blueprint" → point at the repo (uses `backend/render.yaml`).
3. Render provisions a free Postgres DB and a web service, runs migrations
   on deploy. Update `CORS_ALLOWED_ORIGINS` in the Render dashboard once you
   have your Vercel URL.
4. Run `python manage.py seed_demo` from the Render shell to create demo users.

**Frontend (Vercel):**
1. Import the repo, set the root directory to `frontend/`.
2. Add an environment variable `VITE_API_BASE=https://YOUR-BACKEND.onrender.com/api`.
3. Deploy.

## API contract

Base URL: `/api/`

### Auth
| Method | Path | Auth | Description |
|---|---|---|---|
| POST | `/token/` | — | `{email, password}` → `{access, refresh}` (JWT carries `role`, `email`, `full_name`) |
| POST | `/token/refresh/` | — | `{refresh}` → `{access}` |

### Public
| Method | Path | Auth | Description |
|---|---|---|---|
| POST | `/public/leads/` | none | Create a lead from the public form. Status forced to `new`, no assignment accepted. |

### Leads
| Method | Path | Auth | Description |
|---|---|---|---|
| GET | `/leads/?page=&status=&assigned_to=&search=&ordering=` | any authenticated user | Paginated list (10/page). `search` matches name/email/company. |
| POST | `/leads/` | admin | Create a lead directly |
| GET | `/leads/{id}/` | any authenticated user | Full detail incl. notes + activity |
| PATCH | `/leads/{id}/` | admin, or the assigned member | Update status; only admin may set `assigned_to_id` |
| DELETE | `/leads/{id}/` | admin | Delete a lead |
| POST | `/leads/{id}/notes/` | admin, or the assigned member | `{content}` → adds a timestamped note, logged to activity |
| POST | `/leads/{id}/assign/` | admin | `{user_id}` (or `null` to unassign) |

### Users
| Method | Path | Auth | Description |
|---|---|---|---|
| GET | `/users/` | admin | List users, for the assignment dropdown |

### Status codes used
`200` success · `201` created · `204` deleted · `400` validation error (e.g.
member trying to reassign) · `401` not authenticated · `403` authenticated but
not permitted (e.g. member editing someone else's lead) · `404` not found.

## Tests

```bash
cd backend
python manage.py test
```

`core/tests.py` covers:
- **Auth rules**: unauthenticated access blocked; members can view all leads
  but only edit their own; members can't reassign or delete; members can't
  list users; admins can do all of the above.
- **Core flow 1**: public capture → lead exists → visible to staff → activity
  logged.
- **Core flow 2**: assign → change status → add note → every transition lands
  in the activity trail.

## Where AI was used

I used Claude to scaffold the initial Django REST Framework backend (models, serializers, permission classes) and the matching React frontend. After building it locally, I hit three real bugs and fixed each by reading the actual error and tracing it back: (1) Django failed with "Dependency on app with no migrations" because migration files hadn't been generated — fixed by running makemigrations; (2) the lead detail page crashed with "users.map is not a function" because the /api/users/ endpoint returned a paginated object instead of a plain array — fixed by setting pagination_class = None on that view; (3) adding a note failed with a generic "Request failed" error because NoteSerializer required a lead field the frontend never sent — fixed by marking it read_only. I also deployed the backend to PythonAnywhere and the frontend to Vercel myself, wiring up the virtualenv, WSGI config, static files, and CORS settings by hand.
