from extensions import db
import eligibility
from models import Application, Company, Placement, PlacementDrive, Student, User
from seed import DEMO_APPLICATIONS, _seed, seed_demo


def test_demo_data_is_consistent_and_idempotent(app, client):
    _seed()
    seed_demo()
    seed_demo()  # second run adds nothing
    assert Application.query.count() == len(DEMO_APPLICATIONS)
    assert Placement.query.count() == sum(1 for *_, status in DEMO_APPLICATIONS if status == 'placed')
    assert Company.query.filter_by(approval_status='pending').count() == 1
    for application in Application.query.all():
        drive = db.session.get(PlacementDrive, application.drive_id)
        assert drive.status == 'approved'

    res = client.post('/api/auth/login', json={'email': 'priya.n@uni.example', 'password': 'demo1234'})
    assert res.status_code == 200
    token = res.json['access_token']
    apps = client.get('/api/student/applications', headers={'Authorization': f'Bearer {token}'})
    assert apps.status_code == 200


def test_seed_uses_no_real_company_domains(app):
    _seed()
    seed_demo()
    for user in User.query.all():
        assert user.email.endswith(('.example', '@ppa.com')), user.email


def test_demo_applicants_meet_the_drive_rules(app):
    _seed()
    seed_demo()
    for application in Application.query.all():
        student = db.session.get(Student, application.student_id)
        drive = db.session.get(PlacementDrive, application.drive_id)
        eligible, reasons = eligibility.check(student, drive.eligibility_cgpa, drive.eligibility_branch, drive.eligibility_year)
        assert eligible, (student.full_name, drive.job_title, reasons)
