#!/opt/data/.venv/bin/python3
# -*- coding: utf-8 -*-
"""P21 项目组织与协同机制 —— 从红底整图重画为原生可编辑版式

原图是一张 4222×2113 的 PNG（形状名「项目组织架构_红底」）：深红铺底 + 红色卡片 +
白字，红压红，投影上基本糊成一片，且完全不可编辑。

重画原则：
    白底；红色只用于四个层级标签块和各组编号小块；层次靠浅粉分区带 + 发丝线 + 字号。
    四层结构保留（决策层 / 统筹层 / 执行层 / 支撑层），执行层 1 个主体组 + 12 个专业组
    （4 列 × 3 行），支撑层底部通栏。文字逐条照抄，不删不改。

用法：python3 ppt_v5_org.py <输入.pptx> <输出.pptx>
"""
import sys

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

E = 914400.0
RED = RGBColor(0xC0, 0x00, 0x00)
RED_DEEP = RGBColor(0xA3, 0x00, 0x00)
INK = RGBColor(0x3A, 0x3A, 0x3A)
GRAY = RGBColor(0x59, 0x59, 0x59)
LIGHT = RGBColor(0x8C, 0x8C, 0x8C)
BAND = RGBColor(0xFD, 0xF2, 0xF3)
BAND2 = RGBColor(0xFB, 0xE9, 0xEA)
LINE = RGBColor(0xE4, 0xC2, 0xC5)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
CN = '微软雅黑'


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
       anchor=MSO_ANCHOR.TOP, ls=None):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    p = tf.paragraphs[0]
    p.alignment = align
    if ls:
        p.line_spacing = ls
    r = p.add_run()
    r.text = text
    style_run(r, size, color, bold)
    return box


def bullets(slide, x, y, w, h, items, size, color, ls=1.12):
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
        r.text = '· ' + it
        style_run(r, size, color)
    return box


def rect(slide, x, y, w, h, fill, line=None, lw=None):
    sh = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    if fill is None:
        sh.fill.background()
    else:
        sh.fill.solid(); sh.fill.fore_color.rgb = fill
    if line is None:
        sh.line.fill.background()
    else:
        sh.line.color.rgb = line; sh.line.width = Pt(lw or 0.75)
    sh.text_frame.text = ''
    return sh


def hline(slide, x0, x1, y, color=LINE, w=0.75):
    ln = slide.shapes.add_connector(1, Inches(x0), Inches(y), Inches(x1), Inches(y))
    ln.line.color.rgb = color; ln.line.width = Pt(w)
    return ln


# ── 内容（照原图逐条转录）────────────────────────────────────────────
DECIDE = ('专班领导小组', '总体决策 · 资源调度 · 重大风险督办 · 季度评估')
COORD = ('专班办公室',
         '三级计划 · 攻坚日报 · 三色预警 · 绩效通报 · 流程后勤',
         '日报制 · 周调度 · 月通报 · 季评估')
MAIN = ('架构与主体建设组',
        '总体技术路线与架构评审 · 主体平台与18项建设 · 六大类子系统开发与22+10子系统迁移 · 三环交付与迁移验收把关')
