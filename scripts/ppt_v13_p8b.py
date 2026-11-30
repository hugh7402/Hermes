#!/opt/data/.venv/bin/python3
# -*- coding: utf-8 -*-
"""P8 建设范围分项（2/2）—— 按 huajuan.ai 第二版参考稿的手法重画

参考稿手法（与「红框白底」不同）：
    1. 舍弃重边框，改用**实心红色块**承重：四仓用箭头形红块做标题、右上用红通栏做分区标题；
    2. 支撑层 / 基础层用**左侧竖红书签**（竖排白字）分类，卡片标题改成「红点 + 红字」；
    3. 库表构成用**浅粉大容器 + 白底胶囊**，形成凹槽/抽屉的层次感；
    4. 技术栈用胶囊标签矩阵；
    5. 四仓 1 行 4 列横排，箭头向右暗示数据层层递进。

用法：python3 ppt_v13_p8b.py <输入.pptx> <输出.pptx>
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
BORDER = RGBColor(0xE4, 0xE4, 0xE4)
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
KUBIAO = [('基础库 5 个', ['自然人', '法人', '空间地理', '信用', '电子证照']),
          ('主题库 5 个', ['数字经济', '一人一档', '一企一档', '实有地址', '川渝协同']),
          ('专题库 2 个', ['天府交易', '天府报表通']),
          ('回流 / 部门仓', ['市（州）回流库', '部门 1 空间', '部门 N 空间', '清洗库'])]
KUBIAO_NOTE = ['基础库：自然人（公民身份号码唯一标识）· 法人（统一社会信用代码）· 空间地理 · 信用 · 电子证照',
               '主题库：数字经济 · 一人一档 · 一企一档 · 实有地址 · 川渝协同',
               '专题库：天府交易 · 天府报表通；市（州）回流库按市州标识存储基础库数据',
               '数据模型：产业优势企业评估 · 园区建圈强链监测']
PLATFORMS = [
    ('国省数据登记平台协同服务', ['登记主体 / 申请 / 变更 / 确认单 / 公示',
                          '按国家接口标准异步同步', '与国办目录治理级联、与国办数据共享']),
    ('数据可视化平台', ['工作台 · 编辑器 · 数据配置 · 素材中心',
                 '共享数据看板 · 融合服务态势', '数据资源全景 · 运营驾驶舱']),
    ('隐私计算平台', ['加密状态下查询 / 统计 / 机器学习', '数据可用不可见', '支撑授权运营与融合分析']),
]
POOLS = [('计算资源池', ['省级政务云计算服务', 'ACK 容器调度', 'Flink 实时 / MaxCompute 离线']),
         ('存储资源池', ['PolarDB / Redis', 'OSS 对象存储', 'SLS 日志存储']),
         ('网络资源池', ['信创政务外网区 / 互联网区', '政务外网 / 互联网', '数据高铁通道']),
         ('安全资源池', ['政务云安全服务', 'WAF · 堡垒机', '国密加密 · 密评']),
         ('灾备资源池', ['数据备份 · 灾备对接', '故障响应 ≤30 分钟', '可用性 ≥99.9%'])]
STACK = [['PolarDB', 'Redis', 'SLS', 'ES', 'OSS'],
         ['Flink 实时计算', 'MaxCompute 离线', 'DataHub 消息队列', 'DataWorks'],
         ['ACK 容器调度', '国产信创数据库', '国产操作系统', '信创互联网区', '信创政务外网区']]
STACK_NOTE = ['▪ 部署：信创互联网区 / 信创政务外网区双区，ACK 主 / 非主集群',
              '▪ 专属云：川数硬件 · 联通软件 / 机房 · WAF · 堡垒机 · 国密加密 · 等保 / 密评 / 风险评估']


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
       anchor=MSO_ANCHOR.MIDDLE, ls=1.0, vert=False):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = Inches(0.02)
    tf.margin_top = tf.margin_bottom = 0
    p = tf.paragraphs[0]; p.alignment = align; p.line_spacing = ls
    r = p.add_run(); r.text = text
    sr(r, size, color, bold)
    if vert:
        tf._txBody.find(qn('a:bodyPr')).set('vert', 'eaVert')
    return box


def lines(slide, x, y, w, h, items, size=6.6, color=INK, ls=1.22, bullet=True):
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
        pPr.set('marL', '82296'); pPr.set('indent', '-82296')
        if bullet:
            r = p.add_run(); r.text = '▪ '
            sr(r, size, RED, True)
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


def pill(slide, x, y, w, h, text, size=6.4, fill=LIGHT_RED, color=RED_DEEP, bold=True):
    sh(slide, MSO_SHAPE.ROUNDED_RECTANGLE, x, y, w, h, fill, None, radius=0.32)
    tb(slide, x, y, w, h, text, size, color, bold, PP_ALIGN.CENTER)


def xcard(slide, x, y, w, h, title, items, ts=8.5, bs=6.4):
    """支撑层/基础层卡片：白底淡边 + 红点 + 红字标题。"""
    sh(slide, MSO_SHAPE.ROUNDED_RECTANGLE, x, y, w, h, WHITE, BORDER, 0.6, 0.08)
    sh(slide, MSO_SHAPE.OVAL, x + 0.10, y + 0.115, 0.10, 0.10, RED, None)
    tb(slide, x + 0.25, y + 0.05, w - 0.33, 0.24, title, ts, RED_DEEP, True)
    lines(slide, x + 0.10, y + 0.32, w - 0.18, h - 0.38, items, bs, INK, 1.22)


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
    LX, LW = 0.42, 4.48
    sh(slide, MSO_SHAPE.RECTANGLE, LX, 1.04, 0.055, 0.24, RED, None)
    tb(slide, LX + 0.12, 1.04, 2.0, 0.24, '数据层', 11.5, RED_DEEP, True)

    # 四仓 1 行 4 列：箭头形红色标题块，向右暗示数据递进
    n = len(CANG)
    cw = (LW - (n - 1) * 0.09) / n
    for i, (t, items) in enumerate(CANG):
        x = LX + i * (cw + 0.09)
        y = 1.34
        sh(slide, MSO_SHAPE.PENTAGON, x, y, cw, 0.26, RED, None)
        tb(slide, x + 0.04, y, cw - 0.16, 0.26, t, 8.5, WHITE, True, PP_ALIGN.CENTER)
        lines(slide, x + 0.02, y + 0.31, cw - 0.04, 1.10, items, 6.4, INK, 1.28)

    # 治理仓 · 库表构成：浅粉大容器 + 白底胶囊（凹槽感）
    ky, kh = 2.86, 7.10 - 2.86
    sh(slide, MSO_SHAPE.ROUNDED_RECTANGLE, LX, ky, LW, kh, BAND, None, radius=0.05)
    tb(slide, LX + 0.12, ky + 0.06, 2.4, 0.24, '治理仓 · 库表构成', 9.5, RED_DEEP, True)
    hline(slide, LX + 0.10, LX + LW - 0.10, ky + 0.32, RED, 1.0)
    ry = ky + 0.40
    for label, chips in KUBIAO:
        tb(slide, LX + 0.12, ry, 0.82, 0.20, label, 6.8, GRAY, True)
        cx = LX + 0.98
        for c in chips:
            wneed = 0.098 * len(c) + 0.17
            pill(slide, cx, ry, wneed, 0.20, c, 6.3, WHITE, RED_DEEP)
            cx += wneed + 0.05
        ry += 0.28
    lines(slide, LX + 0.12, ry + 0.10, LW - 0.22, ky + kh - ry - 0.16,
          KUBIAO_NOTE, 6.4, INK, 1.28)

    # ══ 右栏：红通栏分区标题 + 书签式分类
    RX, RW = 5.10, 7.80
    sh(slide, MSO_SHAPE.ROUNDED_RECTANGLE, RX, 1.04, RW, 0.34, RED, None, radius=0.12)
    tb(slide, RX + 0.16, 1.04, RW - 0.30, 0.34,
       '支撑层 · 三大平台　｜　基础层 · 五大资源池', 11, WHITE, True)

    # 支撑层：左书签 + 3 卡
    by, bh = 1.48, 1.16
    sh(slide, MSO_SHAPE.ROUNDED_RECTANGLE, RX, by, 0.28, bh, RED, None, radius=0.20)
    tb(slide, RX, by, 0.28, bh, '支撑层', 9, WHITE, True, PP_ALIGN.CENTER, vert=True)
    px = RX + 0.40
    pw = (RX + RW - px - 2 * 0.10) / 3
    for i, (t, items) in enumerate(PLATFORMS):
        xcard(slide, px + i * (pw + 0.10), by, pw, bh, t, items, 8.2, 6.3)

    # 基础层：左书签 + 5 卡
    qy, qh = 2.74, 1.16
    sh(slide, MSO_SHAPE.ROUNDED_RECTANGLE, RX, qy, 0.28, qh, RED, None, radius=0.20)
    tb(slide, RX, qy, 0.28, qh, '基础层', 9, WHITE, True, PP_ALIGN.CENTER, vert=True)
    qw = (RX + RW - px - 4 * 0.08) / 5
    for i, (t, items) in enumerate(POOLS):
        xcard(slide, px + i * (qw + 0.08), qy, qw, qh, t, items, 7.2, 5.9)

    # 技术栈 · 信创要求
    sy = 4.00
    tb(slide, RX, sy, 4.0, 0.28, '技术栈 · 信创要求', 11.5, RED_DEEP, True)
    hline(slide, RX, RX + RW, sy + 0.30, RED, 1.2)
    ty = sy + 0.40
    for row in STACK:
        cx = RX
        for c in row:
            wneed = 0.094 * len(c) + 0.22
            pill(slide, cx, ty, wneed, 0.24, c, 7, LIGHT_RED, RED_DEEP)
            cx += wneed + 0.07
        ty += 0.32
    sh(slide, MSO_SHAPE.ROUNDED_RECTANGLE, RX, ty + 0.06, RW, 7.10 - ty - 0.06,
       BAND, None, radius=0.06)
    lines(slide, RX + 0.14, ty + 0.14, RW - 0.28, 7.10 - ty - 0.22, STACK_NOTE, 7, INK, 1.30)
    # 去掉多余项目符号（说明行本身带 ▪）
    for shp in list(slide.shapes)[-1:]:
        pass


def main():
    src, out = sys.argv[1], sys.argv[2]
    prs = Presentation(src)
    build(list(prs.slides)[7])
    print('P8 按参考稿重画：箭头形仓标题 + 书签式分类 + 胶囊标签 + 红通栏')
    prs.save(out)
    print(f'已保存 → {out}')


if __name__ == '__main__':
    main()
