#!/usr/bin/env python3
"""两段式选版：搜 javdb → 详情页 → 核对演员 → 四道闸门 → 选版 → 追加进 batch9_result.json。

用法:
  export PATH=/opt/data/.venv/bin:$PATH
  python3 pick_and_record.py <番号> "<target 文件名，不含版本标签>"

闸门（顺序不能换）：
  1. 番号归一化子串匹配（站点会把邻近番号混进同一详情页，取最大前必须过这道）
  2. 排除 -U / 无码破解
  3. btih 必须 40 位（32 位是结构性死链，PikPak 永远 progress=0）
  4. 排除 <2GB
选版：体积最大为基准；其中带 -C/-UC 且 ≥ 最大版 90% 的优先。

之后由 prep_from_btih.py <番号> 接手提交离线，它对 javdb 零请求。
写 batch9_result.json 一律读-改-写 + 按 code 去重，绝不整文件覆盖（里面有几十条历史记录）。
"""
import importlib.util
import json
import pathlib
import re
import sys

RESULT = pathlib.Path('/opt/data/.tmp_tests/batch9_result.json')

spec = importlib.util.spec_from_file_location('jm', '/opt/data/jav_manager.py')
if spec is None or spec.loader is None:
    raise SystemExit('无法加载 /opt/data/jav_manager.py')
jm = importlib.util.module_from_spec(spec)
sys.modules['jm'] = jm
spec.loader.exec_module(jm)


def version_tag(name: str) -> str:
    """只认 -C / -UC；LTX、FHD、4K、上传组前缀都不是版本标签。"""
    u = name.upper()
    if re.search(r'-(UC)(?=[\s._\-]|$)', u):
        return 'UC'
    if re.search(r'-(C)(?=[\s._\-]|$)', u):
        return 'C'
    return ''


def main() -> int:
    if len(sys.argv) < 3:
        print(__doc__)
        return 1
    code, target = sys.argv[1].upper(), sys.argv[2]

    print(f'=== 搜索 {code} ===')
    vid = jm.search_javdb(code)
    if not vid:
        print('搜索无结果（先按 SKILL.md 的三种失败表判是限流/路由/被封，再决定换节点）')
        return 9
    detail_url = ('https://javdb.com' + vid) if vid.startswith('/v/') else f'https://javdb.com/v/{vid}'
    print(f'详情页: {vid}')

    html = jm.http_get(detail_url)
    nav = {'有碼', '無碼', '歐美', '男女優', '片商', '系列'}
    actors = [a for a in re.findall(r'href="/actors/[^"]*"[^>]*>([^<]+)</a>', html) if a not in nav]
    print(f'  演員: {actors if actors else "未取到"}')

    mags = jm.get_magnets(vid)
    print(f'  磁链 {len(mags)} 条')

    code_nh = code.replace('-', '')
    ok, drop = [], []
    for m in mags:
        name = m['name']
        if code_nh not in name.upper().replace('-', ''):
            drop.append((name, '非本番号')); continue
        if re.search(r'-(U)(?=[\s._\-]|$)', name.upper()) or '无码破解' in name:
            drop.append((name, '禁用 -U 无码破解')); continue
        if len(m['btih']) != 40:
            drop.append((name, f'btih 仅 {len(m["btih"])} 位')); continue
        if m['size_bytes'] < 2 * 1024 ** 3:
            drop.append((name, f'<2GB ({m["size_bytes"] / 1024 ** 3:.2f}G)')); continue
        ok.append(m)

    if not ok:
        print('无合法候选（确认要不要按用户规则放宽 <2GB 下限取最大版）：')
        for n, w in drop:
            print(f'   {w}: {n}')
        return 2

    ok.sort(key=lambda x: -x['size_bytes'])
    top_gb = ok[0]['size_bytes'] / 1024 ** 3
    c_ver = [m for m in ok if version_tag(m['name']) and m['size_bytes'] / 1024 ** 3 >= top_gb * 0.9]
    pick_m = c_ver[0] if c_ver else ok[0]
    gb = pick_m['size_bytes'] / 1024 ** 3
    tag = version_tag(pick_m['name'])
    why = (f'{tag} 版且达最大值的 {gb / top_gb * 100:.1f}%' if c_ver else f'最大体积 {gb:.2f}GB')
    why += '；' + (f'版本标签 {tag}' if tag else '无 -C/-UC，需补外挂中文字幕')

    print('\n候选（按体积）:')
    for m in ok:
        print(f'   {m["size_bytes"] / 1024 ** 3:6.2f}GB  {m["file_count"]:>3}文件  '
              f'标签={version_tag(m["name"]) or "-":2s}  {m["name"]}'
              f'{"  ← 选中" if m is pick_m else ""}')
    for n, w in drop:
        print(f'   [剔除] {w}: {n}')

    rec = {
        'code': code, 'target': target, 'ok': True, 'vid': vid, 'title': code,
        'actress_javdb': ' / '.join(actors),
        'mags': [{'btih': m['btih'], 'name': m['name'],
                  'gb': round(m['size_bytes'] / 1024 ** 3, 2), 'files': m['file_count']} for m in ok],
        'pick': {'btih': pick_m['btih'], 'name': pick_m['name'], 'gb': round(gb, 2),
                 'files': pick_m['file_count'], 'why': why},
        'dropped': [{'name': n, 'why': w} for n, w in drop],
    }

    rows = json.loads(RESULT.read_text(encoding='utf-8')) if RESULT.exists() else []
    before = len(rows)
    rows = [r for r in rows if r.get('code', '').upper() != code]   # 幂等：同番号只留最新一条
    rows.append(rec)
    RESULT.write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding='utf-8')

    print(f'\n已记录 {code}：{before} → {len(rows)} 条（历史记录全部保留）')
    print(f'   btih  : {pick_m["btih"]}')
    print(f'   target: {target}')
    print(f'   下一步: python3 prep_from_btih.py {code}   # 零 javdb 请求')
    return 0


if __name__ == '__main__':
    sys.exit(main())
