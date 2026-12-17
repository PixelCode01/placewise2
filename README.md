# Placewise

[![Tests](https://github.com/PixelCode01/placewise2/actions/workflows/tests.yml/badge.svg)](https://github.com/PixelCode01/placewise2/actions/workflows/tests.yml)

A campus placement portal with three roles: the institute's placement cell (admin), recruiting companies, and students. It's a Flask REST API with a Vue 3 single-page frontend, Redis caching and Celery for background jobs.

**[Walkthrough video](https://pixelcode01.github.io/placewise2/)**: a student applies, a company ranks and shortlists applicants and schedules an interview, and the placement cell approves a company, on the app running locally with the sample data.

![Student applies to a drive, a company ranks and shortlists applicants and schedules an interview](docs/demo.gif)

| Admin | Company | Student |
| --- | --- | --- |
| ![Admin dashboard](docs/screenshots/admin-dashboard.png) | ![Applicant management](docs/screenshots/company-applications.png) | ![Browsing drives](docs/screenshots/student-drives.png) |

## What each role can do

**Admin**
- Approve or reject company sign-ups and the placement drives companies submit
- Search, deactivate or blacklist students and companies
- See charts of applications and placements, and the placement rate per branch (downloadable as CSV)

**Company**
- Register (an admin approves the account)
- Create drives with branch, CGPA and year requirements
- Move applicants through `applied → shortlisted → interview → offer → placed` (or `rejected`), shortlist or reject several at once, schedule interviews and record offers
- Rank applicants with a keyword-based resume matcher and export them to CSV

**Student**
- Register, fill in a profile and upload a resume (PDF, DOC or DOCX, up to 5 MB)
- Browse approved drives they're eligible for and apply (eligibility and duplicates are checked). Drives closing within a week are marked
- Once placed, a student can't apply to more drives (the one-offer rule; set `ONE_OFFER_POLICY=false` to turn it off)
- Track application status, with the date of every step (applied, shortlisted, interview, offer), interviews (with an "Add to calendar" file) and feedback, export their history to CSV, and check how well their resume matches a drive

## Stack

- Flask, Flask-JWT-Extended (role-based access), SQLAlchemy on SQLite
- Vue 3 and Vue Router from a CDN, Bootstrap 5, Chart.js
- Redis for caching, Celery and Celery Beat for exports, daily deadline reminders and the monthly report

## Running it with Docker

```bash
docker compose up --build
```

This starts the web app (gunicorn), Redis, a Celery worker and Celery beat, then serves the app on http://localhost:5000. The database, resumes and exports live in Docker volumes. Put `SECRET_KEY`, `JWT_SECRET_KEY` and the mail settings in a `.env` file next to `docker-compose.yml` if you need them.

## Running it locally

```bash
cd backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python seed.py        # creates the tables and the admin account
python run.py         # http://localhost:5000
```

The first start creates demo accounts. Change or remove them before deploying anywhere:

| Role | Email | Password |
| --- | --- | --- |
| Admin | `admin@ppa.com` | `admin123` |
| Company | `recruiter@northwind.example` | `company123` |
| Student | `student@ppa.com` | `student123` |

`python seed.py --demo` adds more made-up companies, drives, students and applications at different stages, which is what the screenshots show. Those accounts all use the password `demo1234` (for example `priya.n@uni.example` or `hr@brightpath.example`).

CSV exports and scheduled emails need Redis and Celery. Start them in separate terminals from `backend/` with the virtualenv active:

```bash
redis-server
celery -A celery_worker.celery worker --loglevel=info
celery -A celery_worker.celery beat --loglevel=info
```

The rest of the app works without Redis; caching is simply skipped.

## Configuration

All optional for local use:

| Variable | Default |
| --- | --- |
| `SECRET_KEY`, `JWT_SECRET_KEY` | generated once and saved in `backend/instance/`, so every process shares them; set them explicitly in production |
| `DATABASE_URL` | `sqlite:///backend/ppa.db` |
| `REDIS_URL` | `redis://localhost:6379/1` |
| `CELERY_BROKER_URL`, `CELERY_RESULT_BACKEND` | `redis://localhost:6379/0` |
| `MAIL_USERNAME`, `MAIL_PASSWORD`, `ADMIN_EMAIL` | used by the reminder and report tasks |
| `ONE_OFFER_POLICY` | `true`: placed students can't apply to more drives or get deadline reminders |

Resumes are stored in `backend/instance/resumes/` and CSV exports in `backend/instance/exports/`, both under random file names and outside the folder Flask serves publicly. An upload has to really be a PDF or Word file, not just be named like one, and uploading a new resume deletes the old one. Exports are deleted after a day.

Passwords need at least 8 characters. After 5 wrong passwords for one email from one address, logins for it are refused for 15 minutes; the count is kept in Redis so all workers share it.

## Layout

```
backend/
  app.py, config.py, models.py   app factory, settings, database models
  routes/                        auth, admin, company and student endpoints
  tasks/                         Celery jobs: exports, reminders, reports
  ats.py                         resume keyword matching
  tests/
frontend/
  index.html, app.js             Vue app, router and API client
  components/                    pages for each role
```

`api.yaml` is an OpenAPI 3 description of every endpoint (a test fails if a route is missing from it), and [docs/how-it-works.md](docs/how-it-works.md) explains the approval, application and background-job rules.

## Tests

```bash
cd backend
pytest
```

The tests use an in-memory database and don't need Redis.

## License

MIT, see [LICENSE](LICENSE).
