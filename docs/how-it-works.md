# How it works

Setup and running are in the [README](../README.md); every endpoint is in [api.yaml](../api.yaml). This page covers the rules the API enforces.

## Approvals

A company can register straight away, but its account is `pending` until an admin approves it. Until then every company endpoint answers 403. Drives work the same way: a new drive is `pending`, and students only see it once an admin approves it. Admins can also close a drive, or deactivate or blacklist a student or company.

## Applying

A student can apply to an approved drive before its deadline if their branch, CGPA and year meet the drive's requirements. Applying twice to the same drive is refused.

## Application status

Only the company that owns the drive can change an application's status, one step at a time:

```
applied -> shortlisted -> interview -> offer -> placed
   |            |             |          |
   +------------+-------------+----------+--> rejected
```

`placed` and `rejected` are final. Moving an application to `placed` creates a `Placement` record, which is what the admin's placement list and charts count.

## Background jobs

Celery runs these; they need Redis plus the worker and beat processes (Docker Compose starts all of them).

| Job | When | What it does |
| --- | --- | --- |
| Deadline reminder | daily | emails eligible students who haven't applied to a drive that closes in 3 days |
| Interview reminder | daily | emails students whose interview is tomorrow |
| Monthly report | every 30 days | emails the admin a summary of drives, applications and placements |
| CSV export | on request | the student's or company's export runs as a task; the page polls `/tasks/<id>` until the file is ready |

Email needs `MAIL_USERNAME`, `MAIL_PASSWORD` and `ADMIN_EMAIL`. Without Redis the rest of the app still works; only these jobs don't run.

## Logins

Access tokens last 15 minutes and refresh tokens 7 days; the frontend refreshes automatically. Five wrong passwords for one email from one address block that login for 15 minutes.
