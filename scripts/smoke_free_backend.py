"""Exercise free services with a temporary Firebase guest; delete test data afterwards.

Run from repository root: python scripts/smoke_free_backend.py [backend URL]
With no URL, test the local blueprint with real Firebase/Gemini/news APIs.
"""
import io
import sys
from pathlib import Path

import requests
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'ML/AI_DOC_ANALYSER'))
load_dotenv(ROOT / 'ML/AI_DOC_ANALYSER/.env')
from free_features import WEB_KEY, DB, api


def pdf():
    text = ('A tenant in India disputes eviction and the return of a rental deposit. '
            'The landlord must provide thirty days notice under the signed rental contract. '
            'The tenant seeks information on rental disputes and tenant rights.')
    stream = f'BT /F1 12 Tf 50 700 Td ({text}) Tj ET'.encode()
    objects = [b'<< /Type /Catalog /Pages 2 0 R >>',
               b'<< /Type /Pages /Kids [3 0 R] /Count 1 >>',
               b'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 1200 800] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>',
               b'<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>',
               b'<< /Length '+str(len(stream)).encode()+b' >>\nstream\n'+stream+b'\nendstream']
    raw = b'%PDF-1.4\n'; offsets = [0]
    for n, obj in enumerate(objects, 1):
        offsets.append(len(raw)); raw += f'{n} 0 obj\n'.encode()+obj+b'\nendobj\n'
    start = len(raw)
    raw += b'xref\n0 6\n0000000000 65535 f \n'
    raw += b''.join(f'{o:010d} 00000 n \n'.encode() for o in offsets[1:])
    return raw+f'trailer\n<< /Size 6 /Root 1 0 R >>\nstartxref\n{start}\n%%EOF'.encode()


def main():
    base = sys.argv[1].rstrip('/') if len(sys.argv) > 1 else None
    if not base:
        from flask import Flask
        app = Flask(__name__); app.register_blueprint(api); client = app.test_client()
    auth = 'https://identitytoolkit.googleapis.com/v1/accounts:'
    r = requests.post(auth+'signUp', params={'key': WEB_KEY}, json={'returnSecureToken': True}, timeout=30)
    r.raise_for_status(); account = r.json()
    token = account['idToken']; uid = account['localId']; headers = {'Authorization': 'Bearer '+token}

    def post(path, data=None, upload=False):
        if base:
            response = requests.post(base+path, headers=headers, timeout=180,
                **({'files': {'file': ('smoke.pdf', pdf(), 'application/pdf')}} if upload else {'json': data}))
            body = response.json()
        else:
            response = client.post(path, headers=headers,
                **({'data': {'file': (io.BytesIO(pdf()), 'smoke.pdf')}} if upload else {'json': data}))
            body = response.json
        print(path, response.status_code, flush=True)
        assert response.status_code == 200, body
        return body

    try:
        result = post('/chat/get', {'msg': 'Explain what a rental contract is in two sentences.', 'history': []})
        assert result.get('response')
        result = post('/api/v1/upload-case-file', upload=True)
        assert result.get('extracted_terms_count', 0) > 0
        result = post('/api/v1/search-articles', {'days_back': 365, 'max_results': 5})
        print('News articles:', len(result['articles']), flush=True)
        assert result['articles'], 'No news results; analysis not exercised'
        result = post('/api/v1/analyze-articles', {'articles': result['articles'][:2]})
        assert result.get('articles_analyzed', 0) > 0
        print('Chat + upload + news search + analysis passed.', flush=True)
    finally:
        requests.delete(DB+'/profiles/'+uid, headers=headers, timeout=30)
        requests.post(auth+'delete', params={'key': WEB_KEY}, json={'idToken': token}, timeout=30)


if __name__ == '__main__':
    main()
