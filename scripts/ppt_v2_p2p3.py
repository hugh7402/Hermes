#!/opt/data/.venv/bin/python3
# -*- coding: utf-8 -*-
"""P2 目录页 / P3 目标及价值页 —— 版式重做（v2）

设计判断：
  P2 原版是满版高饱和红 + 左侧粉色大中国结 + 右侧大号数字条目，无「目录」标题，
     左重右轻、红底刺眼。→ 改白底、加标题、五条目做成通栏行式，靠浅色分区块与
     发丝线撑分量，红色只做序号块与细线。
  P3 原版五等分窄栏（每栏 2.09in），14pt 一行只排 10 字，100 字要压 10 行，
     这是「密」的根因，调字号治不好。→ 改「左窄栏导语/成效 + 右五行内容」，
     正文可用宽度从 2.09in 提到 7.85in，一行 45 字，同样 100 字只需 3 行。

只动第 2、3 页，其余页面（含 P19）保持原样。
用法：python3 ppt_v2_p2p3.py <原版.pptx> <输出.pptx>
"""
import sys

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Inches, Pt
from pptx.oxml.ns import qn

E = 914400.0
RED = RGBColor(0xC0, 0x00, 0x00)
RED_DEEP = RGBColor(0xA3, 0x00, 0x00)
INK = RGBColor(0x3A, 0x3A, 0x3A)
GRAY = RGBColor(0x6B, 0x6B, 0x6B)
LIGHT_GRAY = RGBColor(0x9A, 0x9A, 0x9A)
BAND = RGBColor(0xFD, 0xF2, 0xF3)
BAND2 = RGBColor(0xFA, 0xE6, 0xE7)
LINE = RGBColor(0xE4, 0xC2, 0xC5)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
CN = '微软雅黑'


def style(run, size, color, bold=False):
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


def textbox(slide, x, y, w, h, text, size, color, bold=False,
            align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, line_spacing=None,
            bold_keywords=False):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    p = tf.paragraphs[0]
    p.alignment = align
    if line_spacing:
        p.line_spacing = line_spacing
    if bold_keywords:
        # 把「」和“”里的提法加粗，让长句里能一眼扫到抓手
        for seg, hot in split_keywords(text):
            if not seg:
                continue
            r = p.add_run()
            r.text = seg
            style(r, size, RED if hot else color, True if (hot or bold) else False)
    else:
        r = p.add_run()
        r.text = text
        style(r, size, color, bold)
    return tb


def split_keywords(text):
    """按「…」和“…”切分，返回 [(片段, 是否转折提法)]。"""
    out, buf, i, n = [], '', 0, len(text)
    marks = {'“': '”', '「': '」'}
    while i < n:
        ch = text[i]
        if ch in marks:
            close = marks[ch]
            j = text.find(close, i + 1)
            if j > i:
                if buf:
                    out.append((buf, False))
                    buf = ''
                out.append((text[i:j + 1], True))
                i = j + 1
                continue
        buf += ch
        i += 1
    if buf:
        out.append((buf, False))
    return out


def rect(slide, x, y, w, h, fill, line=None, line_w=None):
    sh = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    if fill is None:
        sh.fill.background()
    else:
        sh.fill.solid()
        sh.fill.fore_color.rgb = fill
    if line is None:
        sh.line.fill.background()
    else:
        sh.line.color.rgb = line
        sh.line.width = Pt(line_w or 0.75)
    sh.text_frame.text = ''
    return sh


def hline(slide, x0, x1, y, color=LINE, w=0.75):
    ln = slide.shapes.add_connector(1, Inches(x0), Inches(y), Inches(x1), Inches(y))
    ln.line.color.rgb = color
    ln.line.width = Pt(w)
    return ln


def clear_shapes(slide, keep_page_number=True):
    for sh in list(slide.shapes):
        try:
            t = (sh.text or '').strip()
        except Exception:
            t = ''
        is_pn = sh.top is not None and sh.top / E > 7.0 and sh.left is not None and sh.left / E > 12.0
        if keep_page_number and is_pn:
            continue
        sh._element.getparent().remove(sh._element)