GROUPS = [
    (2, '需求与场景组', ['需求归集与场景清单维护', '供需撮合与供需协调',
                    '需求台账与缺口判定', '高效办成一件事等重点场景需求对接']),
    (3, '目录编目组', ['批次编目与质量整改', '目录三率核验', '市州级联督导',
                  '质检工具运维', 'AI编目融合与数据元管理']),
    (4, '数据归集组', ['归集通道运维与批次归集', '来源系统与血缘对接',
                  '前置校验与入仓把关', '川渝协同数据归集']),
    (5, '一数一源一标准治理组', ['一数一源核验配置', '一数一标准治理配置',
                          '质量规则与字典维护', '源系统确权与争议裁定']),
    (6, '基础库专题库建设组', ['自然人库、法人库建设（缺口驱动补全与满足率核验）',
                       '一人一档与一企一档三推进']),
    (7, '电子证照组', ['证照库建设与常态化更新', '制证支撑，渗透修复与复测上线',
                  '国家接口对接', '证照质量核验']),
    (8, '空间地理组', ['地图数据治理与空间数据库入库', '图层与服务发布',
                  '部门与市州对接', '地灾各类场景支撑']),
    (9, '信用库组', ['信用库建设与常态化更新', '许可与处罚信息核验', '信用类场景数据服务']),
    (10, '共享与回流组', ['接口服务与授权开通审核', '供需匹配与工单处置',
                    '替代填报评估', '数据回流运营']),
    (11, '开放与授权运营组', ['开放清单与批次开放', '开放数据集质量与用途评估',
                       '公共数据授权运营支撑']),
    (12, '标准与制度组', ['标准制度建设', '体例编号评审发布', '宣贯评估', '标准先行卡口管理']),
    (13, '安全运营组', ['护网重保与应急演练', '日常防护、等保与密评',
                   '数据分类分级与脱敏', '安全标准落地']),
]
SUPPORT = ('云迁移组 + 云技术 · 云交付 · 云运营 · 云运维',
           '专属云架构 · 三环境交付 · 环境迁移实施 · 资源运营 · 7X24底座运维')


def chip(slide, x, y, w, h, text, size=9.5):
    """层级标签：唯一允许的小面积实心红。"""
    rect(slide, x, y, w, h, RED)
    tb(slide, x, y, w, h, text, size, WHITE, True, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)


