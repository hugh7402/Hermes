#!/opt/data/.venv/bin/python3
# -*- coding: utf-8 -*-
"""P5 分项指标三：运维（单页版）

按用户 2026-12-02 统一要求：顶部加副标题 + 高度总结段，三层结构
（副标题给判断 → 总结段讲逻辑 → 主体给证据），语言按厅级汇报口径。

主体保留两块：5 级服务保障时限递进色阶 + 2027/2028 两个年度持续成效目标。
运维期数值按用户指示原样呈现，未作口径调整。
"""
import sys

sys.path.insert(0, '/opt/data/scripts')

import build_kpi_deck2 as D2
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Emu, Inches

WHITE, RED, RED_DEEP, RED_MID = D2.WHITE, D2.RED, D2.RED_DEEP, D2.RED_MID
PINK_LT, PINK_MD, PINK_DP = D2.PINK_LT, D2.PINK_MD, D2.PINK_DP
BORDER, INK, GRAY, LGRAY = D2.BORDER, D2.INK, D2.GRAY, D2.LGRAY
TX, TW = D2.TX, D2.TW

GRADES = [
    ('故障响应', '≤30 分钟', '7×24 小时响应', D2.RGBColor(0xFD, 0xF5, 0xF5), LGRAY),
    ('轻微故障', '≤8 小时', '非关键功能运行缓慢或不稳定', D2.RGBColor(0xF8, 0xE4, 0xE4), GRAY),
    ('一般故障', '≤12 小时', '部分功能受限或运行缓慢', D2.RGBColor(0xF1, 0xCB, 0xCB), GRAY),
    ('严重故障', '≤72 小时', '系统无法正常工作或数据丢失', PINK_DP, WHITE),
    ('特别严重故障', '≤120 小时', '极大破坏，可能数据全失或系统瘫痪', RED_MID, WHITE),
]
YEARS = [
    ('2027 年底', '运维首年', '8 万类',
     '运维首年目标，作为运维期成效考核的基线值'),
    ('2028 年底', '运维第二年', '14 万类',
     '较运维首年提升：数据编目增加 6 万类，其余指标保持同等水平'),
]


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


def p5(sl):
    head(sl, '分项指标三：运维',
         '运维将一次性交付转化为持续运行能力，服务时限与年度目标共同构成运维期的刚性约束')

    # 顶部总结
    sy, sh_ = 1.02, 0.60
    D2.rect(sl, TX, sy, TW, sh_, fill=PINK_LT, line=BORDER, lw=0.75)
    D2.rect(sl, TX, sy, 0.055, sh_, fill=RED)
    D2.text(sl, TX + 0.22, sy + 0.07, TW - 0.44, sh_ - 0.12,
            '运维分项不随建设阶段变化，是系统上线之后的长效约束。它以 7×24 小时服务保障为底线，'
            '按故障等级分别设定响应与解决的分级时限，等级越高、容忍时长越紧；'
            '同时设定 2027 年底、2028 年底两个年度持续成效目标，'
            '把交付期的达标要求延伸为运维期的常态化水平。',
            8.5, False, INK, spacing=1.28)

    # ① 5 级服务保障时限
    y, h = 1.70, 1.50
    gw = (TW - 4 * 0.09) / 5
    for i, (nm, t, desc, fill, tcol) in enumerate(GRADES):
        x = TX + i * (gw + 0.09)
        D2.rect(sl, x, y, gw, h, fill=fill, line=BORDER if i < 3 else None, lw=0.7)
        D2.text(sl, x + 0.13, y + 0.13, gw - 0.26, 0.22, nm, 9.5, True, tcol)
        D2.text(sl, x + 0.13, y + 0.43, gw - 0.26, 0.46, t, 18, True,
                tcol if i >= 3 else RED_DEEP, spacing=1.0)
        D2.text(sl, x + 0.13, y + 0.99, gw - 0.26, 0.44, desc, 7.5, False, tcol)
        if i < 4:
            D2.text(sl, x + gw - 0.01, y + h / 2 - 0.12, 0.14, 0.24, '›', 12, True,
                     PINK_DP, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)

    # ② 两个年度持续成效目标
    y = 3.34
    ch = 7.10 - y
    cw = (TW - 0.18) / 2
    for i, (yr, tag, cnt, note) in enumerate(YEARS):
        x = TX + i * (cw + 0.18)
        D2.rect(sl, x, y, cw, ch, fill=WHITE, line=BORDER, lw=1.0)
        D2.rect(sl, x, y, 0.055, ch, fill=RED)
        D2.text(sl, x + 0.24, y + 0.16, cw - 0.48, 0.32, yr, 14, True, RED_DEEP)
        D2.text(sl, x + 0.24, y + 0.50, cw - 0.48, 0.20, tag, 8.5, False, LGRAY)
        D2.rect(sl, x + 0.24, y + 0.76, cw - 0.48, 0.010, fill=BORDER)
        ry = y + 0.90
        for lbl, val in [('数据编目', cnt), ('重点场景归集覆盖率', '100%'),
                         ('数据共享', '100%'), ('数据质量达标率', '≥90%'),
                         ('数据更新率', '≥99%')]:
            D2.text(sl, x + 0.24, ry, cw * 0.54, 0.30, lbl, 9, False, GRAY,
                    anchor=MSO_ANCHOR.MIDDLE)
            D2.text(sl, x + cw * 0.62, ry, cw * 0.32, 0.30, val, 10.5, True, INK,
                    anchor=MSO_ANCHOR.MIDDLE, align=PP_ALIGN.RIGHT)
            ry += 0.42
        D2.rect(sl, x + 0.24, ch + y - 0.52, cw - 0.48, 0.010, fill=BORDER)
        D2.text(sl, x + 0.24, ch + y - 0.44, cw - 0.48, 0.22, note, 8, False, LGRAY)


def build(out):
    prs = Presentation()
    prs.slide_width = Emu(int(D2.PW * 914400))
    prs.slide_height = Emu(int(D2.PH * 914400))
    p5(prs.slides.add_slide(prs.slide_layouts[6]))
    prs.save(out)


if __name__ == '__main__':
    build(sys.argv[1])
    print('  已写出 →', sys.argv[1])
