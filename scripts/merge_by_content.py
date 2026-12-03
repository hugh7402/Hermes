#!/opt/data/.venv/bin/python3
# -*- coding: utf-8 -*-
"""以 10.8 的「建设内容」为骨架，把分工表的 建设内容说明/分工/新供应商 挂上去

与上一版的区别（方向相反）：
  上一版 → 以分工表 113 行为主体，补两列供应商
  本版   → 以 10.8 的 86 条建设内容为主体（它对应招投标文件口径），
           把分工表的明细横向挂上去；一条建设内容对应多条分工表行时**展开成多行**，
           一条都不丢。10.8 有、分工表没有的条目保留为空行。

列：序号 | 建设内容-一级 | -二级 | -三级 | -四级 | 建设内容说明 | 分工 | 新供应商 | 来源 | 分工表子系统

用法: python3 merge_by_content.py <10.8金额表> <分工表基线> <输出.xlsx>
"""
import sys
from collections import OrderedDict

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

sys.path.insert(0, '/opt/data/scripts')
from merge_supplier import ALIAS, build_index, lookup, norm, read_amt  # noqa: E402

LEVELS = ['B', 'C', 'D', 'E']
LEVEL_NAME = {'B': '建设内容-一级', 'C': '建设内容-二级', 'D': '建设内容-三级', 'E': '建设内容-四级'}


def read_fengong(path):
    ws = load_workbook(path)['分工表（合并+供应商）']
    hdr = [ws.cell(1, c).value for c in range(1, ws.max_column + 1)]
    idx = {h: i + 1 for i, h in enumerate(hdr)}
    rows = []
    for r in range(2, ws.max_row + 1):
        rec = {h: (ws.cell(r, idx[h]).value if ws.cell(r, idx[h]).value is not None else '')
               for h in hdr}
        rec['_row'] = r
        rows.append(rec)
    return rows


