#!/usr/bin/env python3
"""Tell IndexNow search engines (Bing, Yandex, Seznam, Naver; Bing feeds ChatGPT search) about changed URLs.
Run after a deploy:  python3 build/indexnow.py            (all sitemap URLs)
                     python3 build/indexnow.py /schools/x/ /lists/y/   (specific paths)
"""
import json, re, sys, urllib.request
KEY = '302fa83018e9d7a991ff3b39f488fe63'
HOST = 'schoolguru.com.au'
if len(sys.argv) > 1:
    urls = [f'https://{HOST}' + p if p.startswith('/') else p for p in sys.argv[1:]]
else:
    sm = open('public/sitemap.xml', encoding='utf-8').read()
    urls = re.findall(r'<loc>(.*?)</loc>', sm)
body = json.dumps({'host': HOST, 'key': KEY, 'keyLocation': f'https://{HOST}/{KEY}.txt', 'urlList': urls[:10000]}).encode()
req = urllib.request.Request('https://api.indexnow.org/indexnow', body, {'Content-Type': 'application/json; charset=utf-8'})
try:
    with urllib.request.urlopen(req, timeout=30) as r:
        print(f'IndexNow: {r.status} for {len(urls)} URLs')
except urllib.error.HTTPError as e:
    print(f'IndexNow: HTTP {e.code} {e.read()[:200]!r}')
