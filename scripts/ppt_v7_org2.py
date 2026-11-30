#!/opt/data/.venv/bin/python3
# -*- coding: utf-8 -*-
"""P21 项目组织与协同机制 —— 按用户提供的新参考图重做样式

参考图版式要点：
    白底；联通红 #E60012 只用于左侧层级标签、组名前的小圆点、「职责/调度机制/核心任务」小标签；
    圆角白卡 + #D9D9D9 细边框；执行层用「5 列 × 3 行」卡片矩阵（第 3 行 2 张居中加宽）；
    执行层的层级标签是一条竖向长红条；正文深灰 #333，条目用红色小圆点作项目符号，不用数字编号。

内容以原 P21 图为准（已逐处回原图核对）：
    三环境交付与迁移验收把关 / 一人一档与一企一档三推进 / 地灾各类场景支撑 /
    体例编号评审发布 / 标准先行卡口管理

用法：python3 ppt_v7_org2.py <输入.pptx> <输出.pptx>
"""
import sys

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

E = 914400.0
RED = RGBColor(0xE6, 0x00, 0x12)        # 联通红
RED_DEEP = RGBColor(0xC7, 0x00, 0x0B)
LIGHT_RED = RGBColor(0xFD, 0xEC, 0xEC)
INK = RGBColor(0x33, 0x33, 0x33)
GRAY = RGBColor(0x59, 0x59, 0x59)
BORDER = RGBColor(0xD9, 0xD9, 0xD9)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
CN = '微软雅黑'

DECIDE = ('专班领导小组', '总体决策 · 资源调度 · 重大风险督办 · 季度评估')
COORD = ('专班办公室',
         '三级计划 · 攻坚日报 · 三色预警 · 绩效通报 · 流程后勤',
         '日报制 · 周调度 · 月通报 · 季评估')
MAIN = ('架构与主体建设组',
        '总体技术路线与架构评审 · 主体平台与18项建设 · 六大类子系统开发与22+10子系统迁移 · '
        '三环境交付与迁移验收把关')
GRID = [
    ('需求与场景组', ['需求归集与场景清单维护', '供需撮合与供需协调',
                 '需求台账与缺口判定', '高效办成一件事等重点场景需求对接']),
    ('目录编目组', ['批次编目与质量整改', '目录三率核验', '市州级联督导',
                '质检工具运维', 'AI编目融合与数据元管理']),
    ('数据归集组', ['归集通道运维与批次归集', '来源系统与血缘对接',
                '前置校验与入仓把关', '川渝协同数据归集']),
    ('一数一源一标准治理组', ['一数一源核验配置', '一数一标准治理配置',
                      '质量规则与字典维护', '源系统确权与争议裁定']),
    ('基础库专题库建设组', ['自然人库、法人库建设（缺口驱动补全与满足率核验）',
                    '一人一档与一企一档三推进']),
    ('电子证照组', ['证照库建设与常态化更新', '制证支撑，渗透修复与复测上线',
                '国家接口对接', '证照质量核验']),
    ('空间地理组', ['地图数据治理与空间数据库入库', '图层与服务发布',
                '部门与市州对接', '地灾各类场景支撑']),
    ('信用库组', ['信用库建设与常态化更新', '许可与处罚信息核验', '信用类场景数据服务']),
    ('共享与回流组', ['接口服务与授权开通审核', '供需匹配与工单处置',
                 '替代填报评估', '数据回流运营']),
    ('开放与授权运营组', ['开放清单与批次开放', '开放数据质量与用途评估',
                    '公共数据授权运营支撑']),
]
ROW3 = [('标准与制度组', ['标准制度建设', '体例编号评审发布', '宣贯评估', '标准先行卡口管理'], 3.20),
        ('安全运营组', ['护网重保与应急演练', '日常防护、等保与密评',
                   '数据分类分级与脱敏', '安全标准落地'], 3.60)]
SUPPORT = ('云迁移组', '云技术 · 云交付 · 云运营 · 云运维',
           '专属云架构 · 三环境交付 · 环境迁移实施 · 资源运营 · 7X24底座运维')


def style_run(run, size, color, bold=False):
    run.font.size = Pt(size)
    run.font.color.rgb = color
    run.font.bold = bold
    run.font.name = CN
    rPr = run._r.get_or_add_rPr()
    for tag in ('a:ea', 'a:cs'):
        el = rPr.find(qn(tag))
        if el is None:
            el = rPr.makeelement(qn(tag), {})
            rPr.append(el)
        el.set('typeface', CN)


