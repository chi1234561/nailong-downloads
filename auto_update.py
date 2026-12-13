#!/usr/bin/env python3
"""Cloud runner: stage and validate download metadata; Pages publishes site/ only."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone, timedelta
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent
SITE = ROOT / 'site' / 'index.html'
ZONE = timezone(timedelta(hours=8))
ROW = re.compile(r'<a class="row"[^>]*>.*?</a>', re.S)
CD = re.compile(r'(<span class="cd">)([^<]*)(</span>)')
REPO = re.compile(r'\bdata-repo="([^"]+)"')
HREF = re.compile(r'\bhref="([^"]+)"')


def page_rows(text: str) -> list[str]:
    return ROW.findall(text.split('<script>', 1)[0])


def skeleton(text: str) -> str:
    body, marker, scripts = text.partition('<script>')
    def mask(row_match: re.Match) -> str:
        row = row_match.group()
        if REPO.search(row):
            row = HREF.sub('href="__DOWNLOAD_URL__"', row, count=1)
            row = CD.sub(lambda m: m[1] + '__VERSION_AND_SIZE__' + m[3], row, count=1)
        return row
    body = ROW.sub(mask, body)
    body = re.sub(r'链接更新于 \d{4}-\d{2}-\d{2}', '链接更新于 __DATE__', body)
    return body + marker + scripts


def validate(before: str, after: str) -> dict:
    old_rows, new_rows = page_rows(before), page_rows(after)
    if len(old_rows) != 17 or len(new_rows) != 17:
        raise ValueError('下载条目必须保持 17 条')
    if len([r for r in new_rows if REPO.search(r)]) != 11:
        raise ValueError('GitHub 仓库定位必须保持 11 条')
    if skeleton(before) != skeleton(after):
        raise ValueError('检测到下载信息以外的改动；拒绝覆盖奶龙图标、UI、脚本或静态入口')
    changed, links_changed = 0, 0
    for old, new in zip(old_rows, new_rows):
        repo = REPO.search(new)
        if not repo:
            if old != new:
                raise ValueError('静态下载条目发生变化')
            continue
        url = HREF.search(new)[1]
        parsed = urlsplit(url)
        prefix = f'/{repo[1]}/releases/download/'
        if parsed.scheme != 'https' or parsed.netloc != 'github.com' or not parsed.path.startswith(prefix):
            raise ValueError(f'拒绝异常下载地址：{repo[1]}')
        cd = CD.search(new)
        if not cd or not cd[2].strip():
            raise ValueError(f'版本/大小信息为空：{repo[1]}')
        changed += old != new
        links_changed += HREF.search(old)[1] != url
    return {'checked_rows': 17, 'github_rows': 11, 'changed_rows': changed,
            'changed_urls': links_changed, 'static_rows_unchanged': 6, 'ui_unchanged': True}


def atomic_write(path: Path, content: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(path.name + '.auto-update.tmp')
    try:
        temp.write_bytes(content)
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--state-dir', type=Path, required=True, help='日志和备份目录（放在工作目录内）')
    parser.add_argument('--timeout', type=int, default=900)
    args = parser.parse_args()
    state = args.state_dir.resolve()
    if state == ROOT or ROOT in state.parents:
        parser.error('日志和备份应放在交付目录之外，避免打入 ZIP')
    state.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(ZONE).strftime('%Y%m%d-%H%M%S')
    result = {'started_at': datetime.now(ZONE).isoformat(), 'site': str(SITE), 'status': 'failed'}
    log = []
    lock = state / 'update.lock'
    fd = None
    try:
        fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        os.write(fd, json.dumps({'pid': os.getpid(), 'started_at': result['started_at']}).encode())
        before_bytes = SITE.read_bytes()
        before = before_bytes.decode('utf-8').replace('\r\n', '\n')
        # Run the updater against a disposable copy, never the live HTML.
        with tempfile.TemporaryDirectory(prefix='staging-', dir=state) as staging:
            stage = Path(staging)
            (stage / 'site').mkdir()
            (stage / 'site' / 'index.html').write_bytes(before_bytes)
            shutil.copyfile(ROOT / 'update.py', stage / 'update.py')
            env = os.environ.copy()
            env['PYTHONIOENCODING'] = 'utf-8'
            process = subprocess.run([sys.executable, str(stage / 'update.py')], cwd=stage,
                                     env=env, capture_output=True, text=True, encoding='utf-8',
                                     errors='replace', timeout=args.timeout)
            log.extend([process.stdout, process.stderr])
            result['updater_exit_code'] = process.returncode
            if process.returncode != 0:
                raise RuntimeError(f'更新脚本失败，退出码 {process.returncode}；正式页面未修改')
            candidate = (stage / 'site' / 'index.html').read_text(encoding='utf-8')
            result.update(validate(before, candidate))
            result['fetched_repositories'] = len(re.findall(r'^\s*✓ ', process.stdout, re.M))
            if not result['fetched_repositories']:
                raise RuntimeError('未确认任何仓库抓取成功；正式页面未修改')
            # Do not overwrite a concurrent user/UI edit.
            if SITE.read_bytes() != before_bytes:
                raise RuntimeError('页面在抓取期间被修改；取消本轮写入')
            backup = state / 'backups' / (stamp + '-index.html')
            atomic_write(backup, before_bytes)
            atomic_write(SITE, candidate.encode('utf-8'))
            result['backup'] = str(backup)
        result['status'] = 'success' if result['fetched_repositories'] == 11 else 'partial'
        result['finished_at'] = datetime.now(ZONE).isoformat()
        result['sha256'] = hashlib.sha256(SITE.read_bytes()).hexdigest()
        return 0 if result['status'] == 'success' else 2
    except FileExistsError:
        result['error'] = '上一次任务仍持有锁；未修改正式页面。若进程已终止，请检查日志后清理锁。'
        return 3
    except Exception as error:
        result['error'] = str(error)
        return 1
    finally:
        if fd is not None:
            os.close(fd)
            lock.unlink(missing_ok=True)
        result.setdefault('finished_at', datetime.now(ZONE).isoformat())
        report = json.dumps(result, ensure_ascii=False, indent=2)
        atomic_write(state / (stamp + '.log'), ('\n'.join(log) + '\n' + report + '\n').encode('utf-8'))
        atomic_write(state / 'last-run.json', report.encode('utf-8'))
        print(report)


if __name__ == '__main__':
    raise SystemExit(main())
