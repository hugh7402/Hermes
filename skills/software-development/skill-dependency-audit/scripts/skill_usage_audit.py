#!/usr/bin/env python3
"""按真实加载记录盘点 skill 使用频率。

数据源：Hermes 会话库 <db>/messages，skill_view 的返回是 role=tool 且内容形如
        {"success": true, "name": "<skill>", ...}，据此统计每个 skill 被加载的次数与最近时间。

用法：
  python3 skill_usage_audit.py                 # 全量输出
  python3 skill_usage_audit.py --active a.txt  # a.txt 每行一个「当前生效」skill 名，额外标注未生效目录
  python3 skill_usage_audit.py --json out.json # 另存结构化结果

口径与已知局限见 SKILL.md「十、使用频率审计」。
"""
import argparse
import datetime
import json
import os
import pathlib
import re
import sqlite3
import sys

DB = os.environ.get('HERMES_DB', '/opt/data/state.db')
SKILL_ROOTS = ['/opt/data/skills', '/opt/data/.hermes/skills']
PATTERN = re.compile(r'"success"\s*:\s*true\s*,\s*"name"\s*:\s*"([^"]+)"')


def disk_skills():
    """磁盘上所有带 SKILL.md 的目录（推断 skill 名 = 目录名）"""
    found = {}
    for base in SKILL_ROOTS:
        root = pathlib.Path(base)
        if not root.exists():
            continue
        for md in root.rglob('SKILL.md'):
            files = [p for p in md.parent.rglob('*') if p.is_file()]
            found[md.parent.name] = {
                'path': str(md.parent),
                'files': len(files),
                'kb': round(sum(p.stat().st_size for p in files) / 1024, 1),
            }
    return found


def load_counts():
    """从会话库统计 skill_view 调用次数与最近时间"""
    if not pathlib.Path(DB).exists():
        sys.exit(f'找不到会话库 {DB}，用 HERMES_DB 环境变量指定')
    con = sqlite3.connect(DB)
    rows = con.execute(
        "SELECT content, timestamp FROM messages "
        "WHERE role='tool' AND content LIKE '%\"success\": true, \"name\": \"%'"
    ).fetchall()
    stats = {}
    for content, ts in rows:
        m = PATTERN.search(content or '')
        if not m:
            continue
        rec = stats.setdefault(m.group(1), {'loads': 0, 'last_epoch': 0.0})
        rec['loads'] += 1
        # timestamp 可能是 float epoch 也可能是字符串，两种都兜住
        val = 0.0
        if isinstance(ts, (int, float)):
            val = float(ts)
        elif isinstance(ts, str):
            try:
                val = float(ts)
            except ValueError:
                try:
                    val = datetime.datetime.fromisoformat(ts).timestamp()
                except ValueError:
                    val = 0.0
        if val > rec['last_epoch']:
            rec['last_epoch'] = val
    return stats, len(rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--active', help='当前生效 skill 名单文件，每行一个')
    ap.add_argument('--json', help='把结构化结果另存为 JSON')
    args = ap.parse_args()

    disk = disk_skills()
    stats, n_rows = load_counts()
    active = None
    if args.active:
        active = {l.strip() for l in pathlib.Path(args.active).read_text().splitlines() if l.strip()}

    out = []
    for name, meta in disk.items():
        rec = stats.get(name, {'loads': 0, 'last_epoch': 0.0})
        last = (datetime.datetime.fromtimestamp(rec['last_epoch']).strftime('%Y-%m-%d')
                if rec['last_epoch'] else '从未')
        row = {'name': name, 'loads': rec['loads'], 'last': last,
               'files': meta['files'], 'kb': meta['kb'], 'path': meta['path']}
        if active is not None:
            row['active'] = name in active
        out.append(row)

    out.sort(key=lambda r: (r['loads'], r['last']))

    print(f'会话库 {DB}：skill_view 返回记录 {n_rows} 条，覆盖 {len(stats)} 个 skill')
    print(f'磁盘 SKILL.md 目录 {len(disk)} 个')
    if active is not None:
        dead = [r for r in out if not r['active']]
        print(f'其中当前生效 {len(active)} 个，未生效 {len(dead)} 个'
              f'（占 {sum(r["kb"] for r in dead)/1024:.1f} MB）')
    print()
    hdr = f'{"skill":36} {"加载":>4}  {"最近":10} 文件/KB'
    print(hdr)
    print('-' * len(hdr))
    for r in out:
        flag = ''
        if active is not None and not r['active']:
            flag = ' [未生效]'
        print(f'{r["name"][:35]:36} {r["loads"]:>4}  {r["last"]:10} '
              f'{r["files"]:>3}/{r["kb"]:<8}{flag}')

    print('\n分组：')
    print('  从未加载 :', ', '.join(r['name'] for r in out if r['loads'] == 0) or '无')
    print('  1–3 次   :', ', '.join(f"{r['name']}({r['loads']},{r['last']})"
                                   for r in out if 1 <= r['loads'] <= 3) or '无')
    print('  >15 次   :', ', '.join(f"{r['name']}({r['loads']})"
                                   for r in sorted(out, key=lambda x: -x['loads'])
                                   if r['loads'] > 15) or '无')

    if args.json:
        pathlib.Path(args.json).write_text(json.dumps(out, ensure_ascii=False, indent=1))
        print(f'\n结构化结果 → {args.json}')


if __name__ == '__main__':
    main()
