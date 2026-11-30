#!/opt/data/.venv/bin/python3
# -*- coding: utf-8 -*-
"""P21 项目组织与协同机制 —— 对照参考图抠细节（v3）

相比 v2 按参考图修正的细节：
  1. 四个层级标签内加**白色线描图标**：决策层=人形、统筹层=剪贴板、执行层=齿轮、支撑层=云；
  2. 执行层那条纠正为「齿轮 + 文字横排、垂直居中」，v2 误做成了竖排文字；
  3. 组名左侧改为「浅粉圆底 + 红色三人剪影」，与参考图一致；
  4. 「职责 / 调度机制 / 核心任务」小标签改为**白底 + 浅灰细边 + 红字**（v2 做成了浅粉底）；
  5. 右上角补上联通 logo（从用户参考图里抠出的 265×85 原图）；
  6. 条目符号由「·」换成实心「•」，组名与条目字号比拉到 10:7.5。
  7. 左标签列加宽到 1.05in，容得下「图标 + 三字」横排。

内容以原 P21 图为准（已逐处回原图核对）。

用法：python3 ppt_v8_org3.py <输入.pptx> <输出.pptx>
"""
import sys

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

E = 914400.0
RED = RGBColor(0xE6, 0x00, 0x12)
RED_DEEP = RGBColor(0xB0, 0x00, 0x18)
LIGHT_RED = RGBColor(0xFD, 0xEC, 0xEC)
INK = RGBColor(0x33, 0x33, 0x33)
GRAY = RGBColor(0x66, 0x66, 0x66)
BORDER = RGBColor(0xDC, 0xDC, 0xDC)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
CN = '微软雅黑'
LOGO = '/opt/data/.tmp_ppt/unicom_logo.png'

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
ROW3 = [('标准与制度组', ['标准制度建设', '体例编号评审发布', '宣贯评估', '标准先行卡口管理'], 3.10),
        ('安全运营组', ['护网重保与应急演练', '日常防护、等保与密评',
                   '数据分类分级与脱敏', '安全标准落地'], 3.50)]
SUPPORT = ('云迁移组', '云技术 · 云交付 · 云运营 · 云运维',
           '专属云架构 · 三环境交付 · 环境迁移实施 · 资源运营 · 7X24底座运维')

LX, LW = 0.46, 1.05
CX = 1.68
CW = 11.15
R = CX + CW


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


def bullets(slide, x, y, w, h, items, size=7.5, color=INK, ls=1.08):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.TOP
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    for i, it in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.line_spacing = ls
        p.space_after = Pt(0)
        # 悬挂缩进：marL 左缩进、indent 负值抵消，折行后与首行文字对齐
        pPr = p._pPr if p._pPr is not None else p._p.get_or_add_pPr()
        pPr.set('marL', '109728')
        pPr.set('indent', '-109728')
        r = p.add_run()
        r.text = '• '
        style_run(r, size, RED, True)
        r2 = p.add_run()
        r2.text = it
        style_run(r2, size, color, False)
    return box


def shape(slide, kind, x, y, w, h, fill=None, line=None, lw=0.9, radius=None):
    sh = slide.shapes.add_shape(kind, Inches(x), Inches(y), Inches(w), Inches(h))
    if radius is not None:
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


def hline(slide, x0, x1, y, color=BORDER, w=0.75):
    ln = slide.shapes.add_connector(1, Inches(x0), Inches(y), Inches(x1), Inches(y))
    ln.line.color.rgb = color; ln.line.width = Pt(w)
    return ln


# ── 图标 ────────────────────────────────────────────────
def icon_person(slide, x, y, s=0.16, color=WHITE):
    """人形线描：头 + 肩。"""
    shape(slide, MSO_SHAPE.OVAL, x + s * 0.32, y, s * 0.36, s * 0.36, None, color, 1.0)
    shape(slide, MSO_SHAPE.ROUND_2_SAME_RECTANGLE, x + s * 0.14, y + s * 0.42,
          s * 0.72, s * 0.56, None, color, 1.0)