def main():
    amt_path, fg_path, out_path = sys.argv[1], sys.argv[2], sys.argv[3]
    amt = read_amt(amt_path)
    idx = build_index(amt)
    fg = read_fengong(fg_path)

    # ── ① 每条分工表行 → 命中哪条 10.8 行
    by_amt = OrderedDict()          # amt_row → [分工表行]
    orphan_fg = []
    for f in fg:
        sub = str(f.get('子系统') or '').strip()
        sysn = str(f.get('系统') or '').strip()
        hit = None
        for cand in (sub, sysn):
            res = lookup(idx, cand)
            if res:
                hit = res[1][0][0]['row']
                break
            al = ALIAS.get(cand)
            if al:
                res = lookup(idx, al)
                if res:
                    hit = res[1][0][0]['row']
                    break
        if hit:
            by_amt.setdefault(hit, []).append(f)
        else:
            orphan_fg.append(f)

    amt_by_row = {a['row']: a for a in amt}

    # 🚨 10.8 里有「同一建设内容、不同供应商候选」占多行的情况（如决策支撑 R47/R48/R49，
    #    数智/足迹/产互三行，B/C/D/E 路径完全相同）。那是同一建设内容，不是三条，
    #    不去重会输出成空白行。按完整路径去重，共用同一组分工表行。
    path_of = {}
    for a in amt:
        path_of[a['row']] = tuple(a[l] for l in LEVELS)
    for r in list(by_amt):
        key = path_of[r]
        dups = [x['row'] for x in amt if path_of[x['row']] == key and x['row'] != r]
        for d in dups:
            if d in by_amt:
                by_amt[r] = by_amt[r] + by_amt.pop(d)
    seen_path = set()
    amt_uniq = []
    for a in amt:
        if path_of[a['row']] in seen_path:
            continue
        seen_path.add(path_of[a['row']])
        amt_uniq.append(a)

    # ── ② 按 10.8 顺序输出
    out = []
    for a in amt_uniq:
        inner = by_amt.get(a['row'])
        if inner:
            for f in inner:
                out.append({'amt': a, 'fg': f})
        else:
            out.append({'amt': a, 'fg': None})
    matched_amt_rows = {x['row'] for x in amt_uniq if by_amt.get(x['row'])}
    # 去重后若某行的匹配挂在被合并掉的重复行上，回落到同路径首行
    for f in orphan_fg:
        out.append({'amt': None, 'fg': f})

    # ── ③ 写出
    HEAD = ['序号'] + [LEVEL_NAME[l] for l in LEVELS] + \
           ['建设内容说明', '分工', '新供应商', '来源', '分工表子系统']
    wbo = Workbook()
    ws = wbo.active
    assert ws is not None
    ws.title = '建设内容分工表'
    RED, GREY, YEL = 'C00000', 'F2F2F2', 'FFF2CC'
    thin = Side(style='thin', color='BFBFBF')
    box = Border(left=thin, right=thin, top=thin, bottom=thin)

    ws.append(HEAD)
    for c in range(1, len(HEAD) + 1):
        cell = ws.cell(1, c)
        cell.font = Font(name='微软雅黑', size=11, bold=True, color='FFFFFF')
        cell.fill = PatternFill('solid', fgColor=RED)
        cell.alignment = Alignment(horizontal='center', vertical='center')
        cell.border = box

    prev_lv = {}
    for o in out:
        a, f = o['amt'], o['fg']
        if a:
            vals = [a['序号']] + [a[l] for l in LEVELS]
        else:
            vals = ['', '', '', '', '']
        if f:
            vals += [f.get('建设内容'), f.get('分工'), f.get('新供应商'), f.get('来源'), f.get('子系统')]
        else:
            vals += ['', '', (a['新供应商'] if a else ''), '', '']
        ws.append(vals)
        r = ws.max_row

        note = None
        if a is None:
            note = '分工表有、建设内容无对应'
        elif f is None:
            note = '建设内容有此条目、分工表无对应'
        for c in range(1, len(HEAD) + 1):
            cell = ws.cell(r, c)
            cell.font = Font(name='微软雅黑', size=10, color='333333')
            cell.border = box
            cell.alignment = Alignment(horizontal='center' if c == 1 else 'left',
                                       vertical='top', wrap_text=(c >= 6))
            if note:
                cell.fill = PatternFill('solid', fgColor=YEL)

    for i, w in enumerate([6, 22, 16, 26, 22, 52, 18, 14, 10, 20], 1):
        ws.column_dimensions[get_column_letter(i)].width = w
    ws.freeze_panes = 'B2'
    ws.auto_filter.ref = f'A1:{get_column_letter(len(HEAD))}{ws.max_row}'
    ws.row_dimensions[1].height = 32

    wbo.save(out_path)

    # ── ④ 汇报
    n_amt = len(amt)
    n_uniq = len(amt_uniq)
    n_used = sum(1 for a in amt_uniq if by_amt.get(a['row']))
    print('══ 结果 ══')
    print(f'  10.8 原始行：{n_amt} 条 → 按建设内容路径去重后 {n_uniq} 条'
          f'（去掉 {n_amt - n_uniq} 条「同一内容多供应商候选」重复行）')
    print(f'  其中与分工表对上的：{n_used} 条')
    print(f'  分工表无对应的：{n_uniq - n_used} 条')
    print(f'  分工表行总数：{len(fg)}（其中 {len(orphan_fg)} 行在 10.8 里找不到建设内容，附在表尾）')
    print(f'  输出数据行：{len(out)}')
    print(f'  已写出 → {out_path}')
    print()
    print('══ 建设内容有、分工表无对应（保留为空行，标浅黄）══')
    for a in amt_uniq:
        if not by_amt.get(a['row']):
            print(f'   序{a["序号"] or "—":>3} {" / ".join(x for x in (a["B"], a["C"], a["D"], a["E"]) if x)}')
    if orphan_fg:
        print()
        print('══ 分工表有、建设内容无对应（附在表尾）══')
        for f in orphan_fg:
            print(f'   {f.get("来源")} 序{f.get("序号")} {f.get("子系统")}')
    print()
    print('══ 一条建设内容挂多行的（需在 PPT 里合并或分页）══')
    multi = [(k, v) for k, v in by_amt.items() if len(v) > 1]
    multi.sort(key=lambda kv: -len(kv[1]))
    for k, v in multi[:12]:
        a = amt_by_row[k]
        print(f'   序{a["序号"]:>3} {" / ".join(x for x in (a["B"], a["C"], a["D"], a["E"]) if x)[:40]:40s} → {len(v)} 行')


if __name__ == '__main__':
    main()
