from datetime import date, datetime, timedelta, timezone
from sqlalchemy.exc import IntegrityError, OperationalError
from werkzeug.security import generate_password_hash
from extensions import db
from models import User, Company, Student, PlacementDrive, Application, Placement

PIPELINE = ['applied', 'shortlisted', 'interview', 'offer', 'placed']


def init_db(app):
    # Several processes start at once (gunicorn workers, Celery worker and
    # beat) and all run this. Whoever loses the race to create the tables or
    # the demo accounts just rolls back instead of crashing on startup.
    with app.app_context():
        try:
            db.create_all()
        except OperationalError:
            db.session.rollback()
        try:
            _seed()
        except (IntegrityError, OperationalError):  # duplicate or "database is locked"
            db.session.rollback()


def _seed():
    if not User.query.filter_by(role='admin').first():
        admin = User(
            email='admin@ppa.com',
            password_hash=generate_password_hash('admin123'),
            role='admin'
        )
        db.session.add(admin)

    if not User.query.filter_by(email='student@ppa.com').first():
        student_user = User(
            email='student@ppa.com',
            password_hash=generate_password_hash('student123'),
            role='student'
        )
        db.session.add(student_user)
        db.session.flush()

        student = Student(
            user_id=student_user.id,
            full_name='Alex Johnson',
            branch='Computer Science',
            cgpa=8.85,
            year=4,
            phone='+91 9876543210',
            skills='Python, JavaScript, SQL, Flask, Vue.js, Git',
            linkedin='https://linkedin.com/in/alexjohnson'
        )
        db.session.add(student)

    if not User.query.filter_by(email='recruiter@northwind.example').first():
        company_user = User(
            email='recruiter@northwind.example',
            password_hash=generate_password_hash('company123'),
            role='company'
        )
        db.session.add(company_user)
        db.session.flush()

        company = Company(
            user_id=company_user.id,
            name='Northwind Cloud',
            industry='Cloud Computing & AI',
            location='Bangalore, India',
            website='https://northwind.example',
            hr_contact='Sarah Connor',
            hr_email='recruiter@northwind.example',
            description='Leading enterprise cloud solutions and AI services.',
            approval_status='approved'
        )
        db.session.add(company)
        db.session.flush()

        drive = PlacementDrive(
            company_id=company.id,
            job_title='Software Engineer - Backend',
            job_description='Building scalable cloud services, distributed systems, and backend REST APIs with Python and Go.',
            eligibility_branch='Computer Science, Information Technology, Electronics & Communication',
            eligibility_cgpa=7.5,
            eligibility_year=4,
            salary='18 LPA',
            application_deadline=date.today() + timedelta(days=30),
            status='approved'
        )
        db.session.add(drive)

    db.session.commit()


# Extra sample data for trying the app out: `python seed.py --demo`.
# Every account uses the password "demo1234". All names are made up.
DEMO_COMPANIES = [
    ('hr@brightpath.example', 'Brightpath Analytics', 'Data & Analytics', 'Pune, India', [
        ('Data Analyst', 'SQL, dashboards and reporting for retail clients.', 'Computer Science, Information Technology', 7.0, '9 LPA', 21),
        ('Machine Learning Intern', 'Six-month internship on forecasting models in Python.', 'Computer Science', 8.0, '45k/month', 5),
    ]),
    ('jobs@ironleaf.example', 'Ironleaf Systems', 'Embedded Systems', 'Chennai, India', [
        ('Firmware Engineer', 'C on ARM microcontrollers for industrial sensors.', 'Electronics & Communication, Electrical Engineering', 7.0, '11 LPA', 14),
    ]),
    ('talent@kestrel.example', 'Kestrel Fintech', 'Financial Services', 'Mumbai, India', [
        ('Full Stack Developer', 'Vue and Flask for internal trading tools.', 'Computer Science, Information Technology', 7.5, '14 LPA', 25),
        ('Risk Analyst', 'Credit risk models and stress tests in Python and SQL.', 'Computer Science, Information Technology, Electronics & Communication', 8.0, '12 LPA', 18),
    ]),
    ('careers@tallgrass.example', 'Tallgrass Infra', 'Construction & Infrastructure', 'Ahmedabad, India', [
        ('Graduate Site Engineer', 'Planning and quality checks on metro rail sites.', 'Civil Engineering, Mechanical Engineering', 6.5, '7.5 LPA', 12),
    ]),
    ('hiring@voltaic.example', 'Voltaic Motors', 'Electric Vehicles', 'Bengaluru, India', [
        ('Battery Systems Engineer', 'Pack design and BMS testing for two-wheelers.', 'Electrical Engineering, Electronics & Communication, Mechanical Engineering', 7.0, '10 LPA', 9),
    ]),
]
DEMO_PENDING_COMPANY = ('contact@quarry.example', 'Quarry Robotics', 'Robotics', 'Hyderabad, India')
DEMO_STUDENTS = [
    ('priya.n@uni.example', 'Priya Nair', 'Computer Science', 9.1, 'Python, SQL, Pandas, scikit-learn'),
    ('rahul.m@uni.example', 'Rahul Mehta', 'Information Technology', 8.2, 'JavaScript, Vue.js, Flask, PostgreSQL'),
    ('sneha.k@uni.example', 'Sneha Kulkarni', 'Electronics & Communication', 8.6, 'C, Embedded C, RTOS, PCB design'),
    ('arjun.r@uni.example', 'Arjun Rao', 'Computer Science', 7.8, 'Java, Spring Boot, Python, REST APIs, Docker, Git'),
    ('meera.s@uni.example', 'Meera Shah', 'Electrical Engineering', 7.4, 'MATLAB, C, Power electronics'),
    ('vikram.p@uni.example', 'Vikram Patil', 'Information Technology', 7.1, 'HTML, CSS, JavaScript'),
    ('ananya.i@uni.example', 'Ananya Iyer', 'Computer Science', 8.9, 'Python, Go, Kubernetes, PostgreSQL'),
    ('karan.d@uni.example', 'Karan Desai', 'Mechanical Engineering', 7.6, 'SolidWorks, ANSYS, MATLAB'),
    ('fatima.z@uni.example', 'Fatima Zaidi', 'Civil Engineering', 8.1, 'AutoCAD, STAAD Pro, Primavera'),
    ('rohit.b@uni.example', 'Rohit Bansal', 'Electronics & Communication', 7.2, 'Verilog, C, Python'),
    ('nikhil.j@uni.example', 'Nikhil Joshi', 'Computer Science', 8.4, 'Python, Go, Django, REST APIs, AWS'),
    ('divya.m@uni.example', 'Divya Menon', 'Information Technology', 8.0, 'Python, FastAPI, Docker, PostgreSQL'),
]
# (student index, drive title, status)
DEMO_APPLICATIONS = [
    (0, 'Data Analyst', 'offer'), (0, 'Machine Learning Intern', 'interview'),
    (1, 'Full Stack Developer', 'placed'), (1, 'Data Analyst', 'shortlisted'),
    (2, 'Firmware Engineer', 'placed'), (3, 'Full Stack Developer', 'applied'),
    (3, 'Data Analyst', 'rejected'), (4, 'Firmware Engineer', 'shortlisted'),
    (5, 'Data Analyst', 'applied'),
    (6, 'Risk Analyst', 'placed'), (6, 'Machine Learning Intern', 'shortlisted'),
    (7, 'Battery Systems Engineer', 'interview'), (7, 'Graduate Site Engineer', 'applied'),
    (8, 'Graduate Site Engineer', 'placed'), (9, 'Firmware Engineer', 'applied'),
    (9, 'Battery Systems Engineer', 'shortlisted'), (0, 'Risk Analyst', 'applied'),
    (10, 'Software Engineer - Backend', 'shortlisted'), (11, 'Software Engineer - Backend', 'applied'),
    (0, 'Software Engineer - Backend', 'applied'),
]


