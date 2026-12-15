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


def student_headers(client, app):
    setup_student_and_drive(app)
    return {'Authorization': f"Bearer {login(client, 'stud@hire.com', 'pass123')['access_token']}"}


def upload(client, headers, data, name):
    return client.post('/api/student/profile/resume', headers=headers,
                       data={'resume': (io.BytesIO(data), name)}, content_type='multipart/form-data')


def test_resume_must_match_its_extension(client, app, tmp_path):
    app.config['RESUME_FOLDER'] = str(tmp_path)
    headers = student_headers(client, app)
    assert upload(client, headers, b'<html><script>alert(1)</script>', 'cv.pdf').status_code == 400
    assert upload(client, headers, b'MZ\x90\x00', 'cv.docx').status_code == 400
    assert upload(client, headers, b'PK\x03\x04rest', 'cv.docx').status_code == 200
    assert not any(p.suffix == '.pdf' for p in tmp_path.iterdir())


def test_replacing_resume_removes_old_file(client, app, tmp_path):
    app.config['RESUME_FOLDER'] = str(tmp_path)
    headers = student_headers(client, app)
    first = upload(client, headers, b'%PDF-1.4 one', 'a.pdf').json['resume_path']
    second = upload(client, headers, b'%PDF-1.4 two', 'b.pdf').json['resume_path']
    assert len(list(tmp_path.iterdir())) == 1
    assert client.get(first).status_code == 404
    assert client.get(second).data == b'%PDF-1.4 two'


def test_oversized_upload_is_rejected(client, app, tmp_path):
    app.config['RESUME_FOLDER'] = str(tmp_path)
    headers = student_headers(client, app)
    res = upload(client, headers, b'%PDF-' + b'0' * (6 * 1024 * 1024), 'big.pdf')
    assert res.status_code == 413
    assert list(tmp_path.iterdir()) == []


def test_profile_update_validates_fields(client, app):
    headers = student_headers(client, app)
    put = lambda body: client.put('/api/student/profile', headers=headers, json=body)
    assert put({'cgpa': 'nine'}).status_code == 400
    assert put({'cgpa': 11}).status_code == 400
    assert put({'year': 'x'}).status_code == 400
    assert put({'full_name': '   '}).status_code == 400
    assert client.put('/api/student/profile', headers=headers, data='nope').status_code == 400
    res = put({'cgpa': '8.456', 'year': 3, 'skills': '  Python, SQL '})
    assert res.status_code == 200
    assert res.json['cgpa'] == 8.46 and res.json['year'] == 3 and res.json['skills'] == 'Python, SQL'


def test_exports_are_private_and_unguessable(app, tmp_path):
    app.config['EXPORT_FOLDER'] = str(tmp_path)
    from tasks.exports import new_export_file
    with app.app_context():
        path1, url1 = new_export_file('drive_1_applicants')
        path2, url2 = new_export_file('drive_1_applicants')
    assert url1 != url2
    assert path1.startswith(str(tmp_path))
    assert 'frontend' not in path1
    with open(path1, 'w') as f:
        f.write('id\n1\n')
    client = app.test_client()
    res = client.get(url1)
    assert res.status_code == 200 and res.data == b'id\n1\n'
    assert 'attachment' in res.headers['Content-Disposition']
    assert client.get('/exports/drive_1_applicants_export.csv').status_code == 404
