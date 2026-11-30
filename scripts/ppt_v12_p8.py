#!/opt/data/.venv/bin/python3
# -*- coding: utf-8 -*-
"""P8 建设范围分项（2/2）—— 与 P7 同一套视觉语言，原生可编辑

左栏「数据层」：前置仓 / 归集仓 / 治理仓 / 应用仓 四张卡 + 治理仓库表构成
右栏「支撑层 · 三大平台｜基础层 · 五大资源池」+ 技术栈 · 信创要求

用法：python3 ppt_v12_p8.py <输入.pptx> <输出.pptx>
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
BAND = RGBColor(0xFD, 0xF4, 0xF5)
INK = RGBColor(0x33, 0x33, 0x33)
GRAY = RGBColor(0x59, 0x59, 0x59)
BORDER = RGBColor(0xE0, 0xE0, 0xE0)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
CN = '微软雅黑'
LOGO = '/opt/data/.tmp_ppt/unicom_logo.png'

CANG = [
    ('前置仓', ['国家回流 · 部门前置（省直）· 市（州）前置',
            '社会数据：企业经营风险 / 知识产权 / 资质 / 投融资',
            '互联网数据：经济 / 消费 / 对外经济 / 投资']),
    ('归集仓', ['国家回流 · 市（州）21 · 部门数据归集',
            '电子证照 · 信用 · 社会 · 互联网数据归集',
            '全量 ≥6000 条/s · 增量 ≥1200 条/s']),
    ('治理仓', ['清洗库 · 基础库 5 · 主题库 5 · 专题库 2',
            '市（州）回流库 · 部门仓（部门 1~N 空间）',
            '数据模型：产业优势企业评估 · 园区监测']),
    ('应用仓', ['开放库 · 授权运营库',
            '数据采购：全国企业数据 · 产业数据与企业发展指数',
            '人口 / 商圈与景区数据 · 路网分析数据']),
]
KUBIAO = [
    ('基础库 5 个', ['自然人', '法人', '空间地理', '信用', '电子证照']),
    ('主题库 5 个', ['数字经济', '一人一档', '一企一档', '实有地址', '川渝协同']),
    ('专题库 2 个', ['天府交易', '天府报表通']),
    ('回流 / 部门仓', ['市（州）回流库', '部门 1 空间', '部门 N 空间', '清洗库']),
]
KUBIAO_NOTE = ['基础库：自然人（公民身份号码唯一标识）· 法人（统一社会信用代码）· 空间地理 · 信用 · 电子证照',
               '主题库：数字经济 · 一人一档 · 一企一档 · 实有地址 · 川渝协同',
               '专题库：天府交易 · 天府报表通；市（州）回流库按市州标识存储基础库数据',
               '数据模型：产业优势企业评估 · 园区建圈强链监测']
PLATFORMS = [
    ('国省数据登记平台协同服务', ['登记主体 / 申请 / 变更 / 确认单 / 公示',
                          '按国家接口标准异步同步',
                          '与国办目录治理级联、与国办数据共享']),
    ('数据可视化平台', ['工作台 · 编辑器 · 数据配置 · 素材中心',
                 '共享数据看板 · 融合服务态势',
                 '数据资源全景 · 运营驾驶舱']),
    ('隐私计算平台', ['加密状态下查询 / 统计 / 机器学习',
                '数据可用不可见',
                '支撑授权运营与融合分析']),
]
POOLS = [
    ('计算资源池', ['省级政务云计算服务', 'ACK 容器调度', 'Flink 实时 / MaxCompute 离线']),
    ('存储资源池', ['PolarDB / Redis', 'OSS 对象存储', 'SLS 日志存储']),
    ('网络资源池', ['信创政务外网区 / 互联网区', '政务外网 / 互联网', '数据高铁通道']),
    ('安全资源池', ['政务云安全服务', 'WAF · 堡垒机', '国密加密 · 密评']),
    ('灾备资源池', ['数据备份 · 灾备对接', '故障响应 ≤30 分钟', '可用性 ≥99.9%']),
]
STACK = [['PolarDB', 'Redis', 'SLS', 'ES', 'OSS'],
         ['Flink 实时计算', 'MaxCompute 离线', 'DataHub 消息队列', 'DataWorks'],
         ['ACK 容器调度', '国产信创数据库', '国产操作系统', '信创互联网区', '信创政务外网区']]
STACK_NOTE = ['部署：信创互联网区 / 信创政务外网区双区，ACK 主 / 非主集群',
              '专属云：川数硬件 · 联通软件 / 机房 · WAF · 堡垒机 · 国密加密 · 等保 / 密评 / 风险评估']


def sr(run, size, color, bold=False):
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
       anchor=MSO_ANCHOR.MIDDLE, ls=1.0):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = Inches(0.02)
    tf.margin_top = tf.margin_bottom = 0
    p = tf.paragraphs[0]; p.alignment = align; p.line_spacing = ls
    r = p.add_run(); r.text = text
    sr(r, size, color, bold)
    return box


def lines(slide, x, y, w, h, items, size=7, color=INK, ls=1.20, bullet=True,
          bcolor=RED):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.TOP
    tf.margin_left = tf.margin_right = Inches(0.02)
    tf.margin_top = tf.margin_bottom = 0
    for i, it in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.line_spacing = ls; p.space_after = Pt(0)
        pPr = p._p.get_or_add_pPr()
        pPr.set('marL', '91440'); pPr.set('indent', '-91440')
        if bullet:
            r = p.add_run(); r.text = '▪ '
            sr(r, size, bcolor, True)
        r2 = p.add_run(); r2.text = it
        sr(r2, size, color, False)
    return box


def sh(slide, kind, x, y, w, h, fill=None, line=None, lw=0.75, radius=None):
    s = slide.shapes.add_shape(kind, Inches(x), Inches(y), Inches(w), Inches(h))
    if radius is not None:
        try:
            s.adjustments[0] = radius
        except Exception:
            pass
    if fill is None:
        s.fill.background()
    else:
        s.fill.solid(); s.fill.fore_color.rgb = fill
    if line is None:
        s.line.fill.background()
    else:
        s.line.color.rgb = line; s.line.width = Pt(lw)
    s.text_frame.text = ''
    return s


def hline(slide, x0, x1, y, color=BORDER, w=0.75):
    ln = slide.shapes.add_connector(1, Inches(x0), Inches(y), Inches(x1), Inches(y))
    ln.line.color.rgb = color; ln.line.width = Pt(w)
    return ln


def card(slide, x, y, w, h, title, items, ts=9, bs=6.8, border=BORDER, bw=0.6):
    sh(slide, MSO_SHAPE.ROUNDED_RECTANGLE, x, y, w, h, WHITE, border, bw, 0.06)
    sh(slide, MSO_SHAPE.ROUNDED_RECTANGLE, x, y, w, 0.28, RED, None, radius=0.10)
    sh(slide, MSO_SHAPE.RECTANGLE, x, y + 0.17, w, 0.11, RED, None)
    tb(slide, x + 0.08, y, w - 0.16, 0.28, title, ts, WHITE, True)
    lines(slide, x + 0.08, y + 0.33, w - 0.16, h - 0.38, items, bs, INK, 1.22)


def build(slide):
    for s in list(slide.shapes):
        if s.shape_type == 13:
            blip = s._element.find('.//' + qn('a:blip'))
            if blip is not None:
                rid = blip.get(qn('r:embed'))
                if rid:
                    try:
                        slide.part.drop_rel(rid)
                    except Exception:
                        pass
        s._element.getparent().remove(s._element)

    tb(slide, 0.42, 0.22, 8.0, 0.50, '建设范围分项（2/2）', 26, RED_DEEP, True)
    slide.shapes.add_picture(LOGO, Inches(11.14), Inches(0.18), Inches(1.50), Inches(0.48))
    hline(slide, 0.42, 12.90, 0.94, RED, 1.5)

    # ══ 左栏 数据层
    LX, LW = 0.42, 4.20
    sh(slide, MSO_SHAPE.RECTANGLE, LX, 1.04, 0.055, 0.26, RED, None)
    tb(slide, LX + 0.12, 1.04, 2.0, 0.26, '数据层', 12, RED_DEEP, True)

    cw, ch = (LW - 0.10) / 2, 1.06
    for i, (t, items) in enumerate(CANG):
        c, r = i % 2, i // 2
        card(slide, LX + c * (cw + 0.10), 1.36 + r * (ch + 0.10), cw, ch, t, items, 8.5, 6.6)

    # 治理仓 · 库表构成
    ky = 1.36 + 2 * (ch + 0.10) + 0.06
    kh = 7.10 - ky
    sh(slide, MSO_SHAPE.ROUNDED_RECTANGLE, LX, ky, LW, kh, WHITE, BORDER, 0.6, 0.05)
    tb(slide, LX + 0.10, ky + 0.05, 2.4, 0.22, '治理仓 · 库表构成', 9.5, RED_DEEP, True)
    hline(slide, LX + 0.08, LX + LW - 0.08, ky + 0.28, RED, 0.9)
    ry = ky + 0.34
    for label, chips in KUBIAO:
        tb(slide, LX + 0.10, ry, 0.90, 0.20, label, 7, GRAY, True)
        cx = LX + 1.00
        for c in chips:
            wneed = 0.105 * len(c) + 0.16
            sh(slide, MSO_SHAPE.ROUNDED_RECTANGLE, cx, ry, wneed, 0.20,
               LIGHT_RED, None, radius=0.30)
            tb(slide, cx, ry, wneed, 0.20, c, 6.4, RED_DEEP, True, PP_ALIGN.CENTER)
            cx += wneed + 0.05
        ry += 0.27
    lines(slide, LX + 0.10, ry + 0.06, LW - 0.18, ky + kh - ry - 0.10,
          KUBIAO_NOTE, 6.6, INK, 1.25)

    # ══ 右栏 支撑层 / 基础层
    RX, RW = 4.84, 8.06
    tb(slide, RX, 1.04, RW, 0.26, '支撑层 · 三大平台　｜　基础层 · 五大资源池',
       12, RED_DEEP, True)
    hline(slide, RX, RX + RW, 1.32, RED, 1.2)

    pw = (RW - 2 * 0.12) / 3
    for i, (t, items) in enumerate(PLATFORMS):
        card(slide, RX + i * (pw + 0.12), 1.40, pw, 1.18, t, items, 8.5, 6.8)

    qw = (RW - 4 * 0.10) / 5
    for i, (t, items) in enumerate(POOLS):
        card(slide, RX + i * (qw + 0.10), 2.70, qw, 1.18, t, items, 7.5, 6.2)

    # 技术栈 · 信创要求
    sy = 4.00
    shh = 7.10 - sy
    sh(slide, MSO_SHAPE.ROUNDED_RECTANGLE, RX, sy, RW, shh, WHITE, BORDER, 0.6, 0.05)
    tb(slide, RX + 0.10, sy + 0.05, 3.0, 0.22, '技术栈 · 信创要求', 9.5, RED_DEEP, True)
    hline(slide, RX + 0.08, RX + RW - 0.08, sy + 0.28, RED, 0.9)
    ty = sy + 0.36
    for row in STACK:
        cx = RX + 0.12
        for c in row:
            wneed = 0.098 * len(c) + 0.20
            sh(slide, MSO_SHAPE.ROUNDED_RECTANGLE, cx, ty, wneed, 0.22,
               LIGHT_RED, None, radius=0.30)
            tb(slide, cx, ty, wneed, 0.22, c, 6.8, RED_DEEP, True, PP_ALIGN.CENTER)
            cx += wneed + 0.06
        ty += 0.30
    lines(slide, RX + 0.12, ty + 0.10, RW - 0.24, sy + shh - ty - 0.16,
          STACK_NOTE, 7, INK, 1.25)


def main():
    src, out = sys.argv[1], sys.argv[2]
    prs = Presentation(src)
    build(list(prs.slides)[7])
    print('P8 建设范围分项（2/2）：与 P7 同一套视觉语言，原生可编辑')
    prs.save(out)
    print(f'已保存 → {out}')


if __name__ == '__main__':
    main()