def icon_clipboard(slide, x, y, s=0.16, color=WHITE):
    """剪贴板线描：板 + 顶部夹扣。"""
    shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, x + s * 0.08, y + s * 0.12,
          s * 0.84, s * 0.88, None, color, 1.0, 0.14)
    shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, x + s * 0.32, y,
          s * 0.36, s * 0.20, None, color, 1.0, 0.35)


def icon_gear(slide, x, y, s=0.16, color=WHITE):
    try:
        shape(slide, MSO_SHAPE.GEAR_6, x, y, s, s, None, color, 1.0)
    except Exception:
        shape(slide, MSO_SHAPE.OVAL, x, y, s, s, None, color, 1.0)


def icon_cloud(slide, x, y, s=0.17, color=WHITE):
    try:
        shape(slide, MSO_SHAPE.CLOUD, x, y, s, s * 0.70, None, color, 1.0)
    except Exception:
        shape(slide, MSO_SHAPE.OVAL, x, y, s, s * 0.70, None, color, 1.0)


def icon_team(slide, x, y, d=0.26):
    """组名图标：浅粉圆底 + 红色三人剪影（参考图里约 0.26in，做小了就糊成一团）。"""
    shape(slide, MSO_SHAPE.OVAL, x, y, d, d, LIGHT_RED, None)
    # 三个人错落排布：中间略大略低、两侧略小略高。
    # 0.26in 的图标里三个肩没法留出可见间隙，靠大小/高低差来表达「一群人」。
    for dx, hd, hy, bw, by in ((-0.22, 0.17, 0.25, 0.19, 0.51),
                               (0.0, 0.21, 0.20, 0.23, 0.46),
                               (0.22, 0.17, 0.25, 0.19, 0.51)):
        h = d * hd
        hx = x + d / 2 + d * dx - h / 2
        shape(slide, MSO_SHAPE.OVAL, hx, y + d * hy, h, h, RED, None)
        shape(slide, MSO_SHAPE.ROUND_2_SAME_RECTANGLE, x + d / 2 + d * dx - d * bw / 2,
              y + d * by, d * bw, d * 0.22, RED, None)


# ── 组件 ────────────────────────────────────────────────
def tag(slide, x, y, text, w=0.62, h=0.235):
    """「职责 / 调度机制 / 核心任务」：白底 + 浅灰细边 + 红字。"""
    shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, x, y, w, h,
          WHITE, BORDER, 0.75, 0.30)
    tb(slide, x, y, w, h, text, 8.5, RED, True, PP_ALIGN.CENTER)


