#!/opt/data/.venv/bin/python3
# -*- coding: utf-8 -*-
"""8 页汇报的定稿构建器（在 build_kpi_deck2 基础上覆盖 P2 / P3）

覆盖内容：
  P2 树状展开  —— 角标由「自主 / 外部」改为「第一类 / 第二类」
  P3 平台建设  —— 56 个系统建设指标逐个按验收类别标记：
                  第一类·平台自主 55 项（白底浅粉侧条）
                  第二类·依赖外部  1 项（浅粉实底 + 深红字，即国省数据登记平台协同服务）
                  并加图例说明；验收类别逐行从源表读，未标行按上级系统继承
"""
import sys

sys.path.insert(0, '/opt/data/scripts')

import build_kpi_deck2 as D2
from build_p2_schemas import DIMS
from build_p4_dr import p4 as p4_dr
from build_p4_schemas import load_lines as load_p4lines
from build_p3_plat import p3 as p3_plat, load_pairs as load_p3pairs
from build_p2_tree import p2 as p2_tree
from build_p4_lines import p4 as p4_lines
from build_p5_ops2 import p5 as p5_ops
import build_p6_stages as P6S
from build_p7_rules import p7 as p7_rules
from openpyxl import load_workbook
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Emu, Inches, Pt

WHITE, RED, RED_DEEP, RED_MID = D2.WHITE, D2.RED, D2.RED_DEEP, D2.RED_MID
PINK_LT, PINK_MD, PINK_DP = D2.PINK_LT, D2.PINK_MD, D2.PINK_DP
BORDER, INK, GRAY, LGRAY, BG = D2.BORDER, D2.INK, D2.GRAY, D2.LGRAY, D2.BG
TX, TW = D2.TX, D2.TW
BODY_TOP, BODY_BOT, LEAD_Y = D2.BODY_TOP, D2.BODY_BOT, D2.LEAD_Y


def badge2(sl, x, y, cls, w=0.62, h=0.18, fs=6.2):
    """验收类别角标：第一类·平台自主 / 第二类·依赖外部"""
    own = cls in ('一类', '自主')     # DIMS 里写「自主/外部」，P3 里写「一类/二类」，两种都认
    D2.rect(sl, x, y, w, h, fill=PINK_MD if own else BG, line=None,
            shape=MSO_SHAPE.ROUNDED_RECTANGLE, adj=0.35)
    D2.text(sl, x, y + 0.010, w, h, '第一类' if own else '第二类', fs, True,
            RED_DEEP if own else GRAY, PP_ALIGN.CENTER)


# ══════════════ 数据：56 项 + 验收类别 ══════════════
def load_plat(path):
    wb = load_workbook(path, data_only=True)
    wp = wb['目标成效详细指标-平台建设']
    pairs, seen = [], set()
    cur_sys, cur_cls = None, None
    for r in range(3, wp.max_row + 1):
        a = wp.cell(r, 2).value
        b = wp.cell(r, 3).value
        f = wp.cell(r, 6).value
        a = str(a).replace('\n', '').strip() if a else ''
        b = str(b).replace('\n', '').strip() if b else ''
        fs = str(f) if f else ''
        if '第一类' in fs:
            cur_cls = '一类'
        elif '第二类' in fs:
            cur_cls = '二类'
        if a:
            cur_sys = a
            if cur_cls is None:
                cur_cls = '一类'
        if a or b:
            disp = b if (b and b not in ('/', cur_sys)) else cur_sys
            if disp and disp not in seen:
                seen.add(disp)
                pairs.append((disp, cur_cls or '一类'))
    wo = wb['目标成效详细指标-数据运营']
    lines, cur2 = [], None
    for r in range(4, wo.max_row + 1):
        a = wo.cell(r, 2).value
        t = wo.cell(r, 3).value
        if a and str(a).strip():
            cur2 = str(a).replace('\n', '').strip()
            if cur2 and all(x[0] != cur2 for x in lines):
                lines.append([cur2, 0])
        if cur2 and t and str(t).strip() and lines:
            lines[-1][1] += 1
    return pairs, lines


