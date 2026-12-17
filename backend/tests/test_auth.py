def test_ping_route(client):
    """Test that the ping route returns a 200 OK status."""
    response = client.get('/api/auth/ping')
    
    assert response.status_code == 200
    assert response.json['status'] == 'auth route working'

def test_student_registration_and_login(client):
    """Test full flow: registering a student and then logging in to get a JWT."""
    
    # 1. Register a student
    register_data = {
        "email": "teststudent@ppa.com",
        "password": "password123",
        "full_name": "Test Student",
        "branch": "CSE"
    }
    
    response = client.post('/api/auth/register/student', json=register_data)
    assert response.status_code == 201
    assert response.json['message'] == 'Registration successful.'
    
    # 2. Try logging in with the newly created student
    login_data = {
        "email": "teststudent@ppa.com",
        "password": "password123"
    }
    
    login_response = client.post('/api/auth/login', json=login_data)
    assert login_response.status_code == 200
    
    # 3. Verify we received a JWT token!
    assert 'access_token' in login_response.json


def _register(client, **overrides):
    data = {"email": "new@uni.edu", "password": "longenough1", "full_name": "New Student"}
    data.update(overrides)
    return client.post('/api/auth/register/student', json=data)


def test_registration_rejects_short_password_and_bad_email(client):
    res = _register(client, password="short")
    assert res.status_code == 400 and "at least 8" in res.json["error"]
    assert _register(client, email="not-an-email").status_code == 400
    assert _register(client, email="a b@uni.edu").status_code == 400
    res = client.post('/api/auth/register/company', json={"email": "hr@co.com", "password": "1234", "name": "Co"})
    assert res.status_code == 400
    assert _register(client).status_code == 201


def test_login_is_blocked_after_five_failures(client):
    assert _register(client).status_code == 201
    for _ in range(5):
        assert client.post('/api/auth/login', json={"email": "new@uni.edu", "password": "wrong"}).status_code == 401

    blocked = client.post('/api/auth/login', json={"email": "new@uni.edu", "password": "longenough1"})
    assert blocked.status_code == 429
    assert int(blocked.headers["Retry-After"]) > 0

    # other accounts are not affected
    assert _register(client, email="other@uni.edu").status_code == 201
    assert client.post('/api/auth/login', json={"email": "other@uni.edu", "password": "longenough1"}).status_code == 200


def test_successful_login_resets_the_count(client):
    assert _register(client).status_code == 201
    for _ in range(4):
        client.post('/api/auth/login', json={"email": "new@uni.edu", "password": "wrong"})
    assert client.post('/api/auth/login', json={"email": "new@uni.edu", "password": "longenough1"}).status_code == 200
    for _ in range(4):
        assert client.post('/api/auth/login', json={"email": "new@uni.edu", "password": "wrong"}).status_code == 401
    assert client.post('/api/auth/login', json={"email": "new@uni.edu", "password": "longenough1"}).status_code == 200
