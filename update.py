#!/usr/bin/env python3
# 一键更新：抓最新 release -> 写死进 index.html
# 用法：python update.py
import json, ssl, urllib.request, re, sys, io, time, os, datetime
from pathlib import Path

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
CTX = ssl.create_default_context()
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124.0 Safari/537.36'

SITE = Path(__file__).resolve().parent / "site" / "index.html"

# (repo, mode, exclude, ext)
REPOS = [
    ('tiann/KernelSU',                           'release', '',        'apk'),
    ('KernelSU-Next/KernelSU-Next',              'release', 'spoofed', 'apk'),
    ('SukiSU-Nova/SukiSU-Nova',                  'arm64',   '',        'apk'),
    ('Rouyashiki/YukiSU',                        'arm64',   '',        'apk'),
    ('bmax121/APatch',                           'signed',  '',        'apk'),
    ('Xposed-Modules-Repo/com.daxiaamu.oplusbox', 'release', '',       'apk'),
    ('LSPosed/ZygiskNext',                       'release', '',        'zip'),
    ('CYB3R0ID694/Shark-Moto',                   'release', '',        'apk'),
    ('hmascs/KSuRoot',                           'release', '',        'apk'),
    ('snothin/GhostSam',                         'release', '',        'apk'),
    ('aapplle/uhidroot',                         'release', '',        'apk'),
]

def get(url, timeout=35):
    headers = {'User-Agent': UA, 'Accept': 'application/vnd.github+json'}
    token = os.environ.get('GITHUB_TOKEN', '')
    if token and url.startswith('https://api.github.com/'):
        headers['Authorization'] = 'Bearer ' + token
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=timeout, context=CTX) as r:
        return r.read().decode('utf-8', 'replace'), r.geturl()

def pick(assets, mode, exclude, ext):
    rx = re.compile(r'\.' + ext + r'$', re.I)
    lst = [a for a in assets if rx.search(a.get('name', ''))]
    if exclude:
        f = [a for a in lst if exclude.lower() not in a.get('name', '').lower()]
        if f: lst = f
    if not lst: return None
    if mode:
        h = [a for a in lst if mode.lower() in a.get('name', '').lower()]
        if h: lst = h
    lst.sort(key=lambda a: -(a.get('size') or 0))
    return lst[0]

def via_api(repo):
    d, _ = get(f'https://api.github.com/repos/{repo}/releases/latest')
    j = json.loads(d)
    return j.get('tag_name', ''), j.get('assets', [])

def via_html(repo):
    _, final = get(f'https://github.com/{repo}/releases/latest')
    tag = final.rstrip('/').split('/')[-1]
    html, _ = get(f'https://github.com/{repo}/releases/expanded_assets/{tag}')
    out = []
    for m in re.finditer(r'href="(/' + re.escape(repo) + r'/releases/download/[^"]+)"', html):
        href = m.group(1)
        tail = html[m.end():m.end() + 400]
        sz = re.search(r'([\d.]+)\s*(KB|MB|GB|Bytes)', tail)
        size = 0
        if sz:
            size = int(float(sz.group(1)) *
                       {'KB': 1024, 'MB': 1048576, 'GB': 1073741824, 'Bytes': 1}[sz.group(2)])
        out.append({'name': href.rsplit('/', 1)[-1], 'size': size,
                    'browser_download_url': 'https://github.com' + href})
    return tag, out

def fmt_size(n):
    if not n: return ''
    if n < 1024: return f'{n} B'
    u = ['KB', 'MB', 'GB']; i = -1
    n = float(n)
    while n >= 1024 and i < len(u) - 1:
        n /= 1024; i += 1
    return (f'{n:.2f}' if n < 10 else f'{n:.1f}') + ' ' + u[i]

print("抓取最新版本…")
rel = {}
for repo, mode, exclude, ext in REPOS:
    try:
        tag, assets = via_api(repo); src = 'API'
    except Exception:
        try:
            tag, assets = via_html(repo); src = 'HTML'
        except Exception as e:
            print(f"  ✗ {repo:<44} {str(e)[:40]}"); continue
    a = pick(assets, mode, exclude, ext)
    if not a:
        print(f"  ✗ {repo:<44} 没有 .{ext} 资产"); continue
    rel[repo] = {'tag': tag, 'url': a['browser_download_url'],
                 'size': a['size'], 'name': a['name']}
    print(f"  ✓ {repo:<44} [{src}] {tag:<18} {fmt_size(a['size']):>9}")
    time.sleep(0.4)

if not rel:
    print("\n一个都没抓到，页面保持原样"); sys.exit(1)

s = open(SITE, encoding='utf-8').read()
TODAY = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).date().isoformat()
changed = 0

for repo, info in rel.items():
    pat = re.compile(r'(<a class="row" data-repo="' + re.escape(repo) +
                     r'"[^>]*?href=")([^"]*)(".*?</a>)', re.S)
    m = pat.search(s)
    if not m: continue
    s = s[:m.start()] + m.group(1) + info['url'] + m.group(3) + s[m.end():]
    m2 = re.compile(r'(<a class="row" data-repo="' + re.escape(repo) +
                    r'".*?<span class="cd">)([^<]*)(</span>)', re.S).search(s)
    if m2:
        if info['size']:
            new_cd = fmt_size(info['size']) + ' · ' + info['tag']
        else:
            # HTML 退路解析不到大小：保留页面原有大小，只换版本号，绝不写空
            m_old = re.match(r'\s*(.+?)\s*·', m2.group(2))
            old_size = m_old.group(1) if m_old else ''
            new_cd = (old_size + ' · ' + info['tag']) if old_size else info['tag']
            print(f"    ! {repo} 大小解析失败，保留原有「{old_size}」")
        s = s[:m2.start()] + m2.group(1) + new_cd + m2.group(3) + s[m2.end():]
        changed += 1

# 更新日期徽章
s = re.sub(r'链接更新于 \d{4}-\d{2}-\d{2}', f'链接更新于 {TODAY}', s)

open(SITE, 'w', encoding='utf-8').write(s)
print(f"\n已更新 {changed} 行，日期徽章 -> {TODAY}")
print("大小:", len(s.encode('utf-8')), "字节")