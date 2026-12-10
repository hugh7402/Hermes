#!/usr/bin/env python3
"""按番号定向拉回本地：只下点名的这几条，不碰云端 Inbox-JAV 里的历史积压。

何时用：
  · 云端 Inbox-JAV 存着几十部历史片、用户只下了新的两三部 —— pull_queue_v2.py
    是「按整个 Inbox-JAV 排队」，这时跑它会把上百 GB 历史片一起拉下来。
  · 抽验单部、重拉某一条比字节，也用它。
全库同步仍用 pull_queue_v2.py。

用法: python3 pull_these.py TCHR-030 PPPE-031

对每个番号严格串行：rclone copy → 云端/本地字节比对 → sync + 20s 观察（防 FUSE 丢写）
→ finish_dl.py 收尾（ffprobe + 字幕按番号改名）。任一校验失败只报告、不自动重拉。

两个必守细节（都踩过）：
  · 云端清单只能用 `rclone lsjson` 取。`lsf --format ps` 的字段顺序按字母排
    （p=path 在前、s=size 在后），按「size;name」拆会把整张清单解析成 0 条，
    脚本于是静默判定「云端无此文件」并跳过全部下载，日志里只有「云端视频 0 个」。
  · 单文件提速靠 --multi-thread-streams 16；--transfers 管的是「同时几个文件」，
    单文件时完全不起作用。
"""
import json
import pathlib
import subprocess
import sys
import time

RCLONE = '/opt/data/bin/rclone'
REMOTE = 'pikpak:/Inbox-JAV'
DEST = pathlib.Path('/opt/data/PikPak/Inbox-JAV')
FINISH = '/opt/data/skills/software-development/jav-auto-download/scripts/finish_dl.py'
PY = '/opt/data/.venv/bin/python3'
VIDEO_EXT = ('.mp4', '.mkv', '.avi', '.wmv', '.mov', '.m4v', '.ts')
ARGS = ['--multi-thread-streams', '16', '--multi-thread-cutoff', '32M',
        '--transfers', '4', '--checkers', '4', '--buffer-size', '32M',
        '--timeout', '60s', '--contimeout', '30s', '--retries', '20',
        '--low-level-retries', '40', '--stats', '30s', '--stats-one-line']


def sh(cmd, timeout=5400):
    return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)


def remote_videos():
    """云端文件名 → 大小（字节）。用 lsjson，不猜 lsf 的分隔符顺序。"""
    r = sh([RCLONE, 'lsjson', REMOTE, '--files-only', '--no-mimetype', '--no-modtime'],
           timeout=300)
    if r.returncode != 0:
        print(f'  ⚠️ rclone lsjson 失败 rc={r.returncode}: {r.stderr[-200:]}')
        return {}
    out = {}
    for item in json.loads(r.stdout or '[]'):
        name = item.get('Name', '')
        if name.lower().endswith(VIDEO_EXT):
            out[name] = int(item.get('Size', 0))
    return out


def main() -> int:
    codes = [c.upper() for c in sys.argv[1:]]
    if not codes:
        print('用法: python3 pull_these.py SNOS-441 IDPC-007 ...')
        return 1

    rem = remote_videos()
    print(f'云端视频 {len(rem)} 个（只拉点名的那几条）\n')
    results = []

    for code in codes:
        code_nh = code.replace('-', '')
        cand = [n for n in rem if n.upper().replace('-', '').startswith(code_nh)]
        if not cand:
            print(f'❌ {code}: 云端找不到')
            results.append((code, 'FAIL', '云端无此文件'))
            continue
        name = max(cand, key=lambda n: rem[n])
        cloud_size = rem[name]
        local = DEST / name
        gb = cloud_size / 1024 ** 3
        print(f'▶ {code}  {gb:.2f}GB  {name[:60]}')

        t0 = time.time()
        r = sh([RCLONE, 'copy', f'{REMOTE}/{name}', str(DEST), *ARGS])
        if r.returncode != 0:
            print(f'  ❌ rclone 退出码 {r.returncode}: {r.stderr[-300:]}')
            results.append((code, 'FAIL', f'rclone rc={r.returncode}'))
            continue
        if not local.exists():
            results.append((code, 'FAIL', '本地无文件'))
            continue

        dur = time.time() - t0
        print(f'  下载 {dur:.0f}s  {gb / dur * 1024:.0f}MB/s')
        if local.stat().st_size != cloud_size:
            print(f'  ❌ 字节不符 本地={local.stat().st_size} 云端={cloud_size}')
            results.append((code, 'FAIL', '字节不符'))
            continue

        # FUSE 写回层会丢刚下完的文件：sync + 20s 后复核，不符只报告不自动重拉
        subprocess.run(['sync'], timeout=120)
        time.sleep(20)
        if not local.exists() or local.stat().st_size != cloud_size:
            print('  ⚠️ 观察期内文件消失或大小变动 —— 报告，不自动重拉')
            results.append((code, 'FAIL', '观察期变动'))
            continue
        print(f'  ✅ 字节校验通过（{cloud_size} B），20s 观察期稳定')

        f = sh([PY, FINISH, code], timeout=1200)
        for line in [x for x in f.stdout.splitlines() if x.strip()][-6:]:
            print(f'     {line}')
        results.append((code, 'PARTIAL' if f.returncode else 'OK',
                        f'{gb:.2f}GB {dur:.0f}s'))

    print('\n' + '=' * 56)
    ok = sum(1 for _, s, _ in results if s == 'OK')
    for code, st, note in results:
        print(f'  {code:12s} {st:8s} {note}')
    print(f'  {ok}/{len(results)} 全部通过')
    return 0 if ok == len(results) else 3


if __name__ == '__main__':
    sys.exit(main())