def seed_demo():
    """Add sample companies, drives, students and applications (idempotent)."""
    if User.query.filter_by(email=DEMO_STUDENTS[0][0]).first():
        return
    password = generate_password_hash('demo1234')

    def company(email, name, industry, location, status):
        user = User(email=email, password_hash=password, role='company')
        db.session.add(user)
        db.session.flush()
        row = Company(user_id=user.id, name=name, industry=industry, location=location,
                      hr_email=email, approval_status=status)
        db.session.add(row)
        db.session.flush()
        return row

    drives = {}
    for email, name, industry, location, jobs in DEMO_COMPANIES:
        row = company(email, name, industry, location, 'approved')
        for title, description, branch, cgpa, salary, days in jobs:
            drive = PlacementDrive(company_id=row.id, job_title=title, job_description=description,
                                   eligibility_branch=branch, eligibility_cgpa=cgpa, eligibility_year=4,
                                   salary=salary, application_deadline=date.today() + timedelta(days=days),
                                   status='approved')
            db.session.add(drive)
            db.session.flush()
            drives[title] = drive
    company(*DEMO_PENDING_COMPANY, 'pending')

    students = []
    for n, (email, name, branch, cgpa, skills) in enumerate(DEMO_STUDENTS):
        user = User(email=email, password_hash=password, role='student')
        db.session.add(user)
        db.session.flush()
        student = Student(user_id=user.id, full_name=name, branch=branch, cgpa=cgpa, year=4, skills=skills,
                          phone=f'+91 98450 {31207 + n * 1187}')
        db.session.add(student)
        db.session.flush()
        students.append(student)

    # The base seed's Northwind drive takes demo applicants too, when it's there.
    for drive in PlacementDrive.query.filter(PlacementDrive.job_title.notin_(list(drives))):
        drives.setdefault(drive.job_title, drive)
    for index, title, status in DEMO_APPLICATIONS:
        drive = drives.get(title)
        if drive is None:
            continue
        application = Application(student_id=students[index].id, drive_id=drive.id, status=status)
        # A made-up history: one step every few days, ending at the current status.
        steps = ['applied', 'rejected'] if status == 'rejected' else PIPELINE[:PIPELINE.index(status) + 1]
        start = datetime.now(timezone.utc) - timedelta(days=4 * len(steps))
        application.applied_at = start
        for n, step in enumerate(steps):
            application.record(step, start + timedelta(days=4 * n, hours=n * 3))
        if status == 'interview':
            application.interview_date = (datetime.now(timezone.utc) + timedelta(days=3)).replace(
                hour=10, minute=30, second=0, microsecond=0, tzinfo=None)
        db.session.add(application)
        db.session.flush()
        if status == 'placed':
            db.session.add(Placement(application_id=application.id, student_id=students[index].id,
                                     company_id=drive.company_id, job_title=drive.job_title, salary=drive.salary))
    db.session.commit()


if __name__ == '__main__':
    import sys
    from app import create_app
    app = create_app()
    init_db(app)
    if '--demo' in sys.argv:
        with app.app_context():
            seed_demo()
        print('Database initialized with demo data (password for demo accounts: demo1234).')
    else:
        print('Database initialized and seeded successfully.')

