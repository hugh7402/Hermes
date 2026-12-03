#!/opt/data/.venv/bin/python3
# -*- coding: utf-8 -*-
"""P5 分项指标三：运维（加厚版）

按用户 2026-12-02 意见：结构不变（5 级服务保障时限 + 2 个年度目标卡），
主体加厚——字号放大、每张卡补说明文字，顶部总结段写实。

版式：
  · 副标题（判断）→ 顶部总结段（逻辑＋关键数字）→ 主体（证据）
  · 色阶条：故障等级 / 响应或解决类型 / 时限大字 / 情形描述 / 考核要点
  · 年度卡：年代 + 定位 + 五项指标（3 列：指标 / 目标值 / 口径说明）
"""
import sys

sys.path.insert(0, '/opt/data/scripts')

import build_kpi_deck2 as D2
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Emu, Inches

WHITE, RED, RED_DEEP, RED_MID = D2.WHITE, D2.RED, D2.RED_DEEP, D2.RED_MID
PINK_LT, PINK_MD, PINK_DP = D2.PINK_LT, D2.PINK_MD, D2.PINK_DP
BORDER, INK, GRAY, LGRAY = D2.BORDER, D2.INK, D2.GRAY, D2.LGRAY
TX, TW = D2.TX, D2.TW

# 名称 / 类型 / 时限 / 情形 / 考核要点
GRADES = [
    ('故障响应', '响应时限', '≤30 分钟', '7×24 小时值守，接报即启动响应',
     '按报障到受理计时', RGBColor(0xFD, 0xF5, 0xF5), LGRAY, RED_DEEP),
    ('轻微故障', '解决时限', '≤8 小时', '非关键功能运行缓慢或不稳定',
     '影响面小，限时修复', RGBColor(0xF8, 0xE4, 0xE4), GRAY, RED_DEEP),
    ('一般故障', '解决时限', '≤12 小时', '部分功能受限或运行缓慢',
     '影响部分业务，限时修复', RGBColor(0xF1, 0xCB, 0xCB), GRAY, RED_DEEP),
    ('严重故障', '解决时限', '≤72 小时', '系统无法正常工作或数据丢失',
     '需紧急处置并留痕', PINK_DP, WHITE, WHITE),
    ('特别严重故障', '解决时限', '≤120 小时', '造成极大破坏，可能数据全失或系统瘫痪',
     '启动应急预案，全程报告', RED_MID, WHITE, WHITE),
]

