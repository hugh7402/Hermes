#!/usr/bin/env python3
"""PikPak WebDAV 分块并行拉回（可续传、逐段重试、字节校验）。

解决 rclone 的两个硬伤：
  1. rclone 被 kill 会删 .partial，没有断点续传 —— 本脚本杀掉重跑不会重下已完成文件，
     分块完成即落盘，最多重下当前 8 个分块。
  2. rclone 只靠单连接/多线程都吃不开账号级限流 —— 本脚本用 HTTP Range 并行分段，
     实测 6 段聚合 7.37 MB/s，同链路单流 2.1 MB/s。

用法:
    python3 pikpak_webdav_chunks.py "Movie/哆啦A梦新番501-600" /tmp/dest \
        --user xqji --pass rtabnsvs [--chunks 8] [--proxy http://127.0.0.1:10808]

凭据：WebDAV 用明文 user/pass（rclone config 里的 pass 是混淆串，reveal 解不出可用明文）。
路径一律逐段 quote，含 [ ] 空格 的文件名才不会把 curl 参数打歪。
"""
import argparse
import concurrent.futures as cf
import pathlib
import subprocess
import sys
import urllib.parse

BASE = 'http://dav.mypikpak.com:80'
MIN_CHUNK = 8 * 1024 * 1024      # 小于此体积不分段
# ⚠️ 必须带 UA：WebDAV 302 跳到的 CDN（dl-a10b-*.mypikpak.net）在缺 UA 时会忽略 Range
# 直接回 200 + 整个文件体，于是每个分块都超长、尺寸校验必然失败（只报“分段失败”这种废话）。
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'


def list_remote(remote, user, password, proxy):
    """用 rclone 拿「文件名 + 字节数」。rclone 负责认证与目录枚举，取数仍走 curl。"""
    cmd = ['/opt/data/bin/rclone', 'lsf', f'pikpak:{remote}', '--files-only', '--format', 'sp']
    if proxy:
        cmd += ['--http-proxy', proxy]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
    out = []
    for line in r.stdout.splitlines():
        if ';' not in line:
            continue
        size, name = line.split(';', 1)
        try:
            s = int(size)
        except ValueError:
            continue
        if s > 1_000_000:                 # 跳过 0 字节广告
            out.append((name, s))
    if not out:
        print('⚠️ rclone lsf 没有返回可用文件，先手动跑一次确认路径与 remote 名', file=sys.stderr)
    return out


def fetch(url, start, end, path, auth, proxy, tries=3):
    """下载 [start,end] 字节到 path，不足则重试。返回实际字节数。"""
    want = end - start + 1
    base = ['curl', '-sSL', '-A', UA, '-u', auth, '--http1.1']
    if proxy:
        base += ['-x', proxy]
    for _ in range(tries):
        have = path.stat().st_size if path.exists() else 0
        if have == want:
            return want
        if have > want:
            path.unlink(missing_ok=True)
            have = 0
        try:
            subprocess.run(base + ['-r', f'{start + have}-{end}', '-o', str(path), url],
                           timeout=400, capture_output=True)
        except subprocess.TimeoutExpired:
            pass
        if path.exists() and path.stat().st_size != want:
            path.unlink(missing_ok=True)
    return path.stat().st_size if path.exists() else 0


def download(name, size, dest, base_url, auth, proxy, chunks):
    final = dest / name
    if final.exists() and final.stat().st_size == size:
        return 'skip', 0
    url = f'{base_url}/{urllib.parse.quote(name)}'
    tmp = dest / f'.chunks_{name[:16]}'
    tmp.mkdir(exist_ok=True)

    n = 1 if size < MIN_CHUNK else chunks
    step = size // n
    jobs = []
    for i in range(n):
        s = i * step
        e = size - 1 if i == n - 1 else s + step - 1
        jobs.append((s, e, tmp / f'p{i:02d}'))

    with cf.ThreadPoolExecutor(max_workers=min(n, 8)) as ex:
        futs = {ex.submit(fetch, url, s, e, p, auth, proxy): (s, e, p) for s, e, p in jobs}
        for f in cf.as_completed(futs):
            s, e, p = futs[f]
            if f.result() != (e - s + 1):
                p.unlink(missing_ok=True)
                if fetch(url, s, e, p, auth, proxy, tries=4) != (e - s + 1):
                    raise RuntimeError(f'分段失败 {p.name}')

    with open(final, 'wb') as out:
        for _, _, p in jobs:
            out.write(p.read_bytes())
    for _, _, p in jobs:
        p.unlink(missing_ok=True)
    try:
        tmp.rmdir()
    except OSError:
        pass

    if final.stat().st_size != size:
        raise RuntimeError(f'尺寸不符 {final.stat().st_size} != {size}')
    return 'ok', size


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('remote', help='云端目录，如 Movie/哆啦A梦新番501-600')
    ap.add_argument('dest', help='本地目标目录')
    ap.add_argument('--user', required=True)
    ap.add_argument('--pass', dest='password', required=True)
    ap.add_argument('--chunks', type=int, default=8)
    ap.add_argument('--proxy', default=None, help='如 http://127.0.0.1:10808；不限流时留空更快')
    a = ap.parse_args()

    dest = pathlib.Path(a.dest)
    dest.mkdir(parents=True, exist_ok=True)
    base_url = f'{BASE}/{urllib.parse.quote(a.remote)}'
    auth = f'{a.user}:{a.password}'

    files = list_remote(a.remote, a.user, a.password, a.proxy)
    print(f'云端 {len(files)} 个视频文件', flush=True)
    ok = skip = fail = 0
    got_bytes = 0
    failed = []
    for i, (name, size) in enumerate(files, 1):
        try:
            st, got = download(name, size, dest, base_url, auth, a.proxy, a.chunks)
            if st == 'skip':
                skip += 1
            else:
                ok += 1
                got_bytes += got
                print(f'[{i}/{len(files)}] ✅ {name[:52]} ({size/1024**2:.0f}MB)', flush=True)
        except Exception as e:
            fail += 1
            failed.append(name)
            print(f'[{i}/{len(files)}] ❌ {name[:52]} {str(e)[:60]}', flush=True)

    print(f'\n══ 新增 {ok} ｜ 已有 {skip} ｜ 失败 {fail} ｜ 本次 {got_bytes/1024**3:.2f} GB')
    for f in failed:
        print('   失败:', f[:80])
    local = len([p for p in dest.iterdir() if p.is_file() and p.stat().st_size > 1_000_000])
    print(f'本地 {local} / {len(files)}')


if __name__ == '__main__':
    main()