def tb(slide, x, y, w, h, text, size, color, bold=False, align=PP_ALIGN.LEFT,
       anchor=MSO_ANCHOR.MIDDLE):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    p = tf.paragraphs[0]
    p.alignment = align
    r = p.add_run()
    r.text = text
    style_run(r, size, color, bold)
    return box


def bullets(slide, x, y, w, h, items, size=7.8, color=INK, ls=1.08):
    """条目：红色小圆点做项目符号，文字深灰。"""
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.TOP
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    for i, it in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.line_spacing = ls
        p.space_after = Pt(0)
        r = p.add_run()
        r.text = '· '
        style_run(r, size, RED, True)
        r2 = p.add_run()
        r2.text = it
        style_run(r2, size, color, False)
    return box


def rrect(slide, x, y, w, h, fill, line=None, lw=0.75, radius=0.10):
    sh = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE,
                                Inches(x), Inches(y), Inches(w), Inches(h))
    try:
        sh.adjustments[0] = radius
    except Exception:
        pass
    if fill is None:
        sh.fill.background()
    else:
        sh.fill.solid(); sh.fill.fore_color.rgb = fill
    if line is None:
        sh.line.fill.background()
    else:
        sh.line.color.rgb = line; sh.line.width = Pt(lw)
    sh.text_frame.text = ''
    return sh


def dot(slide, x, y, d=0.145):
    o = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(x), Inches(y), Inches(d), Inches(d))
    o.fill.solid(); o.fill.fore_color.rgb = RED
    o.line.fill.background()
    o.text_frame.text = ''
    return o


def tag(slide, x, y, text, w=0.62, h=0.235):
    """「职责 / 调度机制 / 核心任务」小标签：浅红底 + 红字。"""
    rrect(slide, x, y, w, h, LIGHT_RED, None, radius=0.25)
    tb(slide, x, y, w, h, text, 8.5, RED_DEEP, True, PP_ALIGN.CENTER)


def hline(slide, x0, x1, y, color=BORDER, w=0.75):
    ln = slide.shapes.add_connector(1, Inches(x0), Inches(y), Inches(x1), Inches(y))
    ln.line.color.rgb = color; ln.line.width = Pt(w)
    return ln


def group_card(slide, x, y, w, h, name, items, ncols=1):
    # 圆角放大到 0.16，白底卡片才有「卡片感」，不然像线框表格
    rrect(slide, x, y, w, h, WHITE, BORDER, 0.75, 0.16)
    dot(slide, x + 0.12, y + 0.125)
    tb(slide, x + 0.32, y + 0.06, w - 0.44, 0.26, name, 9.5, RED_DEEP, True)
    if ncols == 1:
        bullets(slide, x + 0.12, y + 0.34, w - 0.24, h - 0.40, items)
    else:
        half = (len(items) + 1) // 2
        cw = (w - 0.24 - 0.10) / 2
        bullets(slide, x + 0.12, y + 0.34, cw, h - 0.40, items[:half])
        bullets(slide, x + 0.12 + cw + 0.10, y + 0.34, cw, h - 0.40, items[half:])


