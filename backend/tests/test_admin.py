import json
from werkzeug.security import generate_password_hash
from extensions import db
from datetime import date, timedelta
from models import User, Company, Student, PlacementDrive, Application

def create_admin(app):
    with app.app_context():
        if not User.query.filter_by(email="admin@ppa.com").first():
            admin_user = User(
                email="admin@ppa.com",
                password_hash=generate_password_hash("admin123"),
                role="admin",
                is_active=True
            )
            db.session.add(admin_user)
            db.session.commit()

def get_admin_token(client, app):
    create_admin(app)
    res = client.post('/api/auth/login', json={
        "email": "admin@ppa.com",
        "password": "admin123"
    })
    return res.json['access_token']

def test_admin_dashboard_stats(client, app):
    token = get_admin_token(client, app)
    res = client.get('/api/admin/dashboard', headers={'Authorization': f'Bearer {token}'})
    assert res.status_code == 200
    data = res.json
    assert 'total_students' in data
    assert 'total_companies' in data
    assert 'total_drives' in data
    assert 'total_applications' in data

def test_admin_company_approval_and_toggle(client, app):
    token = get_admin_token(client, app)
    
    with app.app_context():
        u = User(email="comp@test.com", password_hash=generate_password_hash("pass"), role="company")
        db.session.add(u)
        db.session.flush()
        c = Company(user_id=u.id, name="Test Corp", industry="Tech", location="Bangalore")
        db.session.add(c)
        db.session.commit()
        comp_id = c.id

    res = client.get('/api/admin/companies', headers={'Authorization': f'Bearer {token}'})
    assert res.status_code == 200
    assert len(res.json) == 1

    res = client.patch(f'/api/admin/companies/{comp_id}/approve', headers={'Authorization': f'Bearer {token}'})
    assert res.status_code == 200

    with app.app_context():
        comp = db.session.get(Company, comp_id)
        assert comp.approval_status == 'approved'

    res = client.patch(f'/api/admin/companies/{comp_id}/toggle-active', headers={'Authorization': f'Bearer {token}'})
    assert res.status_code == 200
    assert res.json['is_active'] is False

def test_admin_student_search_and_toggle(client, app):
    token = get_admin_token(client, app)

    with app.app_context():
        u = User(email="stud@test.com", password_hash=generate_password_hash("pass"), role="student")
        db.session.add(u)
        db.session.flush()
        s = Student(user_id=u.id, full_name="Alice Wonderland", branch="CSE", cgpa=8.5, year=4, phone="9876543210")
        db.session.add(s)
        db.session.commit()
        stud_id = s.id

    res = client.get('/api/admin/students?search=Alice', headers={'Authorization': f'Bearer {token}'})
    assert res.status_code == 200
    assert len(res.json) == 1
    assert res.json[0]['full_name'] == "Alice Wonderland"

    res = client.patch(f'/api/admin/students/{stud_id}/toggle-active', headers={'Authorization': f'Bearer {token}'})
    assert res.status_code == 200
    assert res.json['is_active'] is False


def test_admin_lists_page_when_asked(client, app):
    token = get_admin_token(client, app)
    with app.app_context():
        for i in range(7):
            u = User(email=f"s{i}@test.com", password_hash="x", role="student", is_active=(i != 0))
            db.session.add(u)
            db.session.flush()
            db.session.add(Student(user_id=u.id, full_name=f"Student {i}", branch="CSE", cgpa=8, year=4))
        db.session.commit()
    auth = {'Authorization': f'Bearer {token}'}

    # no page: the plain list, as before
    assert len(client.get('/api/admin/students', headers=auth).json) == 7

    first = client.get('/api/admin/students?page=1&per_page=3', headers=auth).json
    assert (first['total'], first['pages'], len(first['items'])) == (7, 3, 3)
    last = client.get('/api/admin/students?page=3&per_page=3', headers=auth).json
    assert len(last['items']) == 1
    seen = {s['id'] for p in (1, 2, 3)
            for s in client.get(f'/api/admin/students?page={p}&per_page=3', headers=auth).json['items']}
    assert len(seen) == 7

    # bad values fall back instead of erroring; per_page is capped
    odd = client.get('/api/admin/students?page=abc&per_page=5000', headers=auth).json
    assert odd['page'] == 1 and odd['per_page'] == 100

    blacklisted = client.get('/api/admin/students?status=blacklisted&page=1', headers=auth).json
    assert [s['full_name'] for s in blacklisted['items']] == ['Student 0']
    assert client.get('/api/admin/students?status=active&page=1', headers=auth).json['total'] == 6


def test_branch_stats(client, app):
    from models import Placement
    with app.app_context():
        cu = User(email="br_comp@test.com", password_hash=generate_password_hash("pass"), role="company")
        db.session.add(cu)
        db.session.flush()
        c = Company(user_id=cu.id, name="BranchCo", approval_status="approved")
        db.session.add(c)
        db.session.flush()
        d = PlacementDrive(company_id=c.id, job_title="Dev", status="approved",
                           application_deadline=date.today() + timedelta(days=5))
        db.session.add(d)
        students = []
        for i, branch in enumerate(["CSE", "cse ", "ECE", None]):
            u = User(email=f"br{i}@test.com", password_hash=generate_password_hash("pass"), role="student")
            db.session.add(u)
            db.session.flush()
            s = Student(user_id=u.id, full_name=f"S{i}", branch=branch)
            db.session.add(s)
            students.append(s)
        db.session.flush()
        a = Application(student_id=students[0].id, drive_id=d.id, status="placed")
        db.session.add(a)
        db.session.flush()
        db.session.add(Placement(application_id=a.id, student_id=students[0].id, company_id=c.id, job_title="Dev"))
        db.session.commit()

    headers = {'Authorization': f'Bearer {get_admin_token(client, app)}'}
    rows = client.get('/api/admin/stats/branches', headers=headers).json
    assert rows[0] == {'branch': 'CSE', 'students': 2, 'placed': 1, 'rate': 50}
    assert {'branch': 'Not set', 'students': 1, 'placed': 0, 'rate': 0} in rows
