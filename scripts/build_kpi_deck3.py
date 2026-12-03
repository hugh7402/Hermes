#!/opt/data/.venv/bin/python3
# -*- coding: utf-8 -*-
"""在 8 页汇报中，把 P2 换成用户选定的「方案二 · 树状展开」

其余 7 页沿用 build_kpi_deck2.py 的实现，只覆盖 P2。
树状结构：左根节点 → 竖向主干 → 六个维度节点 → 十八行指标（行内「指标名 │ 量化目标」＋验收类别角标）
"""
import sys

sys.path.insert(0, '/opt/data/scripts')

import build_kpi_deck2 as D2
from build_p2_schemas import DIMS
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Emu, Inches, Pt

WHITE = D2.WHITE
RED = D2.RED
RED_DEEP = D2.RED_DEEP
RED_MID = D2.RED_MID
PINK_LT = D2.PINK_LT
PINK_MD = D2.PINK_MD
PINK_DP = D2.PINK_DP
BORDER = D2.BORDER
INK = D2.INK
GRAY = D2.GRAY
LGRAY = D2.LGRAY
BG = D2.BG
TX, TW = D2.TX, D2.TW
BODY_TOP, BODY_BOT = D2.BODY_TOP, D2.BODY_BOT
LEAD_Y = D2.LEAD_Y


def cls_badge(sl, x, y, cls, w=0.56, h=0.17, fs=6):
    own = (cls == '自主')
    D2.rect(sl, x, y, w, h, fill=PINK_MD if own else BG, line=None,
            shape=MSO_SHAPE.ROUNDED_RECTANGLE, adj=0.35)
    D2.text(sl, x, y + 0.010, w, h, cls, fs, True,
            RED_DEEP if own else LGRAY, PP_ALIGN.CENTER)