def group_card(slide, x, y, w, h, name, items, ncols=1):
    shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, x, y, w, h, WHITE, BORDER, 0.75, 0.19)
    icon_team(slide, x + 0.09, y + 0.09)
    tb(slide, x + 0.42, y + 0.05, w - 0.52, 0.28, name, 10, RED_DEEP, True)
    if ncols == 1:
        bullets(slide, x + 0.12, y + 0.345, w - 0.24, h - 0.40, items)
    else:
        half = (len(items) + 1) // 2
        cw = (w - 0.24 - 0.08) / 2
        bullets(slide, x + 0.12, y + 0.345, cw, h - 0.40, items[:half])
        bullets(slide, x + 0.12 + cw + 0.08, y + 0.345, cw, h - 0.40, items[half:])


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

    # 标题区
    tb(slide, 0.50, 0.20, 8.4, 0.50, '项目组织与协同机制', 26, RED_DEEP, True)
    tb(slide, 0.52, 0.68, 8.4, 0.28, '四层协同 · 分工明确 · 闭环落地', 11, GRAY, False)
    slide.shapes.add_picture(LOGO, Inches(11.14), Inches(0.16),
                             Inches(1.60), Inches(0.51))
    hline(slide, 0.50, 12.83, 1.00, RED, 1.5)

    def chip(y, h, text, ic):
        shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, LX, y, LW, h, RED, None, radius=0.22)
        ic(slide, LX + 0.13, y + (h - 0.16) / 2, 0.16)
        tb(slide, LX + 0.36, y + (h - 0.20) / 2, LW - 0.44, 0.20, text, 9, WHITE, True)

    # 决策层
    y, h = 1.10, 0.52
    shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, CX, y, CW, h, WHITE, BORDER, 0.75, 0.22)
    chip(y + 0.09, 0.34, '决策层', icon_person)
    icon_team(slide, CX + 0.12, y + 0.13)
    tb(slide, CX + 0.40, y, 1.75, h, DECIDE[0], 12, RED_DEEP, True)
    tag(slide, CX + 2.18, y + 0.14, '职责', 0.58)
    tb(slide, CX + 2.88, y, CW - 3.00, h, DECIDE[1], 10.5, INK)

    # 统筹层
    y, h = 1.72, 0.62
    shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, CX, y, CW, h, WHITE, BORDER, 0.75, 0.22)
    chip(y + 0.14, 0.34, '统筹层', icon_clipboard)
    icon_team(slide, CX + 0.12, y + 0.18)
    tb(slide, CX + 0.40, y, 1.75, h, COORD[0], 12, RED_DEEP, True)
    tag(slide, CX + 2.18, y + 0.10, '职责', 0.58)
    tb(slide, CX + 2.88, y + 0.09, CW - 3.00, 0.24, COORD[1], 10.5, INK)
    tag(slide, CX + 2.18, y + 0.36, '调度机制', 0.68)
    tb(slide, CX + 2.98, y + 0.35, CW - 3.10, 0.24, COORD[2], 10.5, INK)

    # 执行层
    ey, eh = 2.42, 4.12
    shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, CX, ey, CW, eh, WHITE, BORDER, 0.75, 0.05)
    # 竖向长红条：图标 + 文字**横排**、整体垂直居中（v2 误做成竖排）
    shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, LX, ey, LW, eh, RED, None, radius=0.10)
    midy = ey + eh / 2
    icon_gear(slide, LX + 0.14, midy - 0.075, 0.15)
    tb(slide, LX + 0.35, midy - 0.10, LW - 0.42, 0.20, '执行层', 9, WHITE, True)

    icon_team(slide, CX + 0.12, ey + 0.13)
    tb(slide, CX + 0.40, ey + 0.09, 3.2, 0.30, MAIN[0], 12, RED_DEEP, True)
    tag(slide, CX + 3.50, ey + 0.13, '核心任务', 0.72)
    tb(slide, CX + 4.34, ey + 0.05, CW - 4.40, 0.40, MAIN[1], 9, GRAY, False)

    gx, gw, gg = CX + 0.10, 2.134, 0.07
    gy, gh, rg = ey + 0.74, 1.053, 0.07
    for i, (name, items) in enumerate(GRID):
        col, row = i % 5, i // 5
        group_card(slide, gx + col * (gw + gg), gy + row * (gh + rg), gw, gh, name, items)

    r3y = gy + 2 * (gh + rg)
    total = sum(w for _, _, w in ROW3) + 0.10
    x = CX + (CW - total) / 2
    for name, items, w in ROW3:
        group_card(slide, x, r3y, w, gh, name, items, ncols=2)
        x += w + 0.10

    # 支撑层
    sy, sh_ = ey + eh + 0.10, 0.60
    shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, CX, sy, CW, sh_, WHITE, BORDER, 0.75, 0.22)
    chip(sy + 0.13, 0.34, '支撑层', icon_cloud)
    icon_team(slide, CX + 0.12, sy + 0.17)
    tb(slide, CX + 0.40, sy + 0.04, 1.30, 0.26, SUPPORT[0], 11, RED_DEEP, True)
    tb(slide, CX + 1.62, sy + 0.04, 0.24, 0.26, '+', 11, RED, True, PP_ALIGN.CENTER)
    tb(slide, CX + 1.86, sy + 0.04, CW - 2.00, 0.26, SUPPORT[1], 10.5, RED_DEEP, True)
    tb(slide, CX + 0.40, sy + 0.31, CW - 0.52, 0.24, SUPPORT[2], 9, GRAY, False)


def main():
    src, out = sys.argv[1], sys.argv[2]
    prs = Presentation(src)
    build(list(prs.slides)[20])
    print('P21 v3：白色线描层级图标 + 浅粉圆底三人图标 + 联通 logo + 横排执行层标签')
    prs.save(out)
    print(f'已保存 → {out}')


if __name__ == '__main__':
    main()
