#!/opt/data/.venv/bin/python3
# -*- coding: utf-8 -*-
"""P8 风险与保障：两个风险与两类验收标准（加厚版）

按用户 2026-12-02 统一要求：
  · 顶部加副标题（一行、尽量短）+ 两条红色 ■ 文字总结（原文照录，不改措辞）；
  · 主体加厚：两个风险卡补「影响」与保障措施的三个动作；
    两类验收卡由 4 行扩到 5 行，增加「判定依据」「争议处理」。

口径出处：《成效综合评价指标体系1124》综合评价指标 sheet
  · 第一类·平台自主 10 项：平台建成且成效达成即验收，无外部依赖，一次性验收不分期
  · 第二类·依赖外部 8 项：平台侧初验即验；成效侧外部到位后考核，
    因外部条件不具备致成效未达成的报中心裁定是否予以验收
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
BORDER, INK, GRAY, LGRAY, BG = D2.BORDER, D2.INK, D2.GRAY, D2.LGRAY, D2.BG
TX, TW = D2.TX, D2.TW

RISKS = [
    ('风险一', '建设任务里没有指标评价机制',
     ['建设任务只约定建什么、建成什么标准',
      '缺少随建设过程滚动评价的机制',
      '差距往往到验收节点才暴露'],
     '成效是否达成，过程中无人评价、无人纠偏',
     '建立常态化指标评价机制',
     ['起点：开工即锁定指标体系与三阶段目标值',
      '跟踪：按里程碑节点滚动评价，差距早发现早纠偏',
      '运用：评价结果作为阶段验收与年度考核依据']),
    ('风险二', '部分指标成效依赖外部条件',
     ['8 项指标需外部单位供数、出台政策或协调部委',
      '平台建成不等于成效达成',
      '责任边界不清易导致验收争议'],
     '平台侧已尽责，成效仍可能因外部原因不达标',
     '建立两类验收标准',
     ['分类：按有无外部依赖划分第一类、第二类',
      '分开：平台侧功能建成即验，成效侧条件具备再评',
      '裁定：外部不到位致未达成的，报中心裁定']),
]

KINDS = [
    ('第一类 · 平台自主', '10 项', '功能建成即验收', PINK_LT, RED_MID, RED_DEEP,
     [('定义', '平台建成且成效达成，予以验收'),
      ('内涵', '功能建成即验收，无外部依赖'),
      ('验收方式', '一次性验收，不分期'),
      ('判定依据', '初设与招标文件要求的功能、对接、测试、安全测评全部完成'),
      ('包含', '标准规范 1 项、数据质量达标率 1 项、数据安全 4 项、性能要求 4 项')]),
    ('第二类 · 依赖外部', '8 项', '未达成报中心裁决', BG, LGRAY, GRAY,
     [('定义', '平台建成，但成效依赖外部条件'),
      ('内涵', '需外部单位供数、出台政策、协调部委'),
      ('验收方式', '平台侧初验即验，成效侧条件具备后考核'),
      ('争议处理', '因外部条件不具备致未达成的，报中心裁定是否予以验收'),
      ('包含', '数据汇聚 3 项、一数一源 1 项、共享开放 1 项、应用赋能 3 项')]),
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
    r1 = pp.add_run(); r1.text = '风险与保障-'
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


def p8(sl):
    head(sl, '两个风险与两类验收标准', '两个风险各有对策，责任边界提前划清')

    # 顶部文字总结：两条红色 ■（原文照录，未改写）
    D2.seg_para(sl, TX, 1.02, TW, 0.24,
                [('两个风险，各配一套保障机制', True, RED),
                 ('：一是建设任务里没有指标评价机制，二是部分指标成效依赖外部条件。', False, GRAY)])
    D2.seg_para(sl, TX, 1.32, TW, 0.24,
                [('两类验收标准正是对第二个风险的应对', True, RED),
                 ('，把责任边界提前划清，能自主兑现的不打折扣、需中心协调的提前说清。', False, GRAY)])

    # ① 两个风险 + 保障措施
    cw = (TW - 0.18) / 2
    y, ch = 1.62, 2.40
    for i, (tag, title, causes, impact, measure, acts) in enumerate(RISKS):
        x = TX + i * (cw + 0.18)
        D2.rect(sl, x, y, cw, ch, fill=WHITE, line=BORDER, lw=1.0)
        D2.rect(sl, x, y, 0.055, ch, fill=RED)
        D2.rect(sl, x + 0.22, y + 0.13, 0.64, 0.22, fill=PINK_MD,
                shape=MSO_SHAPE.ROUNDED_RECTANGLE, adj=0.35)
        D2.text(sl, x + 0.22, y + 0.145, 0.64, 0.20, tag, 8, True, RED_DEEP, PP_ALIGN.CENTER)
        D2.text(sl, x + 0.96, y + 0.11, cw - 1.18, 0.26, title, 11.5, True, INK)
        D2.rect(sl, x + 0.22, y + 0.46, cw - 0.44, 0.010, fill=BORDER)
        ry = y + 0.52
        for c_ in causes:
            D2.text(sl, x + 0.24, ry, cw - 0.48, 0.21, '· ' + c_, 8.5, False, GRAY)
            ry += 0.215
        # 影响
        D2.text(sl, x + 0.24, ry + 0.02, cw - 0.48, 0.21, '影响：' + impact, 8, True, RED_DEEP)
        # 保障措施块
        by = y + ch - 0.80
        D2.rect(sl, x + 0.22, by, cw - 0.44, 0.72, fill=PINK_LT)
        D2.rect(sl, x + 0.22, by, 0.032, 0.72, fill=RED_MID)
        D2.text(sl, x + 0.38, by + 0.05, cw - 0.72, 0.19, '保障措施：' + measure, 8, True, RED_DEEP)
        ay = by + 0.26
        for a in acts:
            D2.text(sl, x + 0.38, ay, cw - 0.72, 0.14, a, 7.8, False, INK)
            ay += 0.152

    # ② 两类验收标准
    D2.text(sl, TX, 4.10, 9.0, 0.20, '↓ 风险二的应对：两类验收标准详细说明', 9.5, True, RED_DEEP)
    y = 4.34
    ch = 7.10 - y
    for i, (name, cnt, tagline, fill, accent, tcol, rows_) in enumerate(KINDS):
        x = TX + i * (cw + 0.18)
        D2.rect(sl, x, y, cw, ch, fill=WHITE, line=accent, lw=1.25)
        D2.rect(sl, x, y, cw, 0.56, fill=fill)
        D2.text(sl, x + 0.22, y + 0.07, cw - 1.40, 0.24, name, 11, True, tcol)
        D2.text(sl, x + 0.22, y + 0.30, cw - 1.40, 0.20, tagline, 8, False, GRAY)
        D2.text(sl, x + cw - 1.36, y + 0.06, 1.16, 0.42, cnt, 16, True, tcol,
                PP_ALIGN.RIGHT, MSO_ANCHOR.MIDDLE)
        pitch = (ch - 0.66 - 0.08) / len(rows_)
        ry = y + 0.64
        for k, (lbl, val) in enumerate(rows_):
            if lbl in ('包含', '争议处理'):
                D2.rect(sl, x + 0.14, ry - 0.02, cw - 0.28, pitch - 0.03, fill=PINK_LT)
            D2.text(sl, x + 0.22, ry, 0.94, 0.20, lbl, 8, True, LGRAY)
            vh = max(0.20, D2.need_h(val, cw - 1.38, 8.4))
            D2.text(sl, x + 1.16, ry, cw - 1.38, vh, val, 8.4, False, INK, spacing=1.16)
            ry += pitch


def build(out):
    prs = Presentation()
    prs.slide_width = Emu(int(D2.PW * 914400))
    prs.slide_height = Emu(int(D2.PH * 914400))
    p8(prs.slides.add_slide(prs.slide_layouts[6]))
    prs.save(out)


if __name__ == '__main__':
    build(sys.argv[1])
    print('  已写出 →', sys.argv[1])