def p2(sl):
    D2.page_head(sl, '成效指标体系', '综合指标详细说明')
    D2.seg_para(sl, TX, LEAD_Y, TW, 0.24,
                [('六个维度、18 项指标', True, RED),
                 ('逐项明确指标内涵、核心量化目标与阶段性验收标准，是全项目唯一的验收与考核口径，'
                  '不再另设标准。', False, GRAY)])
    D2.seg_para(sl, TX, LEAD_Y + 0.30, TW, 0.24,
                [('其中', False, GRAY), ('10 项为第一类·平台自主、8 项为第二类·依赖外部', True, RED),
                 ('，责任边界在指标层面就已划定，避免验收时争议。', False, GRAY)])

    total = sum(len(d[3]) for d in DIMS)
    row_h, gap_g = 0.26, 0.115
    y = BODY_TOP + 0.06

    root_x, root_w = TX, 1.66
    dim_x, dim_w = TX + 1.92, 1.74
    item_x = dim_x + dim_w + 0.30
    item_w = TX + TW - item_x

    # ── 根节点
    root_h = 1.52
    root_y = BODY_TOP + (BODY_BOT - BODY_TOP - root_h) / 2
    D2.rect(sl, root_x, root_y, root_w, root_h, fill=RED)
    D2.text(sl, root_x, root_y + 0.16, root_w, 0.28, '综合评价', 13, True, WHITE,
            PP_ALIGN.CENTER)
    D2.text(sl, root_x, root_y + 0.46, root_w, 0.28, '指标体系', 13, True, WHITE,
            PP_ALIGN.CENTER)
    D2.rect(sl, root_x + 0.30, root_y + 0.84, root_w - 0.60, 0.012,
            fill=RGBColor(0xE8, 0xA9, 0xAC))
    D2.text(sl, root_x, root_y + 0.94, root_w, 0.22, '6 个维度', 8.5, False,
            RGBColor(0xF3, 0xD6, 0xD8), PP_ALIGN.CENTER)
    D2.text(sl, root_x, root_y + 1.17, root_w, 0.24, f'{total} 项指标', 10, True,
            WHITE, PP_ALIGN.CENTER)

    # ── 竖向主干位置（先算各维度组的中心）
    centers = []
    yy = y
    for name, note, tint, items in DIMS:
        n = len(items)
        gh = n * row_h + (n - 1) * 0.02
        centers.append((yy, gh))
        yy += gh + gap_g
    trunk_x = root_x + root_w + 0.17
    first_c = centers[0][0] + centers[0][1] / 2
    last_c = centers[-1][0] + centers[-1][1] / 2
    # 根 → 主干
    D2.rect(sl, root_x + root_w, root_y + root_h / 2 - 0.009,
            trunk_x - (root_x + root_w), 0.018, fill=RED_MID)
    # 主干竖线
    D2.rect(sl, trunk_x - 0.009, first_c, 0.018, last_c - first_c, fill=RED_MID)

    for di, (name, note, tint, items) in enumerate(DIMS):
        n = len(items)
        gy, gh = centers[di]
        # 维度节点
        dy = gy + (gh - 0.62) / 2
        cy = dy + 0.31
        D2.rect(sl, trunk_x, cy - 0.009, dim_x - trunk_x, 0.018, fill=RED_MID)
        D2.rect(sl, dim_x, dy, dim_w, 0.62, fill=PINK_MD)
        D2.rect(sl, dim_x, dy, 0.040, 0.62, fill=RED)
        D2.text(sl, dim_x + 0.12, dy + 0.05, dim_w - 0.22, 0.26, name, 10.5, True, RED_DEEP)
        D2.text(sl, dim_x + 0.12, dy + 0.31, dim_w - 0.22, 0.22, f'{n} 项 · {note}', 6.8,
                False, GRAY)
        # 维度 → 指标
        stem_x = dim_x + dim_w
        D2.rect(sl, stem_x, gy + row_h / 2 - 0.009, 0.018, gh - row_h, fill=RED_MID)
        for j, (nm, tgt, cls) in enumerate(items):
            ry = gy + j * (row_h + 0.02)
            D2.rect(sl, stem_x, ry + row_h / 2 - 0.009, 0.26, 0.018, fill=RED_MID)
            D2.rect(sl, item_x, ry, item_w, row_h,
                    fill=WHITE if di % 2 == 0 else PINK_LT)
            D2.text(sl, item_x + 0.10, ry, 0.32, row_h, f'{j+1:02d}', 6.8, False, LGRAY,
                    anchor=MSO_ANCHOR.MIDDLE)
            D2.text(sl, item_x + 0.44, ry, 2.62, row_h, nm, 8.5, True, INK,
                    anchor=MSO_ANCHOR.MIDDLE, wrap=False)
            D2.rect(sl, item_x + 3.10, ry + 0.05, 0.010, row_h - 0.10, fill=BORDER)
            D2.text(sl, item_x + 3.22, ry, item_w - 4.14, row_h, tgt, 7.5, False, GRAY,
                    anchor=MSO_ANCHOR.MIDDLE, wrap=False)
            cls_badge(sl, item_x + item_w - 0.66, ry + (row_h - 0.17) / 2, cls)


def build(src, out):
    sysnames, pairs, lines = D2.load(src)
    prs = Presentation()
    prs.slide_width = Emu(int(D2.PW * 914400))
    prs.slide_height = Emu(int(D2.PH * 914400))
    blank = prs.slide_layouts[6]
    fns = [D2.p1, p2, lambda s: D2.p3(s, pairs), lambda s: D2.p4(s, lines),
           D2.p5, D2.p6, D2.p7, D2.p8]
    for fn in fns:
        fn(prs.slides.add_slide(blank))
    prs.save(out)
    return len(sysnames), len(pairs), len(lines), sum(x[1] for x in lines)


if __name__ == '__main__':
    a, b, c, d = build(sys.argv[1], sys.argv[2])
    print(f'  源表：{a} 顶层系统 · {b} 系统建设指标 · {c} 主线 · {d} 任务')
    print(f'  已写出 → {sys.argv[2]}')
