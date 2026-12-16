from datetime import date, timedelta
from werkzeug.security import generate_password_hash
from extensions import db
from models import User, Company, Student, PlacementDrive, Application
from tasks.reminders import is_eligible, send_interview_reminders
from tasks.reports import generate_monthly_report
from tasks.exports import export_company_drive_csv

def test_reminder_eligibility_logic(app):  # app: is_eligible looks up placements

    class S:
        id = 0
        cgpa = 8.5
        branch = "CSE"
        year = 4

    class D:
        eligibility_cgpa = 7.5
        eligibility_branch = "CSE,ECE"
        eligibility_year = 4

    eligible, _ = is_eligible(S(), D())
    assert eligible is True

    class S_low:
        id = 0
        cgpa = 6.0
        branch = "CSE"
        year = 4
    eligible, _ = is_eligible(S_low(), D())
    assert eligible is False

def test_monthly_report_generation(app):
    with app.app_context():
        # Setup company, student, drive, application
        cu = User(email="rep_comp@test.com", password_hash=generate_password_hash("pass"), role="company")
        db.session.add(cu)
        db.session.flush()
        c = Company(user_id=cu.id, name="ReportCo", approval_status="approved")
        db.session.add(c)
        db.session.flush()

        d = PlacementDrive(
            company_id=c.id,
            job_title="DevOps Engineer",
            application_deadline=date.today() + timedelta(days=20),
            status="approved"
        )
        db.session.add(d)
        db.session.commit()

        # Run report generation
        result = generate_monthly_report()
        assert "report generated" in result or "Report sent" in result


def test_interview_reminder_task(app):
    with app.app_context():
        result = send_interview_reminders()
        assert "Interview reminders sent" in result



def test_drive_export_does_not_let_cells_run_as_formulas(app):
    import csv
    with app.app_context():
        cu = User(email="exp_comp@test.com", password_hash=generate_password_hash("pass"), role="company")
        su = User(email="exp_student@test.com", password_hash=generate_password_hash("pass"), role="student")
        db.session.add_all([cu, su])
        db.session.flush()
        c = Company(user_id=cu.id, name="ExportCo", approval_status="approved")
        s = Student(user_id=su.id, full_name="=HYPERLINK(\"http://x\",\"cv\")", skills="@SUM(1+1), Python", phone="+91 98765 43210")
        db.session.add_all([c, s])
        db.session.flush()
        d = PlacementDrive(company_id=c.id, job_title="Analyst", status="approved",
                           application_deadline=date.today() + timedelta(days=5))
        db.session.add(d)
        db.session.flush()
        db.session.add(Application(student_id=s.id, drive_id=d.id, status="applied"))
        db.session.commit()

        result = export_company_drive_csv(c.id, d.id)
        name = result['file'].rsplit('/', 1)[1]
        import os
        from tasks.exports import export_dir
        with open(os.path.join(export_dir(), name), newline='', encoding='utf-8') as f:
            rows = list(csv.DictReader(f))
        assert rows[0]['Student Name'] == "'=HYPERLINK(\"http://x\",\"cv\")"
        assert rows[0]['Skills'] == "'@SUM(1+1), Python"
        assert rows[0]['Phone'] == "'+91 98765 43210"
        assert rows[0]['Status'] == "applied"
