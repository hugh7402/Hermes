#!/opt/data/.venv/bin/python3
# -*- coding: utf-8 -*-
"""数据资源成效详细指标 —— 01 数据编目 下钻页

按用户草图（6 个维度 / 12 个指标）补全：草图右侧只写了两条示例，
此处按源表《目标成效详细指标-数据运营》"2027年5月（终验）底阶段成效目标"
逐条取全 12 条，并补上验收类别、需协同条件与验证口径。

版式：主标题 → 副标题 → 红线 → 顶部总结 → 6 行对照（维度｜类别｜需协同｜指标①②）→ 收口
不使用原生表格。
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

# 维度 / 验收类别 / 需协同条件 / 该维度下 2 条终验指标（原文照录）
ROWS = [
    ('国家数据', '第一类 · 平台自主', '国家目录治理试点部门',
     '同步国办变化，国家数据直达专区的目录实现100%级联对接',
     '按照国办要求实现国家试点部门目录治理率100%'),
    ('部门数据', '第一类 · 平台自主', '出台全省考核办法，定期考核晾晒',
     '数据编目量≥8000类',
     '目录质量符合目录质检规则，达成率≥80%'),
    ('市（州）数据', '第一类 · 平台自主', '出台全省考核办法，定期考核晾晒',
     '市州的目录实现100%级联（标准接口级联、线下填报导入）',
     '目录质量符合目录质检规则，达成率≥70%'),
    ('基础库数据', '第一类 · 平台自主', '协调数源单位编目',
     '基础库数据编目率达到100%',
     '基础库目录质量符合目录质检规则，达成率≥100%'),
    ('主题库数据', '第一类 · 平台自主', '协调数源单位编目',
     '主题库数据编目率达到100%',
     '主题库目录质量符合目录质检规则，达成率≥80%'),
    ('专题库数据', '第一类 · 平台自主', '协调数源单位编目',
     '专题库数据编目率达到100%',
     '专题库目录质量符合目录质检规则，达成率≥80%'),
]

COL = [('6 个维度', 2.30), ('验收类别', 1.30), ('需协同条件', 1.95),
       ('指标①', 3.27), ('指标②', 3.27)]


def head(sl, title, subtitle):
    for r_ in (1.45, 1.05, 0.68):
        D2.rect(sl, 12.05 - r_, 7.32 - r_, r_ * 2, r_ * 2, fill=None,
                line=D2.WATERMARK, lw=1.1, shape=MSO_SHAPE.OVAL, deco=True)
    tb = sl.shapes.add_textbox(Inches(TX), Inches(0.24), Inches(11.4), Inches(0.44))
    tf = tb.text_frame
    tf.word_wrap = False
    tf.margin_left = 0; tf.margin_right = 0
    tf.margin_top = 0; tf.margin_bottom = 0
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    pp = tf.paragraphs[0]; pp.alignment = PP_ALIGN.LEFT
    r1 = pp.add_run(); r1.text = '数据资源成效详细指标'
    D2.cnfont(r1, 20, True, INK)
    try:
        sl.shapes.add_picture(D2.LOGO, Inches(TX + TW - 1.30), Inches(0.26),
                              width=Inches(1.30), height=Inches(1.30 * 255 / 795))
    except Exception:
        pass
    D2.text(sl, TX + 0.02, 0.68, TW - 1.50, 0.24, subtitle, 11.5, True, RED_DEEP)
    D2.rect(sl, TX, 0.96, TW, 0.010, fill=D2.RGBColor(0xD1, 0xD1, 0xD1))


def build(out):
    prs = Presentation()
    prs.slide_width = Emu(int(D2.PW * 914400))
    prs.slide_height = Emu(int(D2.PH * 914400))
    sl = prs.slides.add_slide(prs.slide_layouts[6])

    head(sl, '数据资源成效详细指标',
         '01 数据编目 · 建立全省统一的数据资源目录，形成数据资源“一本账”')

    # 顶部文字总结
    sy, sh_ = 1.00, 0.50
    D2.lead(sl, TX + 0.02, sy, TW - 0.04, sh_, [
        ('数据编目以 ', False), ('6 个维度、12 条终验指标', True), ('组织实施，覆盖', False),
        ('国家、部门、市（州）', True), ('及', False),
        ('基础库、主题库、专题库', True), ('六类来源。每个维度均设', False),
        ('编目率', True), ('与', False), ('目录质量达成率', True),
        ('两项指标，既有总量口径、也有质量口径，全部属', False),
        ('第一类·平台自主', True), ('。', False),
    ])

    # 表头
    hy = 1.60
    D2.rect(sl, TX, hy, TW, 0.30, fill=PINK_MD)
    cx = TX
    for i, (lab, w) in enumerate(COL):
        D2.text(sl, cx + 0.12, hy, w - 0.16, 0.30, lab, 8.5, True, RED_DEEP,
                anchor=MSO_ANCHOR.MIDDLE)
        cx += w

    # 6 行对照（文字按内容高度算出居中位置，避免不同渲染器垂直居中行为不一致）
    ry = hy + 0.30
    rh = (6.10 - ry) / len(ROWS)
    for i, (dim, cat, coop, k1, k2) in enumerate(ROWS):
        if i % 2 == 1:
            D2.rect(sl, TX, ry, TW, rh, fill=RGBColor(0xFC, 0xFA, 0xFA))
        D2.rect(sl, TX, ry, TW, 0.008, fill=BORDER)
        cx = TX
        # 维度
        D2.text(sl, cx + 0.12, ry + (rh - 0.24) / 2, COL[0][1] - 0.16, 0.24, dim,
                9.5, True, INK)
        cx += COL[0][1]
        # 验收类别
        D2.text(sl, cx + 0.10, ry + (rh - 0.20) / 2, COL[1][1] - 0.14, 0.20, cat,
                7.5, True, RED)
        cx += COL[1][1]
        # 需协同条件
        D2.text(sl, cx + 0.10, ry + (rh - 0.22) / 2, COL[2][1] - 0.16, 0.22, coop,
                7.5, False, GRAY, spacing=1.14)
        cx += COL[2][1]
        # 两条指标
        for k, txt in enumerate((k1, k2)):
            n = i * 2 + k + 1
            D2.rect(sl, cx + 0.12, ry + rh / 2 - 0.082, 0.165, 0.165, fill=RED,
                    shape=MSO_SHAPE.OVAL)
            D2.text(sl, cx + 0.12, ry + rh / 2 - 0.082, 0.165, 0.165, f'{n}', 6.5, True,
                    WHITE, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
            th = D2.need_h(txt, COL[3][1] - 0.42, 7.5)
            D2.text(sl, cx + 0.34, ry + (rh - th) / 2, COL[3][1] - 0.42, th, txt,
                    7.5, False, INK, spacing=1.16)
            cx += COL[3][1]
        ry += rh

    # 收口
    by = 6.18
    bh = 7.10 - by
    D2.rect(sl, TX, by, TW, bh, fill=PINK_LT, line=BORDER, lw=0.75)
    D2.text(sl, TX + 0.22, by + 0.08, 1.95, bh - 0.16, '口径要点', 8.5, True, RED_DEEP,
            anchor=MSO_ANCHOR.MIDDLE)
    D2.lead(sl, TX + 0.22, by + 0.04, TW - 0.44, bh - 0.08, [
        ('数据编目量 ', False), ('≥8000 类', True), (' 是全项目编目的总量口径；三类库编目率均要求 ', False),
        ('100%', True), ('。目录质量达成率按数据类型分级：', False),
        ('市（州）数据 ≥70%', True), ('，', False),
        ('部门数据、主题库与专题库 ≥80%', True), ('，', False),
        ('基础库 ≥100%', True), ('。', False),
    ], fs=10.5)

    prs.save(out)


if __name__ == '__main__':
    build(sys.argv[1])
    print('  已写出 →', sys.argv[1])
