#!/opt/data/.venv/bin/python3
# -*- coding: utf-8 -*-
"""把 10.8 的「新供应商 / 供应商」并入合并分工表，并在存疑行标黄

10.8 的层级是 B→C→D→E 四级，**E 列才是叶子层，且与合并表子系统名基本一一对应**。
匹配优先级（深→浅）：E → D → C → B。

标黄情形（YELLOW_REASON 会写进「备注(自动)」列）：
  1. 靠别名映射对上（名称不一致，推断）
  2. 完全找不到来源
  3. 新供应商 = 待定
  4. 供应商为空
  5. 同一条 10.8 行被复用到多行（父级一行对多个子行 / 双侧重复）
  6. 10.8 同名多供应商无法唯一定位

用法: python3 merge_supplier.py <金额表.xlsx> <合并分工表.xlsx> <输出.xlsx>
"""
import re
import sys
from collections import defaultdict

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

STRIP = [r'（升级）', r'（平台建设部分）', r'（运营实施服务部分）', r'（决策分析服务部分）',
         r'（采购数据）', r'（抓取数据并入仓）', r'（标准层）', r'（数据融合、地图服务部分）']

# 名称不一致、需人工映射的（合并表 → 10.8 名字）
ALIAS = {
    '网络与数据安全管理中心': '数据安全管理中心',
    '定开': '数据安全管理中心',
    '社会数据入仓（采购数据）': '社会数据',
    '互联网数据（抓取数据并入仓）': '互联网数据',
    '国家回流数据归集': '国家回流归集',
    '市（州）数据归集': '市（州）归集',
    '清洗库（标准层）': '清洗库',
    '一数一源管理系统': '一数一源管理子系统',
    '数据模型 （模型分析库）': '数据模型（模型分析库）',
    '电子证照库': '电子证照基础库',
}


def norm(s):
    s = str(s or '').replace('，', '、')
    for p in STRIP:
        s = re.sub(p, '', s)
    # 「市（州）」与「市州」是同一事物的两种写法，两边都有，统一成「市州」
    s = s.replace('（州）', '州')
    s = s.replace('（', '(').replace('）', ')')
    s = re.sub(r'\(升级\)', '', s)
    return re.sub(r'[\s\u3000]+', '', s).strip()


def read_amt(path):
    ws = load_workbook(path, data_only=True)['10.8']
    # 🚨 必须展开合并单元格：C/D 两级大量靠合并表达层级，
    #    不展开的话「基础库」只命中首行 R20，父级名退化成单行匹配，
    #    电子证照库就会静默拿到 R20 的联通供应商（实际应是 R24 中智软件）。
    exp = {}
    for rng in ws.merged_cells.ranges:
        tl = ws.cell(rng.min_row, rng.min_col).value
        for rr in range(rng.min_row, rng.max_row + 1):
            for cc in range(rng.min_col, rng.max_col + 1):
                exp[(rr, cc)] = tl

    rows = []
    for r in range(4, ws.max_row + 1):
        def cv(c):
            v = ws.cell(r, c).value
            if v is None:
                v = exp.get((r, c))
            return '' if v is None else ' '.join(str(v).split())
        if cv(1) in ('合计：', '金额占比：', '毛利率'):
            continue
        rec = {'row': r, '序号': cv(1), 'B': cv(2), 'C': cv(3), 'D': cv(4), 'E': cv(5),
               '新供应商': cv(11), '供应商': cv(12)}
        if any(rec[k] for k in ('B', 'C', 'D', 'E')):
            rows.append(rec)
    return rows


def build_index(amt):
    """归一化名 → [(rec, 层级深浅)]；只对 E/D/C/B 建索引"""
    idx = defaultdict(list)
    depth = {'E': 4, 'D': 3, 'C': 2, 'B': 1}
    for a in amt:
        for lvl in ('E', 'D', 'C', 'B'):
            if a[lvl]:
                idx[norm(a[lvl])].append((a, lvl, depth[lvl]))
    return idx


def lookup(idx, name):
    k = norm(name)
    if not k or k == '/':
        return None
    hits = idx.get(k)
    if not hits:
        return None
    deep = max(h[2] for h in hits)
    return k, [h for h in hits if h[2] == deep]


