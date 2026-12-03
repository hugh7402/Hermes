#!/opt/data/.venv/bin/python3
# -*- coding: utf-8 -*-
"""P2 综合指标详细说明（树状展开 · 单页版）

按用户 2026-12-02 意见：
  · 顶部加副标题 + 高度总结段，与 P3 / P4 同一套三层结构（副标题给判断 → 总结段讲逻辑 → 主体给证据）
  · 语言按厅级汇报口径，避免口语化表述
  · 18 行角标为「第一类 / 第二类」，与导语 10 项 / 8 项对应
"""
import sys

sys.path.insert(0, '/opt/data/scripts')

import build_kpi_deck2 as D2
from build_p2_schemas import DIMS
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Emu, Inches

WHITE, RED, RED_DEEP, RED_MID = D2.WHITE, D2.RED, D2.RED_DEEP, D2.RED_MID
PINK_LT, PINK_MD, PINK_DP = D2.PINK_LT, D2.PINK_MD, D2.PINK_DP
BORDER, INK, GRAY, LGRAY, BG = D2.BORDER, D2.INK, D2.GRAY, D2.LGRAY, D2.BG
TX, TW = D2.TX, D2.TW


def head(sl, title, subtitle):
    for r_ in (1.45, 1.05, 0.68):
        D2.rect(sl, 12.05 - r_, 7.32 - r_, r_ * 2, r_ * 2, fill=None,
                line=D2.WATERMARK, lw=1.1, shape=MSO_SHAPE.OVAL, deco=True)
    tb = sl.shapes.add_textbox(Inches(TX), Inches(0.24), Inches(11.0), Inches(0.44))
    tf = tb.text_frame
    tf.word_wrap = False
    tf.margin_left = 0; tf.margin_right = 0
    tf.margin_top = 0; tf.margin_bottom = 0
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    pp = tf.paragraphs[0]; pp.alignment = PP_ALIGN.LEFT
    r1 = pp.add_run(); r1.text = '成效指标体系-'
    D2.cnfont(r1, 20, True, LGRAY)
    r2 = pp.add_run(); r2.text = title
    D2.cnfont(r2, 20, True, INK)
    try:
        sl.shapes.add_picture(D2.LOGO, Inches(TX + TW - 1.30), Inches(0.26),
                              width=Inches(1.30), height=Inches(1.30 * 255 / 795))
    except Exception:
        pass
    D2.text(sl, TX + 0.02, 0.68, TW - 1.50, 0.24, subtitle, 11.5, True, RED_DEEP)
    D2.rect(sl, TX, 0.96, TW, 0.018, fill=RED)


def badge2(sl, x, y, cls, w=0.62, h=0.18, fs=6.2):
    own = cls in ('一类', '自主')
    D2.rect(sl, x, y, w, h, fill=PINK_MD if own else BG, line=None,
            shape=MSO_SHAPE.ROUNDED_RECTANGLE, adj=0.35)
    D2.text(sl, x, y + 0.010, w, h, '第一类' if own else '第二类', fs, True,
            RED_DEEP if own else GRAY, PP_ALIGN.CENTER)


def p2(sl):
    total = sum(len(d[3]) for d in DIMS)
    n1 = sum(1 for d in DIMS for (_, _, c) in d[3] if c == '自主')
    n2 = total - n1
    head(sl, '综合指标详细说明',
         '六个维度、18 项指标构成本项目验收与考核的唯一标尺，每一项均可量化、可追溯、可裁决')

    # ① 高层总结（最上层）
    sy, sh_ = 1.02, 0.58
    D2.rect(sl, TX, sy, TW, sh_, fill=PINK_LT, line=BORDER, lw=0.75)
    D2.rect(sl, TX, sy, 0.055, sh_, fill=RED)
    D2.text(sl, TX + 0.22, sy + 0.07, TW - 0.44, sh_ - 0.12,
            f'综合评价指标体系以六个维度归口 {total} 项指标，逐项明确指标内涵、核心量化目标与'
            '阶段性验收标准，是本项目验收与年度考核的唯一依据，不再另设标准。'
            f'其中 {n1} 项列为第一类·平台自主，平台建成且成效达成即予验收，无外部依赖；'
            f'{n2} 项列为第二类·依赖外部，成效取决于各部门供数与政策配套，未达成的报中心裁决。'
            '指标体系据此把责任边界前置到指标层面，使验收有据、争议有解、考核有尺。',
            8.5, False, INK, spacing=1.28)

    # ② 树状主体
    row_h, gap_g = 0.26, 0.10
    y = 1.70
    root_x, root_w = TX, 1.66
    dim_x, dim_w = TX + 1.92, 1.74
    item_x = dim_x + dim_w + 0.30
    item_w = TX + TW - item_x

    centers, yy = [], y
    for name, note, tint, items in DIMS:
        n = len(items)
        gh = n * row_h + (n - 1) * 0.02
        centers.append((yy, gh))
        yy += gh + gap_g
    body_bottom = centers[-1][0] + centers[-1][1]

    root_h = 1.52
    root_y = y + (body_bottom - y - root_h) / 2
    D2.rect(sl, root_x, root_y, root_w, root_h, fill=RED)
    D2.text(sl, root_x, root_y + 0.16, root_w, 0.28, '综合评价', 13, True, WHITE, PP_ALIGN.CENTER)
    D2.text(sl, root_x, root_y + 0.46, root_w, 0.28, '指标体系', 13, True, WHITE, PP_ALIGN.CENTER)
    D2.rect(sl, root_x + 0.30, root_y + 0.84, root_w - 0.60, 0.012, fill=PINK_DP)
    D2.text(sl, root_x, root_y + 0.94, root_w, 0.22, '6 个维度', 8.5, False,
            RGBColor(0xF3, 0xD6, 0xD8), PP_ALIGN.CENTER)
    D2.text(sl, root_x, root_y + 1.17, root_w, 0.24, f'{total} 项指标', 10, True,
            WHITE, PP_ALIGN.CENTER)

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


def build(out):
    prs = Presentation()
    prs.slide_width = Emu(int(D2.PW * 914400))
    prs.slide_height = Emu(int(D2.PH * 914400))
    p2(prs.slides.add_slide(prs.slide_layouts[6]))
    prs.save(out)


if __name__ == '__main__':
    build(sys.argv[1])
    print('  已写出 →', sys.argv[1])
