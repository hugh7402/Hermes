#!/opt/data/.venv/bin/python3
# -*- coding: utf-8 -*-
"""P6 建设范围总览 —— 把 PNG 架构图重建为原生可编辑形状

原版右侧架构图是一张 1554×994 的图片，字一个都改不了。本脚本按原图内容重画成
70 多个原生形状（矩形/圆角矩形/文本框），全部可编辑。

结构调整：原版左侧有一块 3.2in 的说明文字，留给架构图只有 8.7in，塞不下 70 个元素。
现改为把说明文字提为**顶部通栏导语带**（文字逐字不动），架构图拿到 12.2in 全宽。

层级（与原图一致）：
    业务应用 → 用户层 → 应用层 → 数据层 → 支撑层 → 基础层 → 市级/行业
右侧三条贯穿体系：标准规范体系 / 安全保障体系 / 运维运营体系

用法：python3 ppt_v9_scope_native.py <输入.pptx> <输出.pptx>
"""
import enum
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
BAND = RGBColor(0xFD, 0xF3, 0xF4)
BAND2 = RGBColor(0xFB, 0xE6, 0xE7)
INK = RGBColor(0x33, 0x33, 0x33)
GRAY = RGBColor(0x59, 0x59, 0x59)
BORDER = RGBColor(0xDC, 0xDC, 0xDC)
GRAY_FILL = RGBColor(0xF2, 0xF2, 0xF2)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
CN = '微软雅黑'

LEAD = ('按照统一规划、统一架构、统一标准、统一支撑、统一管理、统一运维原则，形成上连国家，'
        '向下纵贯市（州）的省市两级数据资源枢纽通道，全面形成数据资源的编目、供需、归集、'
        '治理、数据仓、共享、开放及开发利用和安全管理等系统能力，全面提升我省市数据服务一体化水平。')

# 版式网格
X_OUT, W_OUT = 0.62, 0.22          # 全省政务数据资源体系（竖排）
X_IN, W_IN = 0.86, 0.32            # 省一体化数据资源管理系统（竖排）
X_LB, W_LB = 1.22, 0.58            # 层标签
CX0 = 1.86                         # 内容左
CX1 = 11.86                        # 内容右
SYS_X, SYS_W = 11.94, 0.28         # 右侧三条体系
DY = 1.72                          # 图区顶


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


def tb(slide, x, y, w, h, text, size, color, bold=False, align=PP_ALIGN.CENTER,
       anchor=MSO_ANCHOR.MIDDLE, vert=False):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = Inches(0.01)
    tf.margin_top = tf.margin_bottom = 0
    p = tf.paragraphs[0]
    p.alignment = align
    p.line_spacing = 1.0
    r = p.add_run()
    r.text = text
    style_run(r, size, color, bold)
    if vert:
        tf._txBody.find(qn('a:bodyPr')).set('vert', 'eaVert')
    return box


def shape(slide, x, y, w, h, fill=None, line=None, lw=0.75, kind=MSO_SHAPE.RECTANGLE,
          radius=None, dash=False):
    if isinstance(lw, enum.Enum):
        # 🚨 MSO_SHAPE 是 int 枚举，isinstance(lw,(int,float)) 判不出来；
        #    必须按 Enum 判。调用方漏传 lw 时把实参顺移回来。
        radius = kind if isinstance(kind, (int, float)) else radius
        kind = lw
        lw = 0.75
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
        sh.line.color.rgb = line
        sh.line.width = Pt(lw)
        if dash:
            from pptx.enum.dml import MSO_LINE_DASH_STYLE
            sh.line.dash_style = MSO_LINE_DASH_STYLE.DASH
    sh.text_frame.text = ''
    return sh


def hline(slide, x0, x1, y, color=BORDER, w=0.75):
    ln = slide.shapes.add_connector(1, Inches(x0), Inches(y), Inches(x1), Inches(y))
    ln.line.color.rgb = color; ln.line.width = Pt(w)
    return ln


def module(slide, x, y, w, h, text, size=7.5, fill=WHITE, color=INK, bold=False,
           border=RGBColor(0xE0, 0xE0, 0xE0)):
    """功能模块小框。三级视觉体系里数量最多的一级——白底极浅灰边、深灰字，集体退后，
    这样分组标题和实心红的「数据资源工作台」才浮得出来。"""
    shape(slide, x, y, w, h, fill, border, 0.5, kind=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.16)
    tb(slide, x, y, w, h, text, size, color, bold)


