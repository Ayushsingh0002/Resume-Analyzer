import io
from app import create_app
from matcher import match_skills

def test_health_and_headers():
    client = create_app().test_client()
    response = client.get('/api/health')
    assert response.json == {'status': 'ok'}
    assert response.headers['Cache-Control'] == 'no-store'
    assert client.get('/').status_code == 200

def test_missing_and_fake_pdf():
    client = create_app().test_client()
    assert client.post('/api/analyze').status_code == 400
    assert client.post('/api/parse-resume', data={'resume': (io.BytesIO(b'fake'), 'fake.pdf')}).status_code == 422

def test_real_pdf():
    client = create_app().test_client()
    with open('tests/fixtures/sample.pdf', 'rb') as pdf:
        result = client.post('/api/analyze', data={'resume': (pdf, 'sample.pdf'), 'job_description': 'Python SQL'})
    assert result.status_code == 200
    assert isinstance(result.json['skills'], list)

def test_case_insensitive_match():
    assert match_skills(['python'], ['Python'])['matched'] == ['python']
