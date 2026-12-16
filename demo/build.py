"""Build the read-only demo that GitHub Pages serves.

Creates the demo database (seed.py --demo), signs in as the demo student,
company and admin, and saves what every page's GET requests return into
data.json. demo.js answers those requests in the browser, so the site needs
no server. Changes (applying, approving, ...) are refused with a message.

    python demo/build.py _site
"""
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BACKEND = ROOT / "backend"
OUT = Path(sys.argv[1] if len(sys.argv) > 1 else "_site").resolve()
sys.path.insert(0, str(BACKEND))
os.chdir(BACKEND)

ACCOUNTS = {
    "student": ("priya.n@uni.example", "demo1234"),
    "company": ("hr@brightpath.example", "demo1234"),
    "admin": ("admin@ppa.com", "admin123"),
}


def main(out):
    db_path = os.path.join(tempfile.mkdtemp(), "demo.db")
    from app import create_app
    from extensions import db
    import seed

    app = create_app({
        "SQLALCHEMY_DATABASE_URI": f"sqlite:///{db_path}",
        "REDIS_URL": "redis://127.0.0.1:1/0",  # nothing listens there: no caching
        "UPLOAD_FOLDER": tempfile.mkdtemp(),
    })
    seed.init_db(app)
    with app.app_context():
        seed.seed_demo()

    client = app.test_client()
    responses = {}  # "role GET /api/..." -> [status, body]

    def get(role, path, token=None):
        headers = {"Authorization": f"Bearer {token}"} if token else {}
        res = client.get(path, headers=headers)
        responses[f"{role} {path}"] = [res.status_code, res.get_json()]
        return res.get_json()

    get("public", "/api/auth/public/stats")
    logins = {}
    for role, (email, password) in ACCOUNTS.items():
        res = client.post("/api/auth/login", json={"email": email, "password": password})
        body = res.get_json()
        assert res.status_code == 200, (role, body)
        logins[role] = {**body, "email": email, "password": password}
        token = body["access_token"]

        if role == "student":
            get(role, "/api/student/profile", token)
            get(role, "/api/student/applications", token)
            for drive in get(role, "/api/student/drives", token):
                get(role, f"/api/student/drives/{drive['id']}/ats-check", token)
        elif role == "company":
            get(role, "/api/company/profile", token)
            for drive in get(role, "/api/company/drives", token):
                apps = get(role, f"/api/company/drives/{drive['id']}/applications", token)
                get(role, f"/api/company/drives/{drive['id']}/ats-rank", token)
                for a in apps if isinstance(apps, list) else apps.get("applications", []):
                    get(role, f"/api/company/applications/{a['id']}/student", token)
        else:
            get(role, "/api/admin/dashboard", token)
            get(role, "/api/admin/stats/charts", token)
            get(role, "/api/admin/stats/branches", token)
            get(role, "/api/admin/companies", token)
            get(role, "/api/admin/drives", token)
            get(role, "/api/admin/placements", token)
            for s in get(role, "/api/admin/students", token):
                get(role, f"/api/admin/students/{s['id']}", token)

    for role in logins:  # tokens in the page are placeholders, never real ones
        logins[role]["access_token"] = logins[role]["refresh_token"] = f"demo-{role}"

    out = Path(out)
    if out.exists():
        shutil.rmtree(out)
    shutil.copytree(ROOT / "frontend", out)
    (out / "data.json").write_text(json.dumps({"logins": logins, "responses": responses}))
    shutil.copy(ROOT / "demo" / "demo.js", out / "demo.js")
    page = (out / "index.html").read_text()
    tag = '<script src="app.js'
    assert tag in page
    page = page.replace(tag, '<script src="demo.js"></script>\n    ' + tag, 1)
    (out / "index.html").write_text(page)
    print(f"{len(responses)} responses -> {out}")


if __name__ == "__main__":
    main(OUT)
