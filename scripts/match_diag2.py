#!/opt/data/.venv/bin/python3
# -*- coding: utf-8 -*-
"""匹配诊断第二段：试算「去后缀归一化」能救回多少，剩多少必须人工定

只读，不写文件。
"""
import re
import sys
from collections import Counter, defaultdict

from openpyxl import load_workbook

# 合并表里多出来的限定后缀（10.8 里没有）
STRIP = [
    r'（升级）', r'\(升级\)',
    r'（平台建设部分）', r'（运营实施服务部分）', r'（决策分析服务部分）',
    r'（采购数据）', r'（抓取数据并入仓）', r'（标准层）',
]


def norm(s):
    s = str(s or '')
    s = s.replace('（', '(').replace('）', ')').replace('，', '、')
    for p in STRIP:
        s = re.sub(p, '', s)
    s = re.sub(r'[\s\u3000]+', '', s)
    return s.strip()


def read_amt(path):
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
        if gv(r, 1) in ('合计：', '金额占比：', '毛利率'):
            continue
        rec = {'row': r, '序号': gv(r, 1), 'B': gv(r, 2), 'C': gv(r, 3), 'D': gv(r, 4),
               '新供应商': gv(r, 11), '供应商': gv(r, 12)}
        if any(rec[k] for k in ('B', 'C', 'D', '新供应商', '供应商')):
            rows.append(rec)
    return rows


def read_merged(path):
    ws = load_workbook(path)['分工表（合并）']
    hdr = [ws.cell(1, c).value for c in range(1, ws.max_column + 1)]
    idx = {h: i + 1 for i, h in enumerate(hdr)}
    out = []
    for r in range(2, ws.max_row + 1):
        rec = {h: (ws.cell(r, idx[h]).value if ws.cell(r, idx[h]).value is not None else '') for h in hdr}
        rec['row'] = r
        out.append(rec)
    return out


def main():
    amt = read_amt(sys.argv[1])
    merged = read_merged(sys.argv[2])

    # 10.8 索引：归一化名 → [(rec, 层级)]
    idx = defaultdict(list)
    for a in amt:
        for lvl in ('B', 'C', 'D'):
            if a[lvl]:
                idx[norm(a[lvl])].append((a, lvl))

    print('══ 归一化后重算匹配 ══')
    ok, multi, still = [], [], []
    for m in merged:
        key_s, key_sub = norm(m['系统']), norm(m['子系统'])
        cand = None
        for k, src in ((key_s, '系统'), (key_sub, '子系统')):
            if k and k in idx:
                cand = (k, src, idx[k])
                break
        if not cand:
            still.append(m)
        elif len({(x[0]['新供应商'], x[0]['供应商']) for x in cand[2]}) > 1:
            multi.append((m, cand))
        else:
            ok.append((m, cand))

    print(f'  ✅ 唯一定位：{len(ok)} 行')
    print(f'  ⚠️ 定位到但供应商有多个取值：{len(multi)} 行')
    print(f'  ❌ 仍然对不上：{len(still)} 行\n')

    if still:
        print('  ── 仍然对不上（必须你来定）──')
        for m in still:
            print(f'    {m["来源"]} 序{m["序号"]:>3} 模块「{str(m["模块"])[:18]}」'
                  f'系统「{m["系统"]}」子系统「{m["子系统"]}」')
        print()

    if multi:
        print('  ── 定位到但 10.8 里同名有多个供应商（需按行对位）──')
        for m, (k, src, lst) in multi:
            print(f'    {m["来源"]} 序{m["序号"]} 「{m["系统"]}」/「{m["子系统"]}」 命中键={k}')
            for a, lvl in lst:
                print(f'        ← 10.8 R{a["row"]:>3} 序{a["序号"]:>3} {lvl} 新={a["新供应商"] or "(空)"} 供={a["供应商"] or "(空)"}')
        print()

    # 10.8 侧：未被使用的行
    used_keys = {k for _, (k, _, _) in ok} | {k for _, (k, _, _) in multi}
    unused = []
    for a in amt:
        keys = {norm(a[lvl]) for lvl in ('B', 'C', 'D') if a[lvl]}
        if not (keys & used_keys):
            unused.append(a)
    print(f'══ 归一化后仍未用到的 10.8 条目：{len(unused)} 条 ══')
    for a in unused:
        print(f'   R{a["row"]:>3} 序{a["序号"]:>3} B="{a["B"][:20]}" C="{a["C"][:12]}" D="{a["D"][:18]}" '
              f'新={a["新供应商"] or "(空)"} 供={a["供应商"] or "(空)"}')


if __name__ == '__main__':
    main()
