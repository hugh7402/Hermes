#!/opt/data/.venv/bin/python3
# -*- coding: utf-8 -*-
"""“1+3+3”成效指标体系 —— 单页美化版

原文一字不动（逐字取自用户提供的页面截图，经分区放大核对）：
  顶部两条导语 / 左侧两段说明 / 主标题 / 1、3、3 三块大字与小字 / 6 张卡片 / 三重对照通栏

版式：页头三层（标题→副标题→红线→浅粉总结段）
     主体四段：1 张通栏大卡 → 3 项详细指标 3 卡 → 3 个评价阶段 3 卡（带时间轴）→ 三重对照通栏
不使用原生表格。补入的数字均来自源表（三阶段终验列 119/144/173、53/57/60、5 档时限、8 万/14 万类），
已在卡内以浅灰小字与原文分行，可一眼区分。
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
WATERMARK = D2.WATERMARK
TX, TW = D2.TX, D2.TW

CHAPTER = '成效指标体系'
TITLE = '“1+3+3”总体框架'
SUBTITLE = '以成效指标为总标尺，验收与考核同用一套口径'
SUMMARY = ('三层结构逐级收敛：1 个综合评价体系管总，六个维度 18 项指标定标准；3 项详细指标管细，平台 56 个系统、数据资源 60 项任务、运维 5 项时限；3 个评价阶段管节奏，从 12 月底主体建成到 5 月底终验层层递进。三者共用一套口径，验收与考核不分家。')

ONE_T = '1 个综合评价指标体系'
ONE_D = ('覆盖标准规范、数据汇聚、数据治理、应用赋能、数据安全、性能要求六个维度共 18 项指标，'
         '逐项明确指标内涵、核心量化目标与阶段性验收标准，是项目综合验收与考核标准。')

# 3 项详细指标：key=原文要点，body=原文，note=源表补充数字
DETAIL = [
    ('平台建设', '56 个系统建设指标',
     '按“完成初设、招标文件要求的所有功能的开发、对接、测试及安全测评，具备上线运行条件”验收，'
     '同时满足平台对应的数据资源建设成效指标达成',
     '56 项对应三阶段节点：2026 年底主体平台建成、2027 年 2 月底全部建成并初验、2027 年 5 月底终验'),
    ('数据资源', '16 条主线 · 60 项任务',
     '设定三阶段成效目标值，任务目标值覆盖由 53 项扩至 57 项，最终 60 项全覆盖；终验阶段每条主线均设可核算的量化目标',
     '终验阶段成效目标共 173 条，三阶段由 119 条递进至 144 条、173 条'),
    ('运维', '5 项服务保障时限 · 2 个年度持续成效目标',
     '故障响应不超过 30 分钟，轻微、一般、严重、特别严重故障解决时限分别不超过 8、12、72、120 小时',
     '2027 年底数据编目量 8 万类、2028 年底 14 万类，其余指标保持同等水平'),
]

# 3 个评价阶段：原文
STAGES = [
    ('2026 年', '12 月底', '主体平台建成，53 项数据资源建设任务达到目标值', '119 条'),
    ('2027 年', '2 月底', '全部平台建成，完成系统初验，57 项任务达标', '144 条'),
    ('2027 年', '5 月底', '完成系统终验，60 项任务全覆盖', '173 条'),
]

BASIS_LAB = '验收基准'
BASIS = ('以“成效指标+初步设计文件+招标文件要求”三重对照为验收基准，对所有建设内容进行评价和验收，'
         '一套指标体系贯通验收与考核两端，做到统一标准、统一口径。')

GAP = 0.16
CW3 = (TW - 2 * GAP) / 3          # 三卡等宽


def head(sl):
    for r_ in (1.45, 1.05, 0.68):
        D2.rect(sl, 12.05 - r_, 7.32 - r_, r_ * 2, r_ * 2, fill=None,
                line=WATERMARK, lw=1.1, shape=MSO_SHAPE.OVAL, deco=True)
    tb = sl.shapes.add_textbox(Inches(TX), Inches(0.24), Inches(11.6), Inches(0.44))
    tf = tb.text_frame
    tf.word_wrap = False
    tf.margin_left = 0; tf.margin_right = 0
    tf.margin_top = 0; tf.margin_bottom = 0
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]; p.alignment = PP_ALIGN.LEFT
    r1 = p.add_run(); r1.text = CHAPTER + '-'
    D2.cnfont(r1, 20, True, LGRAY)
    r2 = p.add_run(); r2.text = TITLE
    D2.cnfont(r2, 20, True, INK)
    try:
        sl.shapes.add_picture(D2.LOGO, Inches(TX + TW - 1.30), Inches(0.26),
                              width=Inches(1.30), height=Inches(1.30 * 255 / 795))
    except Exception:
        pass
    D2.text(sl, TX + 0.02, 0.68, TW - 1.50, 0.24, SUBTITLE, 11.5, True, RED_DEEP)
    D2.rect(sl, TX, 0.96, TW, 0.018, fill=RED)


def section_label(sl, y, h, label, line_right=True):
    """小标签：红色方块 ＋ 标题 ＋ 右侧发丝线"""
    D2.rect(sl, TX, y + h / 2 - 0.055, 0.11, 0.11, fill=RED)
    D2.text(sl, TX + 0.20, y, 3.4, h, label, 10, True, RED_DEEP)
    if line_right:
        lx = TX + 2.42
        D2.rect(sl, lx, y + h / 2 - 0.005, TW - (lx - TX), 0.010, fill=BORDER)


def build(out, ret=False):
    prs = Presentation()
    prs.slide_width = Emu(int(D2.PW * 914400))
    prs.slide_height = Emu(int(D2.PH * 914400))
    sl = prs.slides.add_slide(prs.slide_layouts[6])

    head(sl)

    # ── 顶部总结段
    sy, sh_ = 1.02, 0.46
    D2.rect(sl, TX, sy, TW, sh_, fill=PINK_LT, line=BORDER, lw=0.75)
    D2.rect(sl, TX, sy, 0.055, sh_, fill=RED)
    D2.text(sl, TX + 0.22, sy + 0.04, TW - 0.44, sh_ - 0.08, SUMMARY, 8.5, False, INK,
            anchor=MSO_ANCHOR.MIDDLE, spacing=1.26)

    # ── ① 1 个综合评价指标体系（通栏大卡）
    y1, h1 = 1.56, 1.02
    D2.rect(sl, TX, y1, TW, h1, fill=PINK_LT, line=BORDER, lw=0.75)
    D2.rect(sl, TX, y1, 1.22, h1, fill=RED)
    D2.text(sl, TX, y1, 1.22, h1, '1', 42, True, WHITE, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
    D2.text(sl, TX + 1.38, y1 + 0.12, TW - 1.55, 0.30, ONE_T, 14, True, RED_DEEP)
    D2.text(sl, TX + 1.38, y1 + 0.50, TW - 1.55, 0.44, ONE_D, 8.6, False, INK, spacing=1.26)

    # ── ② 3 项详细指标
    ly2 = 2.68
    section_label(sl, ly2, 0.24, '3 项详细指标')
    y2, h2 = 2.92, 1.56
    for i, (name, key, body, note) in enumerate(DETAIL):
        x = TX + i * (CW3 + GAP)
        D2.rect(sl, x, y2, CW3, h2, fill=WHITE, line=BORDER, lw=0.9)
        D2.rect(sl, x, y2, CW3, 0.038, fill=RED)
        D2.text(sl, x + 0.15, y2 + 0.12, CW3 - 0.30, 0.26, name, 12, True, RED_DEEP)
        D2.text(sl, x + 0.15, y2 + 0.42, CW3 - 0.30, 0.22, key, 8.6, True, RED)
        D2.rect(sl, x + 0.15, y2 + 0.70, CW3 - 0.30, 0.008, fill=BORDER)
        D2.text(sl, x + 0.15, y2 + 0.76, CW3 - 0.30, 0.50, body, 7.8, False, INK, spacing=1.22)
        D2.text(sl, x + 0.15, y2 + 1.24, CW3 - 0.30, 0.26, note, 6.9, False, GRAY, spacing=1.18)

    # ── ③ 3 个评价阶段（带时间轴）
    ly3 = 4.56
    section_label(sl, ly3, 0.24, '3 个评价阶段', line_right=False)
    # 轴线与节点：轴线只连接首末节点，三个节点都落在线上
    cx_l = TX + CW3 / 2
    cx_r = TX + 2 * (CW3 + GAP) + CW3 / 2
    D2.rect(sl, cx_l, ly3 + 0.115, cx_r - cx_l, 0.012, fill=BORDER)
    y3, h3 = 4.82, 1.18
    for i in range(3):
        cx = TX + i * (CW3 + GAP) + CW3 / 2
        D2.rect(sl, cx - 0.075, ly3 + 0.055, 0.15, 0.15, fill=RED, shape=MSO_SHAPE.OVAL)
    for i, (yr, mo, desc, kpi) in enumerate(STAGES):
        x = TX + i * (CW3 + GAP)
        D2.rect(sl, x, y3, CW3, h3, fill=WHITE, line=BORDER, lw=0.9)
        if i == 2:
            D2.rect(sl, x + CW3 - 0.74, y3 + 0.10, 0.60, 0.22, fill=RED,
                    shape=MSO_SHAPE.ROUNDED_RECTANGLE, adj=0.3)
            D2.text(sl, x + CW3 - 0.74, y3 + 0.10, 0.60, 0.22, '终验', 7.5, True,
                    WHITE, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
        D2.text(sl, x + 0.15, y3 + 0.10, CW3 - 0.30, 0.22, yr, 10, True, GRAY)
        D2.text(sl, x + 0.15, y3 + 0.32, CW3 - 0.30, 0.34, mo, 17, True, RED_DEEP)
        D2.rect(sl, x + 0.15, y3 + 0.70, CW3 - 0.30, 0.008, fill=BORDER)
        D2.text(sl, x + 0.15, y3 + 0.76, CW3 - 0.30, 0.22, desc, 7.8, False, INK, spacing=1.20)
        D2.text(sl, x + 0.15, y3 + 1.00, CW3 - 0.30, 0.18, '终验口径指标 ' + kpi, 7.4, True, RED)

    # ── ④ 三重对照通栏
    by, bh = 6.10, 0.84
    D2.rect(sl, TX, by, TW, bh, fill=PINK_LT, line=BORDER, lw=0.75)
    D2.rect(sl, TX, by, 0.055, bh, fill=RED_DEEP)
    D2.text(sl, TX + 0.24, by + 0.06, 1.36, bh - 0.12, BASIS_LAB, 9.5, True, RED_DEEP,
            anchor=MSO_ANCHOR.MIDDLE)
    D2.text(sl, TX + 1.62, by + 0.06, TW - 1.84, bh - 0.12, BASIS, 8.6, False, INK,
            anchor=MSO_ANCHOR.MIDDLE, spacing=1.28)

    prs.save(out)
    return len(SUMMARY)


if __name__ == '__main__':
    n = build(sys.argv[1])
    print('  已写出 →', sys.argv[1], '｜总结段', n, '字符')
