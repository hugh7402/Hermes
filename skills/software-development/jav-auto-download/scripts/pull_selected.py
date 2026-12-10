#!/usr/bin/env python3
"""定向拉取：只拉命令行点名的番号，逐条校验后交给 finish_dl.py 收尾。

为什么需要它：`pull_queue_v2.py` 的语义是「整个云端 Inbox-JAV 都要同步」，
而云端常年存着十几部旧片（上百 GB），用户只点名两三部时会连带把旧片也拉一遍。
本脚本只处理指定番号，同时保持「同一时刻只有一条 rclone」的串行节奏。

用法:
  export PATH=/opt/data/.venv/bin:$PATH && python3 pull_selected.py TCHR-030 PPPE-031

每条做四件事：
  1. rclone copy（满速参数与 pull_queue_v2 一致；单文件并发靠 --multi-thread-streams）
  2. 逐文件字节比对（云端 `lsjson` 的 Size vs 本地 stat），绝不用 rclone size 比目录总量
  3. sync + 20s 观察（FUSE 写回层可能把刚下完的文件丢掉）
  4. finish_dl.py 收尾（ffprobe / 字幕按番号改名 / 全库配对核对）

本脚本不删云端源——保管期由 pull_queue_v2.py 管（30 分钟）。
退出码：全部 OK=0，有失败=3
"""
import json
import pathlib
import subprocess
import sys
import time

RCLONE = '/opt/data/bin/rclone'
REMOTE = 'pikpak:/Inbox-JAV'
DEST = pathlib.Path('/opt/data/PikPak/Inbox-JAV')
FINISH = pathlib.Path(__file__).with_name('finish_dl.py')
PY = '/opt/data/.venv/bin/python3'
ARGS = ['--multi-thread-streams', '16', '--multi-thread-cutoff', '32M',
        '--transfers', '4', '--checkers', '4', '--buffer-size', '32M',
        '--timeout', '60s', '--contimeout', '30s', '--retries', '20',
        '--low-level-retries', '40', '--stats', '30s', '--stats-one-line']
VIDEO_EXT = ('.mp4', '.mkv', '.avi', '.wmv', '.mov', '.m4v', '.ts')
WATCH_SEC = 20


def sh(cmd, timeout=5400):
    return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)


def remote_videos():
    """云端文件名 -> 字节数。

    必须用 `lsjson`：`lsf --format ps` 的字段顺序按字母排（p 在前、s 在后），
    按「size;name」去拆会把整张清单解析成 0 条，脚本于是静默判「云端无此文件」跳过全部下载。
    """
    r = sh([RCLONE, 'lsjson', REMOTE, '--files-only', '--no-mimetype', '--no-modtime'], timeout=300)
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
        print('用法: python3 pull_selected.py <番号> [番号 ...]')
        return 1

    rem = remote_videos()
    print(f'云端视频 {len(rem)} 个')
    if not rem:
        print('❌ 云端清单为空或解析失败，先查 rclone config / token，不要往下跑')
        return 3

    results = []
    for code in codes:
        code_nh = code.replace('-', '')
        cand = [n for n in rem if n.upper().replace('-', '').startswith(code_nh)]
        if not cand:
            print(f'❌ {code}: 云端找不到（名字对不上或源已删）')
            results.append((code, 'FAIL', '云端无此文件'))
            continue

        name = max(cand, key=lambda n: rem[n])
        cloud_size = rem[name]
        local = DEST / name
        gb = cloud_size / 1024 ** 3
        print(f'▶ {code}  {gb:.2f}GB  {name[:60]}')

        if local.exists() and local.stat().st_size == cloud_size:
            print('  本地已存在且字节一致，跳过下载')
        else:
            t0 = time.time()
            r = sh([RCLONE, 'copy', f'{REMOTE}/{name}', str(DEST), *ARGS])
            if r.returncode != 0:
                print(f'  ❌ rclone 退出码 {r.returncode}: {r.stderr[-300:]}')
                results.append((code, 'FAIL', f'rclone rc={r.returncode}'))
                continue
            dur = time.time() - t0
            print(f'  下载 {dur:.0f}s  {gb / dur * 1024 if dur else 0:.0f}MB/s')

        if not local.exists():
            print('  ❌ 本地文件不存在')
            results.append((code, 'FAIL', '本地无文件'))
            continue

        ls = local.stat().st_size
        if ls != cloud_size:
            print(f'  ❌ 字节不符：本地 {ls} vs 云端 {cloud_size}')
            results.append((code, 'FAIL', f'字节不符 {ls} vs {cloud_size}'))
            continue

        # FUSE 写回层观察：sync + 20s 后复核
        subprocess.run(['sync'], timeout=180)
        time.sleep(WATCH_SEC)
        if not local.exists() or local.stat().st_size != cloud_size:
            print('  ⚠️ 观察期内文件消失或大小变动（FUSE 丢写），重拉一次')
            sh([RCLONE, 'copy', f'{REMOTE}/{name}', str(DEST), *ARGS])
            subprocess.run(['sync'], timeout=180)
            time.sleep(10)
            if not local.exists() or local.stat().st_size != cloud_size:
                results.append((code, 'FAIL', 'FUSE 丢写×2'))
                continue
        print(f'  ✅ 字节校验通过（{cloud_size} B），{WATCH_SEC}s 观察期稳定')

        if FINISH.exists():
            f = sh([PY, str(FINISH), code], timeout=1800)
            for line in [l for l in f.stdout.splitlines() if l.strip()][-6:]:
                print(f'     {line}')
            if f.returncode != 0:
                print(f'  ⚠️ finish_dl 退出码 {f.returncode}（常见原因：该番号无外挂字幕）')
        else:
            print('  ⚠️ 找不到 finish_dl.py，收尾请手动跑')
        results.append((code, 'OK', f'{gb:.2f}GB'))

    print('\n' + '=' * 60)
    for code, st, note in results:
        print(f'  {code:12s} {st:8s} {note}')
    ok = sum(1 for _, s, _ in results if s == 'OK')
    print(f'  {ok}/{len(results)} 通过')
    return 0 if ok == len(results) else 3


if __name__ == '__main__':
    sys.exit(main())