def band(slide, y, h, label, size=8.5):
    """一层：左侧细红竖线 + 横向层名，层体白底，只留一条极浅分隔线。

    🚨 上一版这里是「整条竖排红条 + 整层粉底」，7 层叠下来红色压死一切，
       且粉底与模块的浅粉底同色系，模块浮不出来。改成白底 + 细线后，
       红色只落在层名和重点模块上，层级靠位置和留白表达。
    """
    shape(slide, X_LB, y + 0.04, 0.055, h - 0.08, RED, None)
    tb(slide, X_LB + 0.11, y, W_LB - 0.13, h, label, size, RED_DEEP, True, PP_ALIGN.LEFT)
    if y + h < 7.30:
        hline(slide, CX0, CX1, y + h - 0.01, RGBColor(0xEA, 0xEA, 0xEA), 0.5)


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

    # ── 标题 + 导语带（说明文字逐字不动，从左侧栏改到顶部通栏）
    tb(slide, 0.62, 0.24, 9.0, 0.52, '建设范围总览', 28, RED_DEEP, True,
       PP_ALIGN.LEFT)
    shape(slide, 0.62, 0.92, 12.21, 0.02, RED, None)
    shape(slide, 0.62, 1.04, 12.21, 0.56, WHITE, None)
    shape(slide, 0.62, 1.04, 0.05, 0.56, RED, None)
    tb(slide, 0.86, 1.04, 11.85, 0.56, LEAD, 10.5, INK, align=PP_ALIGN.LEFT)

    # ── 左侧两条竖排总标签
    shape(slide, X_OUT, DY, W_OUT, 7.36 - DY, WHITE, RGBColor(0xE0, 0xE0, 0xE0), 0.5)
    tb(slide, X_OUT, DY, W_OUT, 7.36 - DY, '全省政务数据资源体系', 8, RED_DEEP, True, vert=True)
    shape(slide, X_IN, DY, W_IN, 7.36 - DY, WHITE, RGBColor(0xE0, 0xE0, 0xE0), 0.5)
    tb(slide, X_IN, DY, W_IN, 7.36 - DY, '省一体化数据资源管理系统', 8, RED_DEEP, True, vert=True)

    # ══ 1 业务应用
    y, h = DY, 0.64
    band(slide, y, h, '业务应用')
    # 业务应用端（灰框）
    shape(slide, CX0 + 0.06, y + 0.08, 3.30, h - 0.16, GRAY_FILL, BORDER, 0.6,
          MSO_SHAPE.ROUNDED_RECTANGLE, 0.10)
    tb(slide, CX0 + 0.10, y + 0.10, 1.10, 0.18, '业务应用端', 7.5, GRAY, True, PP_ALIGN.LEFT)
    for i, t in enumerate(['川易办', '川商通', '川政通']):
        module(slide, CX0 + 0.12 + i * 1.06, y + 0.32, 1.00, 0.24, t, 7.5,
               GRAY_FILL, GRAY, False, RGBColor(0xD8, 0xD8, 0xD8))
    module(slide, CX0 + 3.50, y + 0.20, 1.20, 0.26, '总驾驶舱', 7.5, GRAY_FILL, GRAY, False, RGBColor(0xD8, 0xD8, 0xD8))
    # 跨区域跨层级对接（虚线框）
    shape(slide, CX0 + 4.86, y + 0.08, 4.98, h - 0.16, None, RGBColor(0xC8, 0xC8, 0xC8), 0.6, dash=True)
    tb(slide, CX0 + 4.92, y + 0.10, 1.60, 0.18, '跨区域跨层级对接', 7.5, GRAY, True, PP_ALIGN.LEFT)
    module(slide, CX0 + 4.94, y + 0.32, 2.30, 0.24, '重庆数据资源共享', 7.5,
           GRAY_FILL, GRAY, False, RGBColor(0xD8, 0xD8, 0xD8))
    module(slide, CX0 + 7.32, y + 0.32, 2.44, 0.24, '国家级数据平台对接', 7.5,
           GRAY_FILL, GRAY, False, RGBColor(0xD8, 0xD8, 0xD8))

    # ══ 2 用户层
    y, h = 2.41, 0.48
    band(slide, y, h, '用户层')
    for i, t in enumerate(['政务数据服务门户', '开放门户', '登记门户', '授权运营管理门户']):
        module(slide, CX0 + 0.10 + i * 2.34, y + 0.07, 2.24, 0.20, t, 7.5)
    module(slide, CX0 + 0.10, y + 0.29, 9.60, 0.16, '数据资源工作台', 7.5, RED, WHITE, True)

    # ══ 3 应用层
    y, h = 2.94, 1.66
    band(slide, y, h, '应用层')
    gy0, gh = y + 0.05, 1.24
    # 汇聚治理
    sub = [(CX0 + 0.06, 3.42, '汇聚治理',
            ['数据编目', '一数一源', '数据质量评估', '数据归集', '数据高铁', '模型管理'], 3, 2)]
    # 服务应用
    sub.append((CX0 + 3.54, 3.62, '服务应用',
                ['数据供需对接', '数据共享', '决策支撑', '数据服务管理', '应用服务', '数据融合分析'], 3, 2))
    # 开发利用
    sub.append((CX0 + 7.22, 2.72, '开发利用',
                ['数据资源调查', '数据开放', '数据登记', '授权运营管理'], 2, 2))
    for sx, sw, title, items, cols, rows in sub:
        shape(slide, sx, gy0, sw, gh, WHITE, RGBColor(0xE2, 0xE2, 0xE2), 0.6,
              MSO_SHAPE.RECTANGLE, dash=True)
        tb(slide, sx + 0.04, gy0, sw - 0.14, 0.21, title, 9.5, RED_DEEP, True, PP_ALIGN.LEFT)
        hline(slide, sx, sx + sw, gy0 + 0.21, RED, 1.1)
        rows_n = (len(items) + cols - 1) // cols
        iw = (sw - 0.12 - (cols - 1) * 0.06) / cols
        ih = 0.30
        for i, it in enumerate(items):
            c, r = i % cols, i // cols
            module(slide, sx + 0.06 + c * (iw + 0.06), gy0 + 0.26 + r * (ih + 0.06),
                   iw, ih, it, 7.5)
    # 电子证照竖条
    vx = CX0 + 7.22 - 0.34
    shape(slide, vx, gy0 + 0.24, 0.30, 2 * 0.30 + 0.06, WHITE, RGBColor(0xE0, 0xE0, 0xE0), 0.5,
          kind=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.14)
    tb(slide, vx, gy0 + 0.24, 0.30, 2 * 0.30 + 0.06, '电子证照', 7.5, INK, False, vert=True)
    # 管理横条
    my = gy0 + gh + 0.06
    for i, t in enumerate(['数据全景地图', '全链数据血缘', '运行监控', '监控管理', '系统管理']):
        module(slide, CX0 + 0.10 + i * 2.14, my, 1.94, 0.22, t, 7.5, WHITE, INK, False)

    # ══ 4 数据层
    y, h = 4.65, 1.56
    band(slide, y, h, '数据层')
    ty = y + 0.04

    def cang(x, w, title, rows, title_color=RED_DEEP):
        """数据仓：虚线容器 + 顶部仓名 + 内部小框。"""
        shape(slide, x, ty, w, h - 0.08, WHITE, RGBColor(0xE2, 0xE2, 0xE2), 0.6,
              MSO_SHAPE.RECTANGLE, dash=True)
        tb(slide, x + 0.02, ty, w - 0.06, 0.21, title, 9, title_color, True, PP_ALIGN.LEFT)
        hline(slide, x + 0.04, x + w - 0.04, ty + 0.21, RED, 1.1)
        for r, (txt, style) in enumerate(rows):
            if style == 'stack':      # 竖排小库（圆柱感用圆角矩形代替）
                shape(slide, x + w / 2 - 0.34, ty + 0.26 + r * 0.36, 0.68, 0.30,
                      LIGHT_RED, None, kind=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.30)
                tb(slide, x + w / 2 - 0.34, ty + 0.26 + r * 0.36, 0.68, 0.30, txt, 7, RED_DEEP, True)
            else:                     # 网格小框
                cx0, cy0, cw, ch = style
                shape(slide, x + cx0, ty + 0.26 + r * (ch + 0.05), cw, ch,
                      LIGHT_RED, None, kind=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.14)
                tb(slide, x + cx0, ty + 0.26 + r * (ch + 0.05), cw, ch, txt, 7, RED_DEEP, True)

    # 前置仓
    cang(CX0 + 0.06, 1.40, '前置仓',
         [('部门数据', (0.08, 0, 1.24, 0.26)), ('社会数据', (0.08, 0, 1.24, 0.26)),
          ('……', (0.08, 0, 1.24, 0.26))])
    # 归集仓（2 列 × 3 行）
    shape(slide, CX0 + 1.52, ty, 1.74, h - 0.08, WHITE, RGBColor(0xE2, 0xE2, 0xE2), 0.6,
          MSO_SHAPE.RECTANGLE, dash=True)
    tb(slide, CX0 + 1.54, ty, 1.70, 0.21, '归集仓', 9, RED_DEEP, True, PP_ALIGN.LEFT)
    hline(slide, CX0 + 1.56, CX0 + 3.22, ty + 0.21, RED, 1.1)
    for i, t in enumerate(['部门数据归集', '国家回流归集', '市/州数据归集',
                           '互联网数据归集', '社会数据归集', '……']):
        c, r = i % 2, i // 2
        shape(slide, CX0 + 1.58 + c * 0.84, ty + 0.26 + r * 0.38, 0.80, 0.32,
              LIGHT_RED, None, kind=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.14)
        tb(slide, CX0 + 1.58 + c * 0.84, ty + 0.26 + r * 0.38, 0.80, 0.32, t, 6.5, RED_DEEP, True)
    # 清洗库
    cang(CX0 + 3.32, 0.62, '清洗库', [('清洗库', 'stack')])
    # 治理仓
    gx, gw = CX0 + 4.02, 2.86
    shape(slide, gx, ty, gw, h - 0.08, WHITE, RGBColor(0xE2, 0xE2, 0xE2), 0.6,
          MSO_SHAPE.RECTANGLE, dash=True)
    tb(slide, gx + 0.02, ty, gw - 0.06, 0.21, '治理仓', 9, RED_DEEP, True, PP_ALIGN.LEFT)
    hline(slide, gx + 0.04, gx + gw - 0.04, ty + 0.21, RED, 1.1)
    # 基础库（5 个）
    shape(slide, gx + 0.06, ty + 0.25, 1.32, 1.14, LIGHT_RED, None,
          kind=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.07)
    tb(slide, gx + 0.06, ty + 0.26, 1.32, 0.18, '基础库', 7, RED_DEEP, True)
    for i, t in enumerate(['自然人', '法人', '信用', '空间地理', '电子证照']):
        shape(slide, gx + 0.12, ty + 0.45 + i * 0.18, 1.20, 0.16, WHITE, None,
              kind=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.30)
        tb(slide, gx + 0.12, ty + 0.45 + i * 0.18, 1.20, 0.16, t, 6.5, RED_DEEP, False)
    for i, t in enumerate(['公共主题库', '专题库', '模型分析库', '市/州回流库']):
        shape(slide, gx + 1.44, ty + 0.25 + i * 0.29, 1.36, 0.26, LIGHT_RED, None,
              kind=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.14)
        tb(slide, gx + 1.44, ty + 0.25 + i * 0.29, 1.36, 0.26, t, 7, RED_DEEP, True)
    # 部门仓
    dx, dw = CX0 + 6.94, 1.14
    shape(slide, dx, ty, dw, h - 0.08, WHITE, RGBColor(0xE2, 0xE2, 0xE2), 0.6,
          MSO_SHAPE.RECTANGLE, dash=True)
    tb(slide, dx + 0.02, ty, dw - 0.06, 0.21, '部门仓', 9, RED_DEEP, True, PP_ALIGN.LEFT)
    hline(slide, dx + 0.04, dx + dw - 0.04, ty + 0.21, RED, 1.1)
    for i, t in enumerate(['部门1空间', '部门N空间']):
        shape(slide, dx + 0.06, ty + 0.25 + i * 0.55, dw - 0.12, 0.50, LIGHT_RED, None,
              kind=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.10)
        tb(slide, dx + 0.06, ty + 0.25 + i * 0.55, dw - 0.12, 0.18, t, 6.5, RED_DEEP, True)
        tb(slide, dx + 0.06, ty + 0.41 + i * 0.55, dw - 0.12, 0.16, '主题/专题库', 6, RED_DEEP, False)
    # 应用仓
    ax, aw = CX0 + 8.14, 1.86
    shape(slide, ax, ty, aw, h - 0.08, WHITE, RGBColor(0xE2, 0xE2, 0xE2), 0.6,
          MSO_SHAPE.RECTANGLE, dash=True)
    tb(slide, ax + 0.02, ty, aw - 0.06, 0.21, '应用仓', 9, RED_DEEP, True, PP_ALIGN.LEFT)
    hline(slide, ax + 0.04, ax + aw - 0.04, ty + 0.21, RED, 1.1)
    for i, t in enumerate(['共享库', '开放库', '授权运营库', '应用库', '……']):
        shape(slide, ax + (aw - 0.14) / 2 - 0.32, ty + 0.25 + i * 0.24, 0.64, 0.20,
              LIGHT_RED, None, kind=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.30)
        tb(slide, ax + (aw - 0.14) / 2 - 0.32, ty + 0.25 + i * 0.24, 0.64, 0.20, t, 6.5, RED_DEEP, True)

    # ══ 5 支撑层
    y, h = 6.26, 0.34
    band(slide, y, h, '支撑层')
    for i, t in enumerate(['国省数据登记平台协同服务', '数据可视化平台', '隐私计算平台', '……']):
        w4 = (9.80 - 3 * 0.06) / 4
        module(slide, CX0 + 0.10 + i * (w4 + 0.06), y + 0.05, w4, 0.24, t, 7.5)

    # ══ 6 基础层
    y, h = 6.65, 0.34
    band(slide, y, h, '基础层')
    for i, t in enumerate(['计算资源池', '存储资源池', '网络资源池（政务外网/互联网）',
                           '安全资源池', '灾备资源池']):
        w5 = (9.80 - 4 * 0.06) / 5
        module(slide, CX0 + 0.10 + i * (w5 + 0.06), y + 0.05, w5, 0.24, t, 7,
               GRAY_FILL, GRAY, False, RGBColor(0xD8, 0xD8, 0xD8))

    # ══ 7 市级/行业
    y, h = 7.04, 0.32
    band(slide, y, h, '市级/行业')
    box3 = [('市（州）级数据资源管理体系', '21市（州）数据资源管理系统', CX0 + 0.10, 3.30),
            ('部门（单位）数据资源体系（有平台）', '行业X数据资源管理平台', CX0 + 3.50, 3.30),
            ('行业Y数据资源体系（无平台）', '', CX0 + 6.90, 2.70)]
    for t1, t2, x, w in box3:
        shape(slide, x, y + 0.04, w, h - 0.08, GRAY_FILL, BORDER, 0.6,
              MSO_SHAPE.ROUNDED_RECTANGLE, 0.10)
        if t2:
            tb(slide, x + 0.06, y + 0.04, w - 0.12, 0.14, t1, 6.5, GRAY, True, PP_ALIGN.LEFT)
            tb(slide, x + 0.06, y + 0.17, w - 0.12, 0.13, t2, 6.5, GRAY, False, PP_ALIGN.LEFT)
        else:
            tb(slide, x, y + 0.04, w, h - 0.08, t1, 6.5, GRAY, True)

    # ══ 右侧三条贯穿体系
    for i, t in enumerate(['标准规范体系', '安全保障体系', '运维运营体系']):
        x = SYS_X + i * (SYS_W + 0.05)
        shape(slide, x, DY, SYS_W, 7.36 - DY, WHITE, RGBColor(0xE0, 0xE0, 0xE0), 0.5)
        tb(slide, x, DY, SYS_W, 7.36 - DY, t, 7.5, RED_DEEP, True, vert=True)


def main():
    src, out = sys.argv[1], sys.argv[2]
    prs = Presentation(src)
    build(list(prs.slides)[5])
    print('P6 架构图：PNG → 原生可编辑（业务应用/用户层/应用层/数据层/支撑层/基础层/市级行业 + 三条体系）')
    prs.save(out)
    print(f'已保存 → {out}')


if __name__ == '__main__':
    main()