def main():
    amt = read_amt(sys.argv[1])
    src = load_workbook(sys.argv[2])['分工表（合并）']
    idx = build_index(amt)

    hdr = [src.cell(1, c).value for c in range(1, src.max_column + 1)]
    merged = []
    for r in range(2, src.max_row + 1):
        merged.append({h: src.cell(r, i + 1).value for i, h in enumerate(hdr)})

    # 记录每条 10.8 行被用了几次（检测一对多复用）
    use_count = defaultdict(int)
    out = []
    for m in merged:
        sub = str(m.get('子系统') or '').strip()
        sysn = str(m.get('系统') or '').strip()
        reasons = []
        matched = None

        # 匹配顺序：子系统原名 → 子系统别名 → 系统原名 → 系统别名
        # 🚨 别名必须排在使用父级名（系统）之前。原顺序是「子系统→系统→别名」，
        #    结果「电子证照库」原名没中就直接被父级「基础库」接走，
        #    别名「电子证照基础库」永远轮不到，白白静默取错供应商。
        for cand in (sub, sysn):
            res = lookup(idx, cand)
            if res:
                matched = res
                break
            al = ALIAS.get(cand)
            if al:
                res = lookup(idx, al)
                if res:
                    matched = res
                    reasons.append(f'名称不一致，按别名「{al}」对上（请核）')
                    break

        newk = sup = ''
        if matched:
            k, hits = matched
            vals = {(h[0]['新供应商'], h[0]['供应商']) for h in hits}
            a0 = hits[0][0]
            newk, sup = a0['新供应商'], a0['供应商']
            use_count[a0['row']] += 1
            if len(vals) > 1:
                reasons.append(f'10.8 里同名有 {len(vals)} 种供应商，已取第 1 条(序{a0["序号"]})（请核）')
            if len(hits) > 1:
                reasons.append(f'10.8 该名对应 {len(hits)} 行，取 R{a0["row"]}')
        else:
            reasons.append('10.8 中找不到对应条目（请补）')

        if newk == '待定':
            reasons.append('新供应商=待定')
        if not sup:
            reasons.append('供应商为空')
        out.append({'m': m, '新供应商': newk, '供应商': sup, 'reasons': reasons, 'amt_row': matched[1][0][0]['row'] if matched else None})

    # 复用检测：只在「同一条 10.8 行被跨来源/跨模块复用」时才标黄
    # 🚨 上一版一律按「被用多次」标黄，结果 网络安全(10行)/数据安全(13行) 全被标黄——
    #    那两行在 10.8 里本来就是父级一行(安恒)对多个子项，供应商唯一、不是问题。
    #    真正要人工核的是「同一供应商被同时塞进平台建设和运营」这类。
    ctx = defaultdict(set)
    for o in out:
        if o['amt_row']:
            ctx[o['amt_row']].add((str(o['m'].get('来源') or ''), str(o['m'].get('模块') or '')))
    for o in out:
        if not o['amt_row']:
            continue
        groups = ctx[o['amt_row']]
        srcs = {g[0] for g in groups}
        if len(groups) > 1 and len(srcs) > 1:
            o['reasons'].append(
                f'同一条 10.8 行(R{o["amt_row"]})被平台建设与运营两侧共用（供应商可能不同，请核）')
        elif len(groups) > 1:
            o['reasons'].append(f'同一条 10.8 行(R{o["amt_row"]})被 {len(groups)} 个模块共用（请核）')

    # ── 写出
    HEAD = hdr + ['新供应商', '供应商', '备注（自动，请核对）']
    wbo = Workbook()
    ws = wbo.active
    assert ws is not None
    ws.title = '分工表（合并+供应商）'
    RED, YEL = 'C00000', 'FFFF00'
    thin = Side(style='thin', color='BFBFBF')
    border = Border(left=thin, right=thin, top=thin, bottom=thin)

    ws.append(HEAD)
    for c in range(1, len(HEAD) + 1):
        cell = ws.cell(1, c)
        cell.font = Font(name='微软雅黑', size=11, bold=True, color='FFFFFF')
        cell.fill = PatternFill('solid', fgColor=RED)
        cell.alignment = Alignment(horizontal='center', vertical='center')
        cell.border = border

    for o in out:
        m = o['m']
        ws.append([m.get(h) for h in hdr] + [o['新供应商'], o['供应商'], '；'.join(o['reasons'])])
        r = ws.max_row
        yellow = bool(o['reasons'])
        for c in range(1, len(HEAD) + 1):
            cell = ws.cell(r, c)
            cell.font = Font(name='微软雅黑', size=10, color='333333')
            cell.border = border
            cell.alignment = Alignment(horizontal='center' if c <= 3 else 'left',
                                       vertical='top', wrap_text=(c >= 7))
            if yellow:
                cell.fill = PatternFill('solid', fgColor=YEL)

    widths = [10, 6, 30, 30, 26, 22, 55, 18, 16, 18, 46]
    for i, w in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = w
    ws.freeze_panes = 'A2'
    ws.auto_filter.ref = f'A1:{get_column_letter(len(HEAD))}{ws.max_row}'
    ws.row_dimensions[1].height = 30

    # 第二个 sheet：问题清单
    ws2 = wbo.create_sheet('标黄清单')
    ws2.append(['行号(数据行)', '来源', '序号', '模块', '系统', '子系统', '新供应商', '供应商', '原因'])
    for c in range(1, 10):
        cell = ws2.cell(1, c)
        cell.font = Font(name='微软雅黑', size=10, bold=True, color='FFFFFF')
        cell.fill = PatternFill('solid', fgColor=RED)
        cell.alignment = Alignment(horizontal='center', vertical='center')
    n = 0
    for i, o in enumerate(out):
        if not o['reasons']:
            continue
        n += 1
        m = o['m']
        ws2.append([i + 1, m.get('来源'), m.get('序号'), m.get('模块'), m.get('系统'),
                    m.get('子系统'), o['新供应商'], o['供应商'], '；'.join(o['reasons'])])
    for i, w in enumerate([12, 10, 6, 26, 26, 20, 14, 18, 54], 1):
        ws2.column_dimensions[get_column_letter(i)].width = w
    ws2.freeze_panes = 'A2'

    wbo.save(sys.argv[3])
    total = len(out)
    print(f'══ 完成 ══')
    print(f'  总行数 {total}')
    print(f'  标黄 {n} 行（{n / total * 100:.1f}%）')
    print(f'  正常 {total - n} 行')
    print(f'  已写出 → {sys.argv[3]}')
    print()
    from collections import Counter
    rc = Counter()
    for o in out:
        for rsn in o['reasons']:
            key = rsn.split('（')[0].split('，')[0]
            rc[key] += 1
    print('  ── 标黄原因分布 ──')
    for k, v in rc.most_common():
        print(f'   {k}：{v} 行')


if __name__ == '__main__':
    main()