def build(slide):
    for sh in list(slide.shapes):
        if sh.shape_type == 13:
            blip = sh._element.find('.//' + qn('a:blip'))
            if blip is not None:
                rid = blip.get(qn('r:embed'))
                if rid:
                    try:
                        slide.part.drop_rel(rid)
                    except Exception:
                        pass
        sh._element.getparent().remove(sh._element)

    # ── 标题区
    tb(slide, 0.50, 0.22, 8.4, 0.50, '项目组织与协同机制', 26, RED_DEEP, True)
    tb(slide, 0.52, 0.70, 8.4, 0.28, '四层协同 · 分工明确 · 闭环落地', 11.5, GRAY, False)
    hline(slide, 0.50, 12.83, 1.02, RED, 1.5)

    LX, LW = 0.50, 0.66          # 层级标签列
    CX = 1.34                    # 内容起始
    CW = 11.49                   # 内容宽
    R = CX + CW

    def chip(y, h, text):
        rrect(slide, LX, y, LW, h, RED, None, radius=0.22)
        tb(slide, LX, y, LW, h, text, 9.5, WHITE, True, PP_ALIGN.CENTER)

    # ── 决策层
    y, h = 1.12, 0.52
    rrect(slide, CX, y, CW, h, WHITE, BORDER, 0.75, 0.20)
    chip(y + 0.09, 0.34, '决策层')
    dot(slide, CX + 0.16, y + 0.185)
    tb(slide, CX + 0.38, y, 1.75, h, DECIDE[0], 12, RED_DEEP, True)
    tag(slide, CX + 2.18, y + 0.14, '职责', 0.58)
    tb(slide, CX + 2.88, y, CW - 3.00, h, DECIDE[1], 10.5, INK)

    # ── 统筹层
    y, h = 1.72, 0.62
    rrect(slide, CX, y, CW, h, WHITE, BORDER, 0.75, 0.20)
    chip(y + 0.14, 0.34, '统筹层')
    dot(slide, CX + 0.16, y + 0.235)
    tb(slide, CX + 0.38, y, 1.75, h, COORD[0], 12, RED_DEEP, True)
    tag(slide, CX + 2.18, y + 0.10, '职责', 0.58)
    tb(slide, CX + 2.88, y + 0.09, CW - 3.00, 0.24, COORD[1], 10.5, INK)
    tag(slide, CX + 2.18, y + 0.36, '调度机制', 0.66)
    tb(slide, CX + 2.96, y + 0.35, CW - 3.08, 0.24, COORD[2], 10.5, INK)

    # ── 执行层
    ey, eh = 2.42, 4.12
    rrect(slide, CX, ey, CW, eh, WHITE, BORDER, 0.75, 0.045)
    # 竖向长红条 + 竖排文字
    bar = rrect(slide, LX, ey, LW, eh, RED, None, radius=0.10)
    tf = bar.text_frame
    tf.word_wrap = False
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r0 = p.add_run(); r0.text = '执行层'
    style_run(r0, 10.5, WHITE, True)
    tf._txBody.find(qn('a:bodyPr')).set('vert', 'eaVert')

    # 主体组标题 + 核心任务
    dot(slide, CX + 0.16, ey + 0.20)
    tb(slide, CX + 0.38, ey + 0.10, 3.2, 0.30, MAIN[0], 12, RED_DEEP, True)
    tag(slide, CX + 3.50, ey + 0.13, '核心任务', 0.70)
    tb(slide, CX + 4.32, ey + 0.06, CW - 4.46, 0.40, MAIN[1], 9.5, GRAY, False,
       anchor=MSO_ANCHOR.MIDDLE)

    # 卡片矩阵 5×2 + 第 3 行 2 张
    gx, gw, gg = CX + 0.10, 2.202, 0.07
    gy, gh, rg = ey + 0.76, 1.055, 0.07
    for i, (name, items) in enumerate(GRID):
        col, row = i % 5, i // 5
        group_card(slide, gx + col * (gw + gg), gy + row * (gh + rg), gw, gh, name, items)

    # 第 3 行：两张居中加宽，各 4 条分两列
    r3y = gy + 2 * (gh + rg)
    total = sum(w for _, _, w in ROW3) + 0.10
    x = CX + (CW - total) / 2
    for name, items, w in ROW3:
        group_card(slide, x, r3y, w, gh, name, items, ncols=2)
        x += w + 0.10

    # ── 支撑层
    sy, sh_ = ey + eh + 0.10, 0.60
    rrect(slide, CX, sy, CW, sh_, WHITE, BORDER, 0.75, 0.20)
    chip(sy + 0.13, 0.34, '支撑层')
    dot(slide, CX + 0.16, sy + 0.225)
    tb(slide, CX + 0.38, sy + 0.05, 1.30, 0.26, SUPPORT[0], 11, RED_DEEP, True)
    tb(slide, CX + 1.70, sy + 0.05, 3.6, 0.26, '+', 11, RED, True)
    tb(slide, CX + 1.92, sy + 0.05, CW - 2.06, 0.26, SUPPORT[1], 10.5, RED_DEEP, True)
    tb(slide, CX + 0.38, sy + 0.31, CW - 0.50, 0.24, SUPPORT[2], 9, GRAY, False)


def main():
    src, out = sys.argv[1], sys.argv[2]
    prs = Presentation(src)
    build(list(prs.slides)[20])
    print('P21 按参考图重做：白底 + 圆角卡片 + 5×3 矩阵 + 竖向执行层标签')
    prs.save(out)
    print(f'已保存 → {out}')


if __name__ == '__main__':
    main()
