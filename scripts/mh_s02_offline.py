#!/opt/data/.venv/bin/python3
# -*- coding: utf-8 -*-
"""心灵猎人 S02 九集批量离线提交 + 递归完成判定

复用 pikpak_offline.py 的判定口径：
  - device_id 沿用旧值（换新触发风控）
  - 递归两层统计真实字节，避开「顶层 size=0 恒判已完成」
  - 完成判据：累计 >= 预期×0.995 且视频数>0，或连续 3 轮不增长且已有视频
"""
import asyncio
import json
import os

from pikpakapi import PikPakApi

TOKEN = '/opt/data/.pikpak_token.json'
VIDEO_MIN = 100 * 1024 * 1024
TR = ('&tr=udp://tracker.opentrackr.org:1337/announce'
      '&tr=udp://open.tracker.cl:1337/announce'
      '&tr=udp://tracker.openbittorrent.com:80/announce'
      '&tr=udp://tracker.publicbt.com:80/announce')

HASHES = [
    ('S02E01', '1efb12509733c6c78a9100ca4659dd35e25a6902', 0.87),
    ('S02E02', '64077e6f984aa228936ca611c71c136cc834f522', 0.85),
    ('S02E03', 'fde02b9e2a5e76cbb051a928fe27586101ce0123', 1.11),
    ('S02E04', 'b2ba27835bf72b6f48337628b158c5e126023de2', 0.93),
    ('S02E05', '7e907ee6880369926a524d37eca5f530e6253319', 1.31),
    ('S02E06', '9404b44e07a17e066b49f7e51924378a4a703b04', 1.07),
    ('S02E07', 'ec2b31af25d346bd5288b3a202229964755ce81d', 1.06),
    ('S02E08', '8b2e36a8aba8716828ba9f05b9400c3ea3aff2ac', 0.96),
    ('S02E09', 'c99c8cd83b88cd1d04f53138b6c4e5eea84a7d86', 1.32),
]


async def login():
    old = json.load(open(TOKEN))
    c = PikPakApi(username=old['username'], password=old['password'],
                  device_id=old['device_id'])
    try:
        await c.login()
    except Exception as e:
        print('  login 异常:', e)
        c.access_token = old.get('access_token')
        c.refresh_token = old.get('refresh_token')
    d = c.to_dict() if hasattr(c, 'to_dict') else {}
    if d:
        old.update({k: v for k, v in d.items() if v})
        json.dump(old, open(TOKEN, 'w'), indent=2)
        os.chmod(TOKEN, 0o600)
    print('  ✅ 登录')
    return c


async def folder_id(c, name='Movie'):
    r = await c.file_list(size=100, parent_id='')
    for f in r.get('files', []):
        if f.get('name') == name and f.get('kind', '').endswith('folder'):
            return f['id']
    return None


async def stat_tree(c, fid, depth=0):
    total = nvid = nfile = 0
    r = await c.file_list(size=200, parent_id=fid)
    for f in r.get('files', []):
        if f.get('kind', '').endswith('folder'):
            if depth < 2:
                s, v, n = await stat_tree(c, f['id'], depth + 1)
                total += s
                nvid += v
                nfile += n
        else:
            sz = int(f.get('size') or 0)
            total += sz
            nfile += 1
            if sz >= VIDEO_MIN:
                nvid += 1
    return total, nvid, nfile


async def snapshot(c, mid, keyword):
    r = await c.file_list(size=200, parent_id=mid)
    out = []
    for f in r.get('files', []):
        if keyword.lower() in (f.get('name') or '').lower():
            if f.get('kind', '').endswith('folder'):
                b, v, n = await stat_tree(c, f['id'])
            else:
                b = int(f.get('size') or 0)
                v = 1 if b >= VIDEO_MIN else 0
                n = 1
            out.append((f.get('name'), b, v, n, f.get('id'), f.get('kind')))
    return out


async def main():
    c = await login()
    mid = await folder_id(c, 'Movie')
    print('  /Movie =', mid)
    expect = sum(h[2] for h in HASHES)

    print(f'\n── 提交 {len(HASHES)} 个离线任务（预期 {expect:.2f} GB）──')
    for ep, h, gb in HASHES:
        mag = f'magnet:?xt=urn:btih:{h}&dn={ep}.mp4{TR}'
        try:
            await c.offline_download(mag, parent_id=mid)
            print(f'  {ep}  ✅ 已提交  ({gb:.2f} GB)')
        except Exception as e:
            print(f'  {ep}  ⚠️ {str(e)[:70]}')
        await asyncio.sleep(2)

    print('\n── 等待离线完成（最多 15 分钟）──')
    last = -1
    stable = 0
    for i in range(60):
        await asyncio.sleep(15)
        snap = await snapshot(c, mid, 'mindhunter')
        tot = sum(s[1] for s in snap) / 1024 ** 3
        vids = sum(s[2] for s in snap)
        print(f'  [{i * 15:>3}s] {len(snap)} 项  {tot:7.2f} GB / {expect:.2f}  视频 {vids}')
        if tot >= expect * 0.995 and vids > 0:
            print('  ✅ 离线完成')
            break
        if abs(tot - last) < 1e-9:
            stable += 1
            if stable >= 3 and vids > 0:
                print('  ✅ 连续 3 轮不增长且有视频，视为完成')
                break
        else:
            stable = 0
        last = tot

    print('\n── 条目清单 ──')
    snap = await snapshot(c, mid, 'mindhunter')
    for name, b, v, n, fid, kind in sorted(snap):
        tag = 'folder' if kind.endswith('folder') else 'file'
        print(f'  {b / 1024 ** 3:6.2f} GB  视频{v}  {tag}  {name}')
    print(f'  ── 合计 {sum(s[1] for s in snap) / 1024 ** 3:.2f} GB / {len(snap)} 项')


asyncio.run(main())
