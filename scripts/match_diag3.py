#!/opt/data/.venv/bin/python3
# -*- coding: utf-8 -*-
"""匹配诊断第三段：改正匹配方向（先叶子后父级），量化最终残留

匹配优先级（深 → 浅）：
  合并表「子系统」 → 10.8 的 D，再 C，再 B
  合并表「系统」   → 10.8 的 D，再 C，再 B
理由：合并表的「系统」常是父级（如「应用服务」对应 10 条），
      拿父级名去匹配必然一对多；叶子名才对得准。

只读，不写文件。
用法: python3 match_diag3.py <金额表.xlsx> <合并分工表.xlsx>
"""
import re
import sys
from collections import Counter, defaultdict

from openpyxl import load_workbook

STRIP = [r'（升级）', r'\(升级\)', r'（平台建设部分）', r'（运营实施服务部分）',
         r'（决策分析服务部分）', r'（采购数据）', r'（抓取数据并入仓）', r'（标准层）']


def norm(s):
    # 🚨 顺序要紧：必须**先**用全角原样剥后缀，**再**转半角括号。
    #    反过来写（先转半角）会让「（平台建设部分）」这类全角后缀永远剥不掉，
    #    表现为「应用服务」等父级名被大量误当叶子键，白白多出一堆一对多。
    s = str(s or '').replace('，', '、')
    for p in STRIP:
        s = re.sub(p, '', s)
    s = s.replace('（', '(').replace('）', ')')
    for p in (r'\(升级\)',):
        s = re.sub(p, '', s)
    return re.sub(r'[\s\u3000]+', '', s).strip()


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
        if any(rec[k] for k in ('B', 'C', 'D')):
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

    # 索引：归一化名 → [(rec, 层级)]，层级深浅记录
    idx = defaultdict(list)
    for a in amt:
        for lvl in ('D', 'C', 'B'):
            if a[lvl]:
                idx[norm(a[lvl])].append((a, lvl, {'D': 3, 'C': 2, 'B': 1}[lvl]))

    def lookup(name):
        k = norm(name)
        if not k or k in ('/', ''):
            return None
        hits = idx.get(k)
        if not hits:
            return None
        # 同一名字在多层出现时，取最深层的那些行
        deep = max(h[2] for h in hits)
        return k, [h for h in hits if h[2] == deep]

    got, conflict, miss = [], [], []
    for m in merged:
        res = lookup(m['子系统']) or lookup(m['系统'])
        if not res:
            miss.append(m)
            continue
        k, hits = res
        vals = {(h[0]['新供应商'], h[0]['供应商']) for h in hits}
        if len(vals) == 1:
            got.append((m, k, hits))
        else:
            conflict.append((m, k, hits))

    print('══ 最终匹配（先叶子后父级）══')
    print(f'  ✅ 唯一定位：{len(got)} / {len(merged)} 行')
    print(f'  ⚠️ 命中但供应商多值：{len(conflict)} 行')
    print(f'  ❌ 完全对不上：{len(miss)} 行\n')

    if miss:
        print('  ── 完全对不上（必须你定）──')
        for m in miss:
            print(f'    {m["来源"]} 序{m["序号"]:>3} 系统「{m["系统"]}」子系统「{m["子系统"]}」')
        print()

    if conflict:
        print('  ── 命中但同名多供应商（需按行对位或指定）──')
        for m, k, hits in conflict:
            print(f'    {m["来源"]} 序{m["序号"]:>3} 「{m["系统"]}」/「{m["子系统"]}」 键={k}')
            for a, lvl, _ in hits:
                print(f'        ← 10.8 R{a["row"]:>3} 序{a["序号"]:>3} {lvl} 新={a["新供应商"] or "(空)"} 供={a["供应商"] or "(空)"}')
        print()

    used = set()
    for _, k, _ in got:
        used.add(k)
    for _, k, _ in conflict:
        used.add(k)
    unused = [a for a in amt if not ({norm(a[l]) for l in ('B', 'C', 'D') if a[l]} & used)]
    print(f'══ 10.8 里未被使用的条目：{len(unused)} 条 ══')
    for a in unused:
        print(f'   R{a["row"]:>3} 序{a["序号"]:>3} B="{a["B"][:22]}" C="{a["C"][:14]}" D="{a["D"][:20]}" '
              f'新={a["新供应商"] or "(空)"} 供={a["供应商"] or "(空)"}')
    print()
    print('══ 10.8 供应商列空值的行 ══')
    for a in amt:
        if not a['供应商']:
            print(f'   R{a["row"]:>3} 序{a["序号"]:>3} {a["B"][:18]:18s} 新供应商={a["新供应商"] or "(空)"}')
    print()
    print('══ 新供应商="待定" 的行 ══')
    for a in amt:
        if a['新供应商'] == '待定':
            print(f'   R{a["row"]:>3} 序{a["序号"]:>3} {a["B"][:20]:20s} {a["C"][:12]:12s} {a["D"][:18]:18s} 供应商={a["供应商"]}')


if __name__ == '__main__':
    main()