YEARS = [
    ('2027 年 底', '运维首年 · 考核基线',
     [('数据编目', '8 万类', '在建设期 8000 类基础上大幅扩容'),
      ('重点场景归集覆盖率', '100%', '重点场景所需数据全部归集到位'),
      ('数据共享', '100%', '共享需求应通尽通'),
      ('数据质量达标率', '≥90%', '按六性评级口径核算'),
      ('数据更新率', '≥99%', '按约定频次更新，更新不及时计入扣分')]),
    ('2028 年 底', '运维第二年 · 持续提升',
     [('数据编目', '14 万类', '较首年增加 6 万类'),
      ('重点场景归集覆盖率', '100%', '保持满覆盖'),
      ('数据共享', '100%', '保持满覆盖'),
      ('数据质量达标率', '≥90%', '保持同等水平'),
      ('数据更新率', '≥99%', '保持同等水平')]),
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
         '运维把一次性交付转化为持续服务能力，服务时限与年度目标共同构成运维期的刚性约束')

    # 顶部总结
    sy, sh_ = 1.02, 0.76
    D2.rect(sl, TX, sy, TW, sh_, fill=PINK_LT, line=BORDER, lw=0.75)
    D2.rect(sl, TX, sy, 0.055, sh_, fill=RED)
    D2.text(sl, TX + 0.22, sy + 0.08, TW - 0.44, sh_ - 0.14,
            '运维分项不随建设阶段变化，是系统上线之后的长效约束，也是把一次性建设成果转化为持续'
            '服务能力的关键环节。它以 7×24 小时服务保障为底线，设定统一的响应时限，'
            '并按故障等级细分解决时限；等级越高、影响面越大，处置时间窗口相应延长，'
            '同时按等级提高资源调度层级、处置流程规范与留痕要求；120 小时为最长处置窗口。'
            '同时设定 2027 年底、'
            '2028 年底两个年度持续成效目标，'
            '数据编目由 8 万类提升至 14 万类，重点场景归集覆盖率与数据共享保持 100%，'
            '数据质量达标率不低于 90%、数据更新率不低于 99%，把交付期的达标要求延伸为运维期的'
            '常态化水平。',
            8.5, False, INK, spacing=1.28)

    # ① 5 级服务保障时限
    y, h = 1.88, 2.06
    gw = (TW - 4 * 0.09) / 5
    for i, (nm, kind, t, desc, note, fill, tcol, dcol) in enumerate(GRADES):
        x = TX + i * (gw + 0.09)
        D2.rect(sl, x, y, gw, h, fill=fill, line=BORDER if i < 3 else None, lw=0.7)
        # 卡头：等级 + 类型
        D2.text(sl, x + 0.13, y + 0.11, gw - 0.26, 0.24, nm, 10.5, True, tcol)
        D2.text(sl, x + 0.13, y + 0.36, gw - 0.26, 0.20, kind, 7.5, False,
                tcol if i >= 3 else GRAY)
        # 时限大字（按宽度自动选字号，「≤120 小时」不会被拆成两行）
        inner = gw - 0.26
        tfs = 22
        for cand in (22, 21, 20, 19, 18, 17, 16):
            if len(t) * cand / 72 <= inner:
                tfs = cand
                break
        D2.text(sl, x + 0.13, y + 0.60, inner, 0.48, t, tfs, True,
                tcol if i >= 3 else RED_DEEP, spacing=1.0)
        D2.rect(sl, x + 0.13, y + 1.16, gw - 0.26, 0.010,
                fill=WHITE if i >= 3 else BORDER)
        # 情形
        D2.text(sl, x + 0.13, y + 1.24, gw - 0.26, 0.40, desc, 8, False, dcol,
                spacing=1.20)
        # 考核要点
        D2.text(sl, x + 0.13, y + 1.70, gw - 0.26, 0.28, note, 7.2, False,
                tcol if i >= 3 else LGRAY, spacing=1.14)
        if i < 4:
            D2.text(sl, x + gw - 0.01, y + h / 2 - 0.12, 0.14, 0.24, '›', 12, True,
                     PINK_DP, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)

    # ② 两个年度持续成效目标
    y = 4.04
    ch = 7.10 - y
    cw = (TW - 0.18) / 2
    for i, (yr, tag, rows_) in enumerate(YEARS):
        x = TX + i * (cw + 0.18)
        D2.rect(sl, x, y, cw, ch, fill=WHITE, line=BORDER, lw=1.0)
        D2.rect(sl, x, y, 0.055, ch, fill=RED)
        D2.text(sl, x + 0.24, y + 0.13, 1.70, 0.30, yr, 14, True, RED_DEEP)
        D2.text(sl, x + 1.96, y + 0.19, cw - 2.20, 0.22, tag, 9, False, LGRAY)
        D2.rect(sl, x + 0.24, y + 0.50, cw - 0.48, 0.010, fill=BORDER)
        D2.text(sl, x + 0.24, y + 0.55, 1.72, 0.20, '成效指标', 7.5, True, LGRAY)
        D2.text(sl, x + 2.00, y + 0.55, 1.00, 0.20, '目标值', 7.5, True, LGRAY,
                PP_ALIGN.RIGHT)
        D2.text(sl, x + 3.14, y + 0.55, cw - 3.38, 0.20, '口径说明', 7.5, True, LGRAY)
        ry = y + 0.78
        for k, (lbl, val, note) in enumerate(rows_):
            if k > 0:
                D2.rect(sl, x + 0.24, ry - 0.03, cw - 0.48, 0.008, fill=RGBColor(0xF2, 0xF2, 0xF2))
            D2.text(sl, x + 0.24, ry, 1.72, 0.26, lbl, 9.5, False, GRAY,
                    anchor=MSO_ANCHOR.MIDDLE)
            D2.text(sl, x + 2.00, ry, 1.00, 0.26, val, 13, True, INK,
                    anchor=MSO_ANCHOR.MIDDLE, align=PP_ALIGN.RIGHT)
            D2.text(sl, x + 3.14, ry, cw - 3.38, 0.26, note, 8, False, LGRAY,
                    anchor=MSO_ANCHOR.MIDDLE)
            ry += 0.42


def build(out):
    prs = Presentation()
    prs.slide_width = Emu(int(D2.PW * 914400))
    prs.slide_height = Emu(int(D2.PH * 914400))
    p5(prs.slides.add_slide(prs.slide_layouts[6]))
    prs.save(out)


if __name__ == '__main__':
    build(sys.argv[1])
    print('  已写出 →', sys.argv[1])
