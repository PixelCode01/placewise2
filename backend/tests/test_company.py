from datetime import date, timedelta
from werkzeug.security import generate_password_hash
from extensions import db
from models import User, Company, Student, PlacementDrive, Application, Placement

def setup_company(app, approved=True):
    with app.app_context():
        u = User(email="tech@corp.com", password_hash=generate_password_hash("pass123"), role="company")
        db.session.add(u)
        db.session.flush()
        c = Company(user_id=u.id, name="TechCorp", approval_status="approved" if approved else "pending")
        db.session.add(c)
        db.session.commit()
        return u.id, c.id

def test_company_create_drive_and_status_flow(client, app):
    u_id, c_id = setup_company(app, approved=True)
    
    login_res = client.post('/api/auth/login', json={"email": "tech@corp.com", "password": "pass123"})
    token = login_res.json['access_token']
    headers = {'Authorization': f'Bearer {token}'}

    # 1. Create drive
    drive_data = {
        "job_title": "Software Engineer",
        "job_description": "Looking for Python, SQL, and Flask developer",
        "salary": "12 LPA",
        "application_deadline": (date.today() + timedelta(days=10)).isoformat(),
        "eligibility_branch": "CSE,ECE",
        "eligibility_cgpa": 7.5,
        "eligibility_year": 4
    }
    create_res = client.post('/api/company/drives', json=drive_data, headers=headers)
    assert create_res.status_code == 201
    drive_id = create_res.json['id']

    # 2. Add applicant
    with app.app_context():
        su = User(email="student@ppa.com", password_hash=generate_password_hash("pass"), role="student")
        db.session.add(su)
        db.session.flush()
        s = Student(user_id=su.id, full_name="Bob Test", branch="CSE", cgpa=8.0, year=4, skills="Python, SQL, Flask")
        db.session.add(s)
        db.session.flush()
        app_rec = Application(student_id=s.id, drive_id=drive_id, status="applied")
        db.session.add(app_rec)
        db.session.commit()
        app_id = app_rec.id

    # 3. View applications
    apps_res = client.get(f'/api/company/drives/{drive_id}/applications', headers=headers)
    assert apps_res.status_code == 200
    assert len(apps_res.json) == 1

    # 4. ATS rank applicants while in applied state
    ats_res = client.get(f'/api/company/drives/{drive_id}/ats-rank', headers=headers)
    assert ats_res.status_code == 200
    assert len(ats_res.json) == 1
    assert ats_res.json[0]['score'] > 0

    # 5. Status progression: applied -> shortlisted -> interview -> offer -> placed
    s1 = client.patch(f'/api/company/applications/{app_id}/status', json={"status": "shortlisted"}, headers=headers)
    assert s1.status_code == 200

    s2 = client.patch(f'/api/company/applications/{app_id}/status', json={"status": "interview", "interview_date": "2026-08-10T10:00:00"}, headers=headers)
    assert s2.status_code == 200

    s3 = client.patch(f'/api/company/applications/{app_id}/status', json={"status": "offer"}, headers=headers)
    assert s3.status_code == 200

    s4 = client.patch(f'/api/company/applications/{app_id}/status', json={"status": "placed"}, headers=headers)
    assert s4.status_code == 200
    # this application was made without a history; the steps since then are kept
    steps = [e['status'] for e in s4.json['application']['timeline']]
    assert steps == ['shortlisted', 'interview', 'offer', 'placed']
    assert all(e['at'] for e in s4.json['application']['timeline'])

    with app.app_context():
        placement = Placement.query.filter_by(student_id=1).first()
        assert placement is not None
        assert placement.salary == "12 LPA"


def company_headers(client, app):
    setup_company(app, approved=True)
    token = client.post('/api/auth/login', json={"email": "tech@corp.com", "password": "pass123"}).json['access_token']
    return {'Authorization': f'Bearer {token}'}


def test_create_drive_validates_input(client, app):
    headers = company_headers(client, app)
    deadline = (date.today() + timedelta(days=10)).isoformat()
    post = lambda body: client.post('/api/company/drives', json=body, headers=headers)
    base = {"job_title": "SDE", "application_deadline": deadline}
    assert post({**base, "eligibility_cgpa": "high"}).status_code == 400
    assert post({**base, "eligibility_cgpa": 12}).status_code == 400
    assert post({**base, "eligibility_cgpa": "nan"}).status_code == 400
    assert post({**base, "eligibility_cgpa": "-inf"}).status_code == 400
    assert post({**base, "eligibility_year": 2.5}).status_code == 400
    assert post({**base, "application_deadline": 20260101}).status_code == 400
    assert post({**base, "job_title": "   "}).status_code == 400
    assert client.post('/api/company/drives', data='x', headers=headers).status_code == 400
    ok = post({**base, "eligibility_cgpa": "7.25", "eligibility_year": "4"})
    assert ok.status_code == 201
    assert ok.json['drive']['eligibility_cgpa'] == 7.25 and ok.json['drive']['eligibility_year'] == 4


def test_company_profile_update_validates_input(client, app):
    headers = company_headers(client, app)
    put = lambda body: client.put('/api/company/profile', json=body, headers=headers)
    assert client.put('/api/company/profile', data='x', headers=headers).status_code == 400
    assert put({"name": ""}).status_code == 400
    assert put({"website": 5}).status_code == 400
    res = put({"industry": "  Software ", "location": "Pune"})
    assert res.status_code == 200
    assert res.json['industry'] == 'Software'


def application_for(app, company_id, skills="Python", name="Bob Test"):
    with app.app_context():
        drive = PlacementDrive(company_id=company_id, job_title="Engineer", status="approved",
                               application_deadline=date.today() + timedelta(days=10))
        su = User(email="applicant@ppa.com", password_hash=generate_password_hash("pass"), role="student")
        db.session.add_all([drive, su])
        db.session.flush()
        s = Student(user_id=su.id, full_name=name, branch="CSE", cgpa=8.0, year=4, skills=skills)
        db.session.add(s)
        db.session.flush()
        a = Application(student_id=s.id, drive_id=drive.id, status="offer")
        db.session.add(a)
        db.session.commit()
        return drive.id, a.id


def test_status_update_rejects_bad_input_instead_of_crashing(client, app):
    headers = company_headers(client, app)
    with app.app_context():
        company_id = Company.query.filter_by(name="TechCorp").one().id
    _, app_id = application_for(app, company_id)
    url = f'/api/company/applications/{app_id}/status'

    res = client.patch(url, json={"status": "placed", "joining_date": "next monday"}, headers=headers)
    assert res.status_code == 400
    assert 'joining_date' in res.json['error']

    assert client.patch(url, json=["placed"], headers=headers).status_code == 400
    assert client.patch(url, json={"feedback": "x" * 2001}, headers=headers).status_code == 400

    res = client.patch(url, json={"status": "placed", "joining_date": "2026-07-01", "feedback": "Welcome"}, headers=headers)
    assert res.status_code == 200
    with app.app_context():
        placement = Placement.query.filter_by(application_id=app_id).one()
        assert placement.joining_date == date(2026, 7, 1)
        assert db.session.get(Application, app_id).company_feedback == "Welcome"


def test_timeline_for_applications_without_history(app):
    with app.app_context():
        application = Application(student_id=1, drive_id=1, status='interview')
        assert [e['status'] for e in application.timeline()] == ['applied', 'interview']
        application.record('offer')
        assert [e['status'] for e in application.timeline()] == ['offer']
