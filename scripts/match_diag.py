#!/opt/data/.venv/bin/python3
# -*- coding: utf-8 -*-
"""供应商对应前的匹配诊断：只读，不写任何文件

目的：在把 10.8 的「新供应商 / 供应商」并进合并分工表之前，
先量化「按系统名称对应」到底能对上多少、哪些对不上、哪些一对多，
把问题摆出来给用户定，而不是硬匹之后交付一份错表。

用法: python3 match_diag.py <金额表.xlsx> <合并分工表.xlsx>
"""
import sys
from collections import Counter, defaultdict

from openpyxl import load_workbook


def read_amt(path):
    """读 10.8：B/C/D 三级 + 新供应商(K) + 供应商(L)"""
    ws = load_workbook(path, data_only=True)['10.8']
    exp = {}
    for rng in ws.merged_cells.ranges:
        tl = ws.cell(rng.min_row, rng.min_col).value
        for r in range(rng.min_row, rng.max_row + 1):
            for c in range(rng.min_col, rng.max_col + 1):
                exp[(r, c)] = tl

    def gv(r, c):
        v = ws.cell(r, c).value
        if v is None:
            v = exp.get((r, c))
        return '' if v is None else ' '.join(str(v).split())

    rows = []
    for r in range(4, ws.max_row + 1):
        b, c_, d = gv(r, 2), gv(r, 3), gv(r, 4)
        nk, l = gv(r, 11), gv(r, 12)
        if not any((b, c_, d, nk, l)):
            continue
        if gv(r, 1) in ('合计：', '金额占比：', '毛利率'):
            continue
        rows.append({'row': r, '序号': gv(r, 1), 'B': b, 'C': c_, 'D': d,
                     '新供应商': nk, '供应商': l, '金额': gv(r, 6)})
    return rows


def read_merged(path):
    ws = load_workbook(path)['分工表（合并）']
    hdr = [ws.cell(1, c).value for c in range(1, ws.max_column + 1)]
    idx = {h: i + 1 for i, h in enumerate(hdr)}
    rows = []
    for r in range(2, ws.max_row + 1):
        rows.append({h: (ws.cell(r, idx[h]).value if ws.cell(r, idx[h]).value is not None else '')
                     for h in hdr} | {'row': r})
    return rows


def main():
    amt_rows = read_amt(sys.argv[1])
    merged = read_merged(sys.argv[2])
    print(f'══ 输入 ══\n  金额表 10.8：{len(amt_rows)} 行有数据\n  合并分工表：{len(merged)} 行\n')

    # 合并表的候选键：系统、子系统
    print('══ 合并表的 系统 名称全集 ══')
    sysnames = Counter(str(m['系统']).strip() for m in merged if str(m['系统']).strip())
    for n, c in sysnames.most_common():
        print(f'   {n:36s} {c} 行')
    print(f'   共 {len(sysnames)} 个不同的系统名\n')

    # 10.8 的候选键：B/C/D 任一层
    amt_names = defaultdict(list)
    for a in amt_rows:
        for lvl in ('B', 'C', 'D'):
            v = a[lvl]
            if v:
                amt_names[v].append((a, lvl))
    print(f'══ 金额表可用名称（B/C/D 去重）：{len(amt_names)} 个\n')

    # ── 匹配：先用「系统」名，再用「子系统」名
    hit_by_sys, hit_by_sub, miss = [], [], []
    for m in merged:
        s = str(m['系统']).strip()
        sub = str(m['子系统']).strip()
        if s and s in amt_names:
            hit_by_sys.append(m)
        elif sub and sub != '/' and sub in amt_names:
            hit_by_sub.append(m)
        else:
            miss.append(m)

    print('══ 匹配结果 ══')
    print(f'  ✅ 系统名直接命中：{len(hit_by_sys)} 行')
    print(f'  ⚠️ 系统名没中、子系统名命中：{len(hit_by_sub)} 行')
    print(f'  ❌ 两级都没命中：{len(miss)} 行\n')

    if hit_by_sub:
        print('  ── 仅靠子系统命中的明细（可能张冠李戴，需人工确认）──')
        for m in hit_by_sub:
            a, lvl = amt_names[str(m['子系统']).strip()][0]
            tag = '同一行'
            same = len({(x[0]['新供应商'], x[0]['供应商']) for x in amt_names[str(m['子系统']).strip()]})
            print(f'    {m["来源"]} 序{m["序号"]} 系统「{m["系统"]}」← 10.8 R{a["row"]}{lvl}'
                  f'「{a[lvl]}」 新供应商={a["新供应商"]} 供应商={a["供应商"]}'
                  f'{"" if same == 1 else f"  ⚠️该名在10.8有{same}种供应商取值"}')
        print()

    if miss:
        print('  ── 合并表里对不上的行 ──')
        for m in miss:
            print(f'    {m["来源"]} 序{m["序号"]:>3} 模块「{m["模块"]}」系统「{m["系统"]}」子系统「{m["子系统"]}」')
        print()

    # ── 反向：10.8 里没被用到的行
    used = set()
    for m in hit_by_sys:
        used.add(str(m['系统']).strip())
    for m in hit_by_sub:
        used.add(str(m['子系统']).strip())
    unused = []
    for a in amt_rows:
        names = {a['B'], a['C'], a['D']} - {''}
        if not (names & used):
            unused.append(a)
    print(f'══ 金额表里没被任何合并行用到的条目：{len(unused)} 条 ══')
    for a in unused:
        print(f'   R{a["row"]:>3} 序{a["序号"]:>3} {a["B"][:22]:22s} {a["C"][:14]:14s} {a["D"][:20]:20s} '
              f'新={a["新供应商"]} 供={a["供应商"]}')
    print()

    # ── 一对多：同名在 10.8 对应多个供应商
    print('══ 一对多风险（同名 → 多个不同供应商取值）══')
    bad = 0
    for name, lst in amt_names.items():
        vals = {(x[0]['新供应商'], x[0]['供应商']) for x in lst}
        if len(vals) > 1:
            bad += 1
            print(f'   「{name}」→ {len(vals)} 种: {sorted(vals)}')
    if not bad:
        print('   无')
    print()

    # ── 10.8 与合并表的条目数差
    print('══ 结构差异 ══')
    print(f'  金额表序号最大：{max((a["序号"] for a in amt_rows if a["序号"].isdigit()), key=int)}')
    print(f'  合并表行数：{len(merged)}（平台建设 64 + 运营 49）')
    print(f'  金额表行数：{len(amt_rows)}')
    print('\n  说明：金额表是「一系统一行」，合并表是「一子系统一行」；')
    print('        治理仓基础库在金额表占 1 行、在合并表占 5 行（自然人/法人/空间地理/信用/电子证照），')
    print('        因此行数天然不等，只能按名称把供应商下钻复制到子行。')


if __name__ == '__main__':
    main()
