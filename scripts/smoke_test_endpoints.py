import requests, json
base = 'http://127.0.0.1:5000'

try:
    r = requests.post(base + '/api/tools/fertilizer-recommendation', json={"crop":"Wheat","N":50,"P":20,"K":30,"ph":6.5}, timeout=10)
    print('Fertilizer response:', r.status_code)
    print(r.text)
except Exception as e:
    print('Fertilizer request error:', e)

try:
    r = requests.get(base + '/forum', timeout=10)
    print('/forum status', r.status_code, 'len', len(r.text))
except Exception as e:
    print('/forum request error:', e)

try:
    r = requests.get(base + '/api/forum/posts', timeout=10)
    print('forum posts GET', r.status_code, r.text)
except Exception as e:
    print('forum posts GET error:', e)

try:
    r = requests.post(base + '/api/forum/posts', json={'title':'Test','content':'Hello','author':'Me'}, timeout=10)
    print('forum create', r.status_code, r.text)
except Exception as e:
    print('forum create error:', e)

try:
    r = requests.get(base + '/api/forum/posts', timeout=10)
    print('forum posts after', r.status_code, r.text)
except Exception as e:
    print('forum posts GET error 2:', e)

try:
    r = requests.get(base + '/api/seedlings/info', timeout=10)
    print('seedlings info', r.status_code, r.text)
except Exception as e:
    print('seedlings info error:', e)
