import io

from extensions import db
from models import User
from tests.test_student import setup_student_and_drive


def login(client, email, password):
    res = client.post('/api/auth/login', json={'email': email, 'password': password})
    return res.json


def test_deactivated_user_loses_access_with_existing_tokens(client, app):
    su_id, _, _ = setup_student_and_drive(app)
    tokens = login(client, 'stud@hire.com', 'pass123')
    headers = {'Authorization': f"Bearer {tokens['access_token']}"}
    assert client.get('/api/student/profile', headers=headers).status_code == 200

    with app.app_context():
        db.session.get(User, su_id).is_active = False
        db.session.commit()

    assert client.get('/api/student/profile', headers=headers).status_code == 403
    refresh = client.post('/api/auth/refresh',
                          headers={'Authorization': f"Bearer {tokens['refresh_token']}"})
    assert refresh.status_code == 403


def test_resume_gets_random_name_outside_static_folder(client, app, tmp_path):
    app.config['RESUME_FOLDER'] = str(tmp_path)
    setup_student_and_drive(app)
    headers = {'Authorization': f"Bearer {login(client, 'stud@hire.com', 'pass123')['access_token']}"}

    res = client.post('/api/student/profile/resume', headers=headers,
                      data={'resume': (io.BytesIO(b'%PDF-1.4 test'), 'resume.pdf')},
                      content_type='multipart/form-data')
    assert res.status_code == 200
    path = res.json['resume_path']
    name = path.rsplit('/', 1)[1]
    assert name.endswith('.pdf') and 'resume.pdf' not in name
    assert (tmp_path / name).exists()

    assert client.get(path).data == b'%PDF-1.4 test'
    assert client.get('/api/student/serve-resume/resume_1_resume.pdf').status_code == 404
    assert client.get('/api/student/serve-resume/..%2Fconfig.py').status_code == 404


def test_errors_do_not_leak_details(client, app):
    @app.route('/boom')
    def boom():
        raise RuntimeError('secret internals')

    res = client.get('/boom')
    assert res.status_code == 500
    assert 'secret internals' not in res.get_data(as_text=True)