# ─────────────────────────────────────────── P2 目录
TOC = [
    ('项目建设目标及价值', '03'),
    ('项目建设范围', '06'),
    ('项目建设里程碑', '15'),
    ('项目风险及应对', '19'),
    ('项目组织与协同机制', '21'),
]


def build_p2(slide):
    clear_shapes(slide, keep_page_number=False)

    # 标题：中英文紧贴成组，避免各飘一处
    textbox(slide, 0.62, 0.40, 1.60, 0.52, '目录', 30, RED_DEEP, True)
    textbox(slide, 1.86, 0.60, 2.2, 0.28, 'CONTENTS', 11, LIGHT_GRAY, False)
    hline(slide, 0.62, 12.72, 1.02, RED, 1.75)

    # 五行条目
    top, row_h, x0, x1 = 1.50, 0.98, 0.62, 12.72
    for i, (name, page) in enumerate(TOC):
        y = top + i * row_h
        if i % 2 == 0:
            rect(slide, x0, y, x1 - x0, row_h, BAND)
        # 序号块：小块实心可以，大面积铺红不行
        rect(slide, x0 + 0.28, y + 0.25, 0.50, 0.48, RED)
        textbox(slide, x0 + 0.28, y + 0.25, 0.50, 0.48, f'{i + 1:02d}', 16, WHITE, True,
                align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
        # 章节名
        textbox(slide, x0 + 1.05, y + 0.21, 6.6, 0.56, name, 23, INK, True,
                anchor=MSO_ANCHOR.MIDDLE)
        # 右侧：引导细线 + 页码。页码必须够重才压得住右侧，浅灰在投影上会消失
        hline(slide, x0 + 8.35, x1 - 1.05, y + row_h / 2, LINE, 0.75)
        textbox(slide, x1 - 0.98, y + 0.27, 0.68, 0.44, page, 16, RGBColor(0x8C, 0x8C, 0x8C), True,
                align=PP_ALIGN.RIGHT, anchor=MSO_ANCHOR.MIDDLE)
        if i < len(TOC) - 1:
            hline(slide, x0, x1, y + row_h, LINE, 0.5)

    # 底部收口 + 页脚落地，避免重心上浮
    bot = top + len(TOC) * row_h
    hline(slide, 0.62, 12.72, bot, RED, 1.75)
    hline(slide, 0.62, 12.72, 7.06, LINE, 0.5)
    textbox(slide, 0.62, 7.12, 12.10, 0.26,
            '四川省数字政府项目（四川省一体化数据资源管理系统）建设启动会汇报',
            9, LIGHT_GRAY, False)


# ─────────────────────────────────────────── P3 目标及价值
LEAD = ('针对政务数据汇聚不够、数据标准不一致、数据治理不充分、共享能力不强、安全防护能力弱等突出问题，'
        '按照“5层3体系”总体架构推进，以构建数据资源体系为核心牵引，夯实数字政府建设基础。')

ITEMS = [
    ('夯实数据资源管理基础',
     '建设统一数据登记管理功能，建立全省统一的数据资源目录体系，形成政务数据资源“一本账”；'
     '打通省市县三级数据汇聚通道，推进自然人、法人、空间地理等基础数据及重点领域数据全面汇聚，实现按需汇聚、动态更新。'),
    ('提升数据治理与标准规范水平',
     '建设数据治理功能，提供数据清洗、质量检测、标准化等能力，建立数据质量评估机制，推进“一数一源一标准”落地；'
     '制定数据分类分级、编码、接口等技术标准及数据共享、开放、安全等管理规范，形成覆盖数据全生命周期的标准规范体系。'),
    ('增强数据共享开放与开发利用能力',
     '建设数据共享交换功能，完善供需对接机制，实现跨部门、跨层级、跨区域数据高效共享；'
     '建设数据开放功能推动公共数据有序开放，构建数据分析挖掘功能，探索开发利用场景，释放数据资源价值。'),
    ('筑牢数据安全防护屏障',
     '建设数据安全管控功能，建立数据分类分级保护机制，完善访问控制、脱敏、加密等安全技术能力；'
     '制定数据安全管理制度和应急预案，建立安全审计机制，实现数据操作全程留痕、可追溯，全面提升数据安全防护水平。'),
    ('建成核心数据库体系',
     '重点建成自然人、法人、空间地理、电子证照、社会信用五大基础库，以及围绕经济调节、市场监管、公共服务等重点领域的'
     '主题库和专题库，实现自然人“一人一档”、法人“一企一档”、空间地理“一张图”管理，支撑重点领域业务协同和决策分析。'),
]

EXPECT = ('通过本期建设，预期实现全省政务数据资源目录全覆盖、省市县三级数据汇聚通道畅通、核心数据质量显著提升、'
          '跨部门数据共享响应时效大幅缩短、数据安全风险可控合规使用、基础数据库初步建成并投入应用。')


def build_p3(slide):
    clear_shapes(slide, keep_page_number=True)

    # 标题
    textbox(slide, 0.62, 0.34, 6.0, 0.52, '项目建设目标及价值', 28, RED_DEEP, True)
    hline(slide, 0.62, 12.72, 0.94, RED, 1.75)

    # 导语：浅底通栏
    rect(slide, 0.62, 1.04, 12.10, 0.62, BAND)
    rect(slide, 0.62, 1.04, 0.045, 0.62, RED)          # 左侧红色窄条
    textbox(slide, 0.86, 1.04, 11.75, 0.62, LEAD, 12.5, INK, False,
            anchor=MSO_ANCHOR.MIDDLE)

    # 五行内容：左序号块 + 标题列 + 正文列（正文可用宽度 7.98in）
    # 行高 0.86、正文 12pt/行距 1.25：最长正文约 115 字 → 3 行 0.63in，仍留 0.1in 余量
    top, row_h = 1.86, 0.86
    num_x, ttl_x, ttl_w = 0.62, 1.30, 3.35
    body_x, body_w = 4.72, 7.98
    for i, (title, body) in enumerate(ITEMS):
        y = top + i * row_h
        if i % 2 == 0:
            rect(slide, 0.62, y, 12.10, row_h, BAND)
        rect(slide, num_x + 0.02, y + 0.19, 0.48, 0.46, RED)
        textbox(slide, num_x + 0.02, y + 0.19, 0.48, 0.46, f'{i + 1:02d}', 15, WHITE, True,
                align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
        textbox(slide, ttl_x, y + 0.06, ttl_w, row_h - 0.12, title, 14.5, RED_DEEP, True,
                anchor=MSO_ANCHOR.MIDDLE)
        textbox(slide, body_x, y + 0.05, body_w, row_h - 0.10, body, 12, INK, False,
                anchor=MSO_ANCHOR.MIDDLE, line_spacing=1.25, bold_keywords=True)
        hline(slide, 0.62, 12.72, y + row_h, LINE, 0.5)

    # 预期成效：底部通栏。与第 5 行必须拉开，否则会被读成第 06 条
    ey = top + len(ITEMS) * row_h + 0.26
    bottom = 7.10
    rect(slide, 0.62, ey, 12.10, bottom - ey, BAND2)
    rect(slide, 0.62, ey, 0.045, bottom - ey, RED)
    textbox(slide, 0.86, ey, 1.60, bottom - ey, '预期成效', 14, RED_DEEP, True,
            anchor=MSO_ANCHOR.MIDDLE)
    textbox(slide, 2.18, ey + 0.06, 10.30, bottom - ey - 0.12, EXPECT, 12, INK, False,
            anchor=MSO_ANCHOR.MIDDLE, line_spacing=1.25, bold_keywords=True)


def main():
    src, out = sys.argv[1], sys.argv[2]
    prs = Presentation(src)
    build_p2(list(prs.slides)[1])
    print('P2 目录页：重做为白底 + 标题 + 五行通栏条目')
    build_p3(list(prs.slides)[2])
    print('P3 目标及价值页：重做为导语带 + 五行横向内容 + 预期成效带')
    prs.save(out)
    print(f'已保存 → {out}')


if __name__ == '__main__':
    main()