# ══════════════ P2 树状展开 ══════════════
def p2(sl):
    D2.page_head(sl, '成效指标体系', '综合指标详细说明')
    D2.seg_para(sl, TX, LEAD_Y, TW, 0.24,
                [('六个维度、18 项指标', True, RED),
                 ('逐项明确指标内涵、核心量化目标与阶段性验收标准，是全项目唯一的验收与考核口径，'
                  '不再另设标准。', False, GRAY)])
    D2.seg_para(sl, TX, LEAD_Y + 0.30, TW, 0.24,
                [('其中', False, GRAY),
                 ('10 项为第一类·平台自主、8 项为第二类·依赖外部', True, RED),
                 ('，责任边界在指标层面就已划定，避免验收时争议。', False, GRAY)])

    total = sum(len(d[3]) for d in DIMS)
    row_h, gap_g = 0.26, 0.115
    y = BODY_TOP + 0.06
    root_x, root_w = TX, 1.66
    dim_x, dim_w = TX + 1.92, 1.74
    item_x = dim_x + dim_w + 0.30
    item_w = TX + TW - item_x

    root_h = 1.52
    root_y = BODY_TOP + (BODY_BOT - BODY_TOP - root_h) / 2
    D2.rect(sl, root_x, root_y, root_w, root_h, fill=RED)
    D2.text(sl, root_x, root_y + 0.16, root_w, 0.28, '综合评价', 13, True, WHITE, PP_ALIGN.CENTER)
    D2.text(sl, root_x, root_y + 0.46, root_w, 0.28, '指标体系', 13, True, WHITE, PP_ALIGN.CENTER)
    D2.rect(sl, root_x + 0.30, root_y + 0.84, root_w - 0.60, 0.012, fill=PINK_DP)
    D2.text(sl, root_x, root_y + 0.94, root_w, 0.22, '6 个维度', 8.5, False,
            RGBColor(0xF3, 0xD6, 0xD8), PP_ALIGN.CENTER)
    D2.text(sl, root_x, root_y + 1.17, root_w, 0.24, f'{total} 项指标', 10, True,
            WHITE, PP_ALIGN.CENTER)

    centers, yy = [], y
    for name, note, tint, items in DIMS:
        n = len(items)
        gh = n * row_h + (n - 1) * 0.02
        centers.append((yy, gh))
        yy += gh + gap_g
    trunk_x = root_x + root_w + 0.17
    first_c = centers[0][0] + centers[0][1] / 2
    last_c = centers[-1][0] + centers[-1][1] / 2
    D2.rect(sl, root_x + root_w, root_y + root_h / 2 - 0.009,
            trunk_x - (root_x + root_w), 0.018, fill=RED_MID)
    D2.rect(sl, trunk_x - 0.009, first_c, 0.018, last_c - first_c, fill=RED_MID)

    for di, (name, note, tint, items) in enumerate(DIMS):
        n = len(items)
        gy, gh = centers[di]
        dy = gy + (gh - 0.62) / 2
        cy = dy + 0.31
        D2.rect(sl, trunk_x, cy - 0.009, dim_x - trunk_x, 0.018, fill=RED_MID)
        D2.rect(sl, dim_x, dy, dim_w, 0.62, fill=PINK_MD)
        D2.rect(sl, dim_x, dy, 0.040, 0.62, fill=RED)
        D2.text(sl, dim_x + 0.12, dy + 0.05, dim_w - 0.22, 0.26, name, 10.5, True, RED_DEEP)
        D2.text(sl, dim_x + 0.12, dy + 0.31, dim_w - 0.22, 0.22, f'{n} 项 · {note}', 6.8,
                False, GRAY)
        stem_x = dim_x + dim_w
        D2.rect(sl, stem_x, gy + row_h / 2 - 0.009, 0.018, gh - row_h, fill=RED_MID)
        for j, (nm, tgt, cls) in enumerate(items):
            ry = gy + j * (row_h + 0.02)
            D2.rect(sl, stem_x, ry + row_h / 2 - 0.009, 0.26, 0.018, fill=RED_MID)
            D2.rect(sl, item_x, ry, item_w, row_h, fill=WHITE if di % 2 == 0 else PINK_LT)
            D2.text(sl, item_x + 0.10, ry, 0.32, row_h, f'{j+1:02d}', 6.8, False, LGRAY,
                    anchor=MSO_ANCHOR.MIDDLE)
            D2.text(sl, item_x + 0.44, ry, 2.62, row_h, nm, 8.5, True, INK,
                    anchor=MSO_ANCHOR.MIDDLE, wrap=False)
            D2.rect(sl, item_x + 3.10, ry + 0.05, 0.010, row_h - 0.10, fill=BORDER)
            D2.text(sl, item_x + 3.22, ry, item_w - 4.20, row_h, tgt, 7.5, False, GRAY,
                    anchor=MSO_ANCHOR.MIDDLE, wrap=False)
            badge2(sl, item_x + item_w - 0.68, ry + (row_h - 0.18) / 2, cls)


