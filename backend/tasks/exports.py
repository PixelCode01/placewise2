import csv
import os
import secrets
import time
from extensions import celery, db
from models import Student, Application, PlacementDrive
from flask import current_app

EXPORT_MAX_AGE = 24 * 3600
FORMULA_START = ('=', '+', '-', '@', '\t', '\r')


def csv_cell(value):
    """Stop spreadsheet apps from running text a student typed as a formula.

    A skill or name like =HYPERLINK(...) is executed by Excel when the
    recruiter opens the export. A leading apostrophe makes it plain text.
    """
    if isinstance(value, str) and value.startswith(FORMULA_START):
        return "'" + value
    return value


class SafeWriter:
    def __init__(self, f):
        self._writer = csv.writer(f)

    def writerow(self, row):
        self._writer.writerow([csv_cell(v) for v in row])


def export_dir():
    # Kept outside the static folder: these files hold applicants' emails,
    # phone numbers and grades. They used to go to frontend/exports/, which
    # Flask served publicly under predictable names.
    return current_app.config.get('EXPORT_FOLDER') or os.path.join(current_app.instance_path, 'exports')


def new_export_file(prefix):
    """Return (path, url) for a new export with an unguessable name, pruning old ones."""
    directory = export_dir()
    os.makedirs(directory, exist_ok=True)
    cutoff = time.time() - EXPORT_MAX_AGE
    for name in os.listdir(directory):
        path = os.path.join(directory, name)
        if name.endswith('.csv') and os.path.getmtime(path) < cutoff:
            os.remove(path)
    filename = f'{prefix}_{secrets.token_urlsafe(16)}.csv'
    return os.path.join(directory, filename), f'/exports/{filename}'


@celery.task(name='tasks.exports.export_student_csv', bind=True)
def export_student_csv(self, student_id):
    student = db.session.get(Student, student_id)
    if not student:
        return {'status': 'error', 'message': 'student not found'}

    apps = Application.query.filter_by(student_id=student.id).order_by(Application.applied_at.desc()).all()

    filepath, url = new_export_file(f'applications_{student_id}')

    with open(filepath, 'w', newline='', encoding='utf-8') as f:
        writer = SafeWriter(f)
        writer.writerow(['Application ID', 'Company', 'Job Title', 'Applied On', 'Status', 'Interview Date', 'Feedback'])
        for a in apps:
            applied_str = a.applied_at.strftime('%Y-%m-%d') if a.applied_at else ''
            interview_str = a.interview_date.strftime('%Y-%m-%d %H:%M') if a.interview_date else ''
            writer.writerow([
                a.id,
                a.drive.company.name if a.drive and a.drive.company else 'N/A',
                a.drive.job_title if a.drive else 'N/A',
                applied_str,
                a.status,
                interview_str,
                a.company_feedback or ''
            ])

    return {'status': 'done', 'file': url}


@celery.task(name='tasks.exports.export_company_drive_csv', bind=True)
def export_company_drive_csv(self, company_id, drive_id):
    drive = PlacementDrive.query.filter_by(id=drive_id, company_id=company_id).first()
    if not drive:
        return {'status': 'error', 'message': 'drive not found'}

    apps = Application.query.filter_by(drive_id=drive.id).order_by(Application.applied_at.desc()).all()

    filepath, url = new_export_file(f'drive_{drive_id}_applicants')

    with open(filepath, 'w', newline='', encoding='utf-8') as f:
        writer = SafeWriter(f)
        writer.writerow(['Application ID', 'Student Name', 'Email', 'Branch', 'CGPA', 'Graduation Year', 'Phone', 'Skills', 'Status', 'Applied On', 'Interview Date', 'Recruiter Notes'])
        for a in apps:
            student = a.student
            applied_str = a.applied_at.strftime('%Y-%m-%d') if a.applied_at else ''
            interview_str = a.interview_date.strftime('%Y-%m-%d %H:%M') if a.interview_date else ''
            writer.writerow([
                a.id,
                student.full_name if student else 'N/A',
                student.user.email if student and student.user else 'N/A',
                student.branch if student and student.branch else 'N/A',
                student.cgpa if student and student.cgpa is not None else 'N/A',
                f"Year {student.year}" if student and student.year else 'N/A',
                student.phone if student and student.phone else 'N/A',
                student.skills if student and student.skills else 'N/A',
                a.status,
                applied_str,
                interview_str,
                a.company_feedback or ''
            ])

    return {'status': 'done', 'file': url}