def build(slide):
    for sh in list(slide.shapes):
        if sh.shape_type == 13:
            # 🚨 只删 <p:pic> 元素不删关系，图片部件仍然可达，会被原样打包进去
            #    （P21 原图 4.17MB，单页文件一度有 6.51MB）。必须 drop_rel。
            blip = sh._element.find('.//' + qn('a:blip'))
            if blip is not None:
                rid = blip.get(qn('r:embed'))
                if rid:
                    try:
                        slide.part.drop_rel(rid)
                    except Exception:
                        pass
            sh._element.getparent().remove(sh._element)
    for sh in list(slide.shapes):
        if sh.has_text_frame and sh.text_frame.text.strip() and sh.shape_type == 14:
            tf = sh.text_frame
            tf.word_wrap = True
            tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
            tf.vertical_anchor = MSO_ANCHOR.MIDDLE
            sh.left, sh.top, sh.width, sh.height = Inches(0.62), Inches(0.28), Inches(9.0), Inches(0.52)
            for p in tf.paragraphs:
                p.alignment = PP_ALIGN.LEFT
                for r in p.runs:
                    style_run(r, 28, RED_DEEP, True)
            break
    hline(slide, 0.62, 12.72, 0.92, RED, 1.75)

    LX, LW = 0.62, 0.78          # 层级标签列
    CX = 1.52                    # 内容起始 x
    R = 12.72                    # 右边界

    # ── 决策层
    y, h = 0.98, 0.62
    rect(slide, LX, y, R - LX, h, BAND2)
    chip(slide, LX + 0.10, y + 0.16, LW, 0.30, '决策层')
    tb(slide, CX, y, 2.00, h, DECIDE[0], 13, RED_DEEP, True, anchor=MSO_ANCHOR.MIDDLE)
    tb(slide, CX + 1.95, y, 1.0, h, '职责', 9.5, LIGHT, False, anchor=MSO_ANCHOR.MIDDLE)
    tb(slide, CX + 2.80, y, R - CX - 2.90, h, DECIDE[1], 11, INK, False,
       anchor=MSO_ANCHOR.MIDDLE)

    # ── 统筹层
    y, h = 1.68, 0.80
    rect(slide, LX, y, R - LX, h, BAND)
    chip(slide, LX + 0.10, y + 0.25, LW, 0.30, '统筹层')
    tb(slide, CX, y + 0.06, 2.00, 0.32, COORD[0], 13, RED_DEEP, True)
    tb(slide, CX + 1.95, y + 0.06, 1.0, 0.32, '职责', 9.5, LIGHT, False)
    tb(slide, CX + 2.80, y + 0.06, R - CX - 2.90, 0.32, COORD[1], 11, INK, False)
    tb(slide, CX + 1.95, y + 0.44, 1.0, 0.30, '调度机制', 9.5, LIGHT, False)
    tb(slide, CX + 2.80, y + 0.44, R - CX - 2.90, 0.30, COORD[2], 11, INK, False)

    # ── 执行层
    ey, eh = 2.56, 4.14
    rect(slide, LX, ey, R - LX, eh, BAND2)
    chip(slide, LX + 0.10, ey + 0.10, LW, 0.30, '执行层')

    # 第 1 组：主体建设组，通栏
    my, mh = ey + 0.10, 0.58
    rect(slide, CX, my, R - CX, mh, WHITE, LINE, 0.75)
    rect(slide, CX, my, 0.05, mh, RED)
    rect(slide, CX + 0.18, my + 0.14, 0.34, 0.34, RED)
    tb(slide, CX + 0.18, my + 0.14, 0.34, 0.34, '1', 12, WHITE, True,
       PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
    tb(slide, CX + 0.64, my + 0.06, 2.55, 0.50, MAIN[0], 12.5, RED_DEEP, True,
       anchor=MSO_ANCHOR.MIDDLE)
    tb(slide, CX + 3.26, my, 1.05, mh, '核心任务', 9.5, LIGHT, False, anchor=MSO_ANCHOR.MIDDLE)
    tb(slide, CX + 4.10, my + 0.04, R - CX - 4.20, mh - 0.08, MAIN[1], 9.5, INK, False,
       anchor=MSO_ANCHOR.MIDDLE, ls=1.15)

    # 第 2–13 组：4 列 × 3 行
    gx0, gw, ggap = CX, 2.755, 0.075
    # 卡片内要容下最多 5 条职责（目录编目组）：
    # 正文区 = gh - 0.44，5 行 × 8pt × 1.08 行距 = 0.60in ≤ gh-0.44=0.63in
    gy0, gh, rgap = my + mh + 0.09, 1.07, 0.07
    for idx, (num, name, items) in enumerate(GROUPS):
        col, row = idx % 4, idx // 4
        x = gx0 + col * (gw + ggap)
        y = gy0 + row * (gh + rgap)
        rect(slide, x, y, gw, gh, WHITE, LINE, 0.75)
        rect(slide, x, y, gw, 0.045, RED)
        rect(slide, x + 0.11, y + 0.11, 0.30, 0.24, RED)
        tb(slide, x + 0.11, y + 0.11, 0.30, 0.24, str(num), 9, WHITE, True,
           PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
        tb(slide, x + 0.47, y + 0.09, gw - 0.56, 0.28, name, 10, RED_DEEP, True)
        bullets(slide, x + 0.11, y + 0.38, gw - 0.22, gh - 0.44, items, 8.2, GRAY, ls=1.05)

    # ── 支撑层
    sy, sh_ = ey + eh + 0.08, 0.58
    rect(slide, LX, sy, R - LX, sh_, BAND2)
    chip(slide, LX + 0.10, sy + 0.14, LW, 0.30, '支撑层')
    tb(slide, CX, sy, 4.30, sh_, SUPPORT[0], 12, RED_DEEP, True, anchor=MSO_ANCHOR.MIDDLE)
    tb(slide, CX + 4.05, sy, R - CX - 4.10, sh_, SUPPORT[1], 10, INK, False,
       anchor=MSO_ANCHOR.MIDDLE)


def main():
    src, out = sys.argv[1], sys.argv[2]
    prs = Presentation(src)
    build(list(prs.slides)[20])
    print('P21 项目组织与协同机制：红底整图 → 白底原生版式（4 层 + 13 组 + 支撑层）')
    prs.save(out)
    print(f'已保存 → {out}')


if __name__ == '__main__':
    main()
