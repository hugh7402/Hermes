#!/opt/data/.venv/bin/python3
# -*- coding: utf-8 -*-
"""数据资源成效详细指标 —— 16 条主线 4×4 卡片版

按用户 2026-12-02 要求：16 条主线排成 4×4 共 16 张卡片，每张卡片三层：
    上层  主线名称（含序号）
    中层  该主线的简单描述
    下层  几项任务 + 任务名称（逐项照抄，不改写）

项数不写死，由任务名清单长度自动算；16 条合计 60 项。
页面结构沿用汇报基线：主标题 → 副标题 → 红色通栏细线 → 顶部文字总结 → 主体。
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

# 主线名称 / 简单描述 / 任务名称（逐项照抄原表，顺序不变）
MAIN = [
    ('数据编目', '建立全省统一的数据资源目录，摸清数据家底',
     ['国家数据', '部门数据', '市（州）数据', '基础库数据', '主题库数据', '专题库数据']),
    ('数据归集', '打通多源汇聚通道，把部门数据收上来',
     ['国家数据、外省市数据', '部门数据', '市州数据', '社会数据',
      '互联网数据（抓取数据并入仓）']),
    ('基础库', '建成五大基础库，形成核心数据资产',
     ['空间地理基础库', '信用基础库', '自然人基础库', '法人基础库',
      '电子证照库', '基础库协同指标']),
    ('主题库', '围绕重点领域建库，支撑跨部门业务协同',
     ['数字经济主题库', '一人一档主题库', '一企一档主题库', '实有地址主题库',
      '川渝协同主题库']),
    ('专题库', '面向特定场景建库，支撑分析与监测',
     ['天府报表通专题库', '天府交易专题库', '产业优势企业评估模型',
      '园区建圈强链监测模型']),
    ('一数一源一标准', '统一数据元标准，明确唯一数据来源',
     ['数据元标准制定与发布', '数据规则质检']),
    ('数据质量', '逐库核验六性，保障数据可用可信',
     ['空间地理基础库', '信用基础库', '自然人基础库', '法人基础库', '电子证照库',
      '数字经济主题库', '一人一档主题库', '一企一档主题库', '实有地址主题库',
      '川渝协同主题库', '天府交易专题库', '天府报表通专题库']),
    ('数据共享', '打通部门与市州，实现按需共享',
     ['省级部门应用服务', '市州应用服务']),
    ('数据回流', '承接国家数据，并向市州回流供给',
     ['国家回流', '市（州）回流库']),
    ('数据开放', '推动公共数据有序开放，释放数据价值',
     ['开放库']),
    ('数据供需', '建立需求对接机制，按需精准供数',
     ['数据供需']),
    ('公共数据（要素市场化）', '推进登记与授权运营，释放要素价值',
     ['授权运营库', '公共数据授权运营管理', '数据资源调查（运营实施服务部分）']),
    ('安全保障', '全过程安全防护、监管与商密改造',
     ['安全服务', '第三方安全监管', '商密改造']),
    ('重点应用场景', '落地跨区域跨领域场景，检验数据成效',
     ['地理空间应用服务（数据融合、地图服务部分）', '川渝应用服务',
      '商贸流通应用服务', '天府地址码应用服务', '人房要素协同应用服务', '决策支撑']),
    ('高效办成一件事', '支撑一件事办理，确保供数到位',
     ['政务服务应用服务']),
    ('标准规范', '覆盖数据全生命周期的标准规范体系',
     ['标准规范体系']),
]

# 指标条数：源表《目标成效详细指标-数据运营》「2027年5月（终验）底阶段成效目标」列逐条统计
KPI = {
    '数据编目': 12, '数据归集': 6, '基础库': 25, '主题库': 16, '专题库': 13,
    '一数一源一标准': 3, '数据质量': 36, '数据共享': 10, '数据回流': 3,
    '数据开放': 4, '数据供需': 1, '公共数据（要素市场化）': 9, '安全保障': 12,
    '重点应用场景': 14, '高效办成一件事': 8, '标准规范': 1,
}

NAMES_FS = (7.0, 6.8, 6.6, 6.4, 6.2, 6.0, 5.8)
FSLOG = []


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
         '16 条主线、60 项任务构成数据资源完整任务体系，逐条可核、逐项可验')

    # 总起点睛段：14pt 加粗 + 关键词深红，纯白底无色块
    sy, sh_ = 1.00, 0.50
    D2.lead(sl, TX + 0.02, sy, TW - 0.04, sh_, [
        ('数据资源建设以 ', False), ('16 条主线、60 项任务', True), ('组织实施：', False),
        ('编目与归集', True), ('解决来源，', False),
        ('基础库、主题库、专题库', True), ('沉淀资产，', False),
        ('一数一源与质量', True), ('保障可信，', False),
        ('共享、回流、开放、供需', True), ('推动流通，', False),
        ('场景与一件事', True), ('实现价值，', False),
        ('安全与标准', True), ('全程支撑。', False),
    ])

    # 4×4 卡片矩阵
    GAP_X, GAP_Y = 0.12, 0.15
    cw = (TW - 3 * GAP_X) / 4
    top = 1.56
    ch = (7.12 - top - 3 * GAP_Y) / 4
    TOTAL = sum(len(m[2]) for m in MAIN)

    for i, (name, desc, items) in enumerate(MAIN):
        r, c = divmod(i, 4)
        x = TX + c * (cw + GAP_X)
        y = top + r * (ch + GAP_Y)

        D2.rect(sl, x, y, cw, ch, fill=WHITE, line=BORDER, lw=0.5)
        # ── 上层：主线名称 ──
        D2.rect(sl, x, y, cw, 0.30, fill=[PINK_LT, PINK_MD, PINK_LT][i % 3])
        D2.text(sl, x + 0.10, y + 0.045, 0.32, 0.24, f'{i + 1:02d}', 8, True,
                RED_MID, spacing=1.0, anchor=MSO_ANCHOR.MIDDLE)
        D2.text(sl, x + 0.42, y + 0.045, cw - 1.28, 0.24, name, 9.2, True, RED_DEEP,
                spacing=1.0, anchor=MSO_ANCHOR.MIDDLE)
        D2.rect(sl, x, y, cw, 0.008, fill=BORDER)
        # 「N 条指标」胶囊：终验阶段成效目标条数
        D2.rect(sl, x + cw - 0.84, y + 0.055, 0.76, 0.205, fill=WHITE, line=RED_MID, lw=0.5,
                shape=MSO_SHAPE.ROUNDED_RECTANGLE, adj=0.42)
        D2.text(sl, x + cw - 0.84, y + 0.055, 0.76, 0.205, f"{KPI[name]} 条指标", 6.8, True, RED,
                PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)

        # ── 中层：主线描述 ──
        dh = max(0.20, D2.need_h(desc, cw - 0.22, 7.2))
        D2.text(sl, x + 0.11, y + 0.35, cw - 0.22, dh, desc, 7.2, False, GRAY,
                spacing=1.16)

        # ── 下层：项数 + 任务名称 ──
        ny = y + ch - 0.075
        label_h = 0.150
        avail = ny - (y + 0.35 + dh + 0.025) - label_h - 0.02
        joined = '·'.join(items)
        fs = NAMES_FS[-1]
        for cand in NAMES_FS:
            if D2.need_h(joined, cw - 0.22, cand) <= avail:
                fs = cand
                break
        ly = y + 0.35 + dh + 0.025
        D2.rect(sl, x + 0.11, ly, cw - 0.22, 0.009, fill=BORDER)
        D2.text(sl, x + 0.11, ly + 0.02, cw - 0.22, label_h,
                f'{len(items)} 项任务', 7.2, True, RED)
        # 任务名：逐项成 run，分隔符用红色圆点，避免与项内的「、」混淆
        ntb = sl.shapes.add_textbox(Inches(x + 0.11), Inches(ly + 0.02 + label_h),
                                    Inches(cw - 0.22), Inches(avail))
        ntf = ntb.text_frame
        ntf.word_wrap = True
        ntf.margin_left = 0; ntf.margin_right = 0
        ntf.margin_top = 0; ntf.margin_bottom = 0
        np_ = ntf.paragraphs[0]
        np_.line_spacing = 1.14
        for k, it in enumerate(items):
            rr = np_.add_run(); rr.text = it
            D2.cnfont(rr, fs, False, INK)
            if k < len(items) - 1:
                rd = np_.add_run(); rd.text = '·'
                D2.cnfont(rd, fs, True, RED)
        FSLOG.append((i + 1, name, len(items), KPI[name], fs, round(avail, 3),
                      round(D2.need_h(joined, cw - 0.22, fs), 3)))

    prs.save(out)
    print(f'  卡片 {len(MAIN)} 张 · 任务合计 {TOTAL} 项')
    for no, nm, cnt, kp, fs, av, nd in FSLOG:
        print(f'   卡{no:02d} {nm:<12s} {cnt:2d}项 {kp:2d}条 {fs}pt  可用{av} 需要{nd}')
    print(f'  指标合计 {sum(KPI.values())} 条')
    return TOTAL


if __name__ == '__main__':
    build(sys.argv[1])
    print('  已写出 →', sys.argv[1])