# ══════════════ P3 平台建设（按验收类别标记）══════════════
def p3(sl, pairs):
    n1 = sum(1 for _, c in pairs if c == '一类')
    n2 = sum(1 for _, c in pairs if c == '二类')
    page_head = D2.page_head
    page_head(sl, '成效指标体系', '分项指标一：平台建设')
    D2.seg_para(sl, TX, LEAD_Y, TW, 0.24,
                [(f'{len(pairs)} 个系统建设指标', True, RED),
                 ('统一用一把尺子验收：功能建成即验收，不分期；其中 '
                  f'{n1} 项为第一类·平台自主、{n2} 项为第二类·依赖外部。', False, GRAY)])
    D2.seg_para(sl, TX, LEAD_Y + 0.30, TW, 0.24,
                [('验收同时要求', False, GRAY),
                 ('平台对应的运营成效指标同步达成', True, RED),
                 ('，避免平台建好而数据没用起来。', False, GRAY)])

    # 引文框
    y, h = 1.62, 0.50
    D2.rect(sl, TX, y, TW, h, fill=PINK_LT, line=BORDER, lw=0.75)
    D2.rect(sl, TX, y, 0.055, h, fill=RED)
    D2.text(sl, TX + 0.20, y, 1.20, h, '统一验收标准', 9.5, True, RED_DEEP,
            anchor=MSO_ANCHOR.MIDDLE)
    D2.text(sl, TX + 1.48, y, TW - 1.68, h,
            '完成初设、招标文件要求的所有功能的开发、对接、测试及安全测评，具备上线运行条件。',
            10.5, False, INK, anchor=MSO_ANCHOR.MIDDLE)

    # 图例（样块与网格格子同款样式）
    ly = 2.14
    ch_h, ch_w = 0.22, 0.72
    D2.rect(sl, TX, ly, ch_w, ch_h, fill=WHITE, line=PINK_MD, lw=0.6)
    D2.rect(sl, TX, ly, 0.028, ch_h, fill=PINK_DP)
    D2.text(sl, TX, ly, ch_w, ch_h, '第一类', 6.5, False, INK,
            PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
    D2.text(sl, TX + ch_w + 0.10, ly, 3.1, ch_h, f'·平台自主　{n1} 项', 9, True,
            RED_DEEP, anchor=MSO_ANCHOR.MIDDLE)
    lx2 = TX + 4.30
    D2.rect(sl, lx2, ly, ch_w, ch_h, fill=PINK_MD, line=RED, lw=1.0)
    D2.rect(sl, lx2, ly, 0.028, ch_h, fill=RED)
    D2.text(sl, lx2, ly, ch_w, ch_h, '第二类', 6.5, True, RED_DEEP,
            PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
    D2.text(sl, lx2 + ch_w + 0.10, ly, TX + TW - lx2 - ch_w - 0.10, ch_h,
            f'·依赖外部　{n2} 项（国省数据登记平台协同服务，依赖国家平台）', 9, True,
            RED, anchor=MSO_ANCHOR.MIDDLE)

    # 56 项网格 7×8
    gy = 2.42
    cols = 7
    rows = -(-len(pairs) // cols)
    pitch = (6.28 - gy) / rows
    chh = min(0.32, pitch - 0.09)
    cw = (TW - (cols - 1) * 0.05) / cols
    for i, (s, cls) in enumerate(pairs):
        c, r = i % cols, i // cols
        x = TX + c * (cw + 0.05)
        yy = gy + r * pitch
        two = (cls == '二类')
        D2.rect(sl, x, yy, cw, chh, fill=PINK_MD if two else WHITE,
                line=RED if two else PINK_MD, lw=1.0 if two else 0.6)
        D2.rect(sl, x, yy, 0.028, chh, fill=RED if two else PINK_DP)
        D2.text(sl, x + 0.07, yy, 0.22, chh, f'{i+1:02d}', 6, False,
                RED_DEEP if two else LGRAY, anchor=MSO_ANCHOR.MIDDLE)
        tw_ = cw - 0.30
        fsc = 6.4
        for cand in (7.5, 7.2, 7.0, 6.8, 6.6, 6.4):
            if len(s) * cand / 72 <= tw_:
                fsc = cand
                break
        D2.text(sl, x + 0.28, yy, tw_, chh, s, fsc, two,
                RED_DEEP if two else INK, anchor=MSO_ANCHOR.MIDDLE)

    # 建成节拍
    y = 6.42
    h = 0.50
    D2.rect(sl, TX, y, 1.06, h, fill=PINK_MD)
    D2.text(sl, TX, y, 1.06, h, '建成节拍', 9.5, True, RED_DEEP, PP_ALIGN.CENTER,
            MSO_ANCHOR.MIDDLE)
    segs = [('2026 年 12 月底', '主体平台建成，具备上线运行条件'),
            ('2027 年 2 月底', '全部建成，完成系统初验'),
            ('2027 年 5 月底', '完成系统终验')]
    sw = (TW - 1.06 - 0.08 - 2 * 0.08) / 3
    for i, (t1, t2) in enumerate(segs):
        x = TX + 1.06 + 0.08 + i * (sw + 0.08)
        D2.rect(sl, x, y, sw, h, fill=WHITE, line=BORDER, lw=0.7)
        D2.text(sl, x + 0.14, y + 0.05, sw - 0.28, 0.22, t1, 9, True, RED_DEEP)
        D2.text(sl, x + 0.14, y + 0.26, sw - 0.28, 0.20, t2, 8, False, GRAY)


def build(src, out):
    pairs, lines = load_plat(src)
    prs = Presentation()
    prs.slide_width = Emu(int(D2.PW * 914400))
    prs.slide_height = Emu(int(D2.PH * 914400))
    blank = prs.slide_layouts[6]
    fns = [D2.p1, p2_tree, lambda s: p3_plat(s, load_p3pairs(src)),
           lambda s: p4_lines(s, load_p4lines(src)),
           p5_ops, P6S.p6, D2.p7, D2.p8]
    for fn in fns:
        fn(prs.slides.add_slide(blank))
    prs.save(out)
    n1 = sum(1 for _, c in pairs if c == '一类')
    n2 = sum(1 for _, c in pairs if c == '二类')
    return len(pairs), n1, n2, sum(x[1] for x in lines)


if __name__ == '__main__':
    a, b, c, d = build(sys.argv[1], sys.argv[2])
    print(f'  56 项验收类别：第一类 {b} 项 · 第二类 {c} 项（合计 {a}）· 运营任务 {d} 项')
    print(f'  已写出 → {sys.argv[2]}')
