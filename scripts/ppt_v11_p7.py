#!/opt/data/.venv/bin/python3
# -*- coding: utf-8 -*-
"""P7 建设范围分项（1/2）—— 按 huajuan.ai 参考稿重画为原生可编辑

参考稿与自己旧版的关键差别（也是它好看的原因）：
    右栏是**红色细边框 + 内部白底**，旧版是整块实心红底配白字 —— 红底压死一切。
    红色只做：外框线、卡片标题条底、编号块、流程箭头、指标数字；内容区一律白底深灰字。
    浅粉只做：流程箭头、字段标签胶囊、指标条底、统一支撑框。

用法：python3 ppt_v11_p7.py <输入.pptx> <输出.pptx>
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

PORTALS = [
    ('政务数据服务门户', ['找数 · 看数 · 申数 · 用数 · 评数全流程服务',
                    '共享数据看板 · 数据资源 · 融合服务 · 典型案例',
                    '成德眉资 / 五大经济区数据共享专区',
                    '统一认证接入 · 全局搜索 · 消息通知']),
    ('开放门户', ['面向社会开放主渠道，电脑端 + 移动端（H5）',
              '开放目录 · 数据应用 · 互动交流',
              '川渝数据开放协同专区 · 数据要素×大赛',
              '市（州）站点跳转 · 用户体系互认 · 无障碍服务']),
    ('登记门户', ['公共数据资源登记 · 登记公示 · 登记查询',
              '登记主体 / 申请 / 变更 / 确认单 / 对账',
              '对接国家数据资源登记平台',
              '登记审核 · 登记变更 · 登记对账']),
    ('授权运营管理门户', ['公共数据授权运营业务统一管理',
                   '授权申请审核 · 运营机构管理 · 运营监管',
                   '对接公共数据授权运营平台',
                   '运营机构 / 数据企业 / 川商通协同']),
]
WORKBENCH = ['子系统统一接入注册 · 用户与权限集中同步', '接入审核 · 同步状态监控 · 消息通知']
SUPPORT = ['统一身份认证：个人 / 法人用户 · 多因子认证 · 国密加密',
           '统一门户能力：全局搜索 · 服务目录 · 消息通知 · 推荐目录']
FLOW = ['供需对接', '编目', '归集', '治理', '共享', '开放', '授权运营']
DOMAINS = [
    ('01', '汇聚治理', ['数据编目', '一数一源', '数据质量评估', '数据归集', '数据高铁', '模型管理'],
     ['数据编目：目录编制 · 目录审核 · 目录级联',
      '一数一源：责任确认 · 标准治理落地',
      '数据质量评估：标准 / 质量模型 / 质量管理，规则 · 报告 · 整改闭环',
      '数据归集 / 数据高铁：全量 ≥6000 条/s、增量 ≥1200 条/s',
      '模型管理：正向 / 逆向建模 · 模型物化']),
    ('02', '服务应用', ['数据供需对接', '数据共享', '决策支撑', '电子证照', '数据服务管理', '应用服务', '数据融合分析'],
     ['数据共享：授权码授权 · 省市交换 · 跨层级共享 · 合规督导',
      '数据供需对接：需求提交 · 供需磋商 · 跟踪处理',
      '数据服务管理：API 配置 · 注册发布 · 网关限流熔断',
      '数据融合分析：多源接入 · 可视化加工 · 调度 · 稽核',
      '电子证照 · 决策支撑 · 应用服务']),
    ('03', '开发利用', ['数据资源调查', '数据开放', '数据登记', '授权运营管理'],
     ['数据开放：资源管理 · 开放网关 · 风险管理 · 安全环境',
      '数据登记：资源登记 · 登记公示 · 国省协同',
      '授权运营管理：申请审核 · 运营机构管理 · 运营监管',
      '数据资源调查：汇总上报',
      '数据企业入库登记']),
]
MONITOR = [('数据全景地图', '数据资源全景 · 运营驾驶舱'),
           ('全链数据血缘', '元模型 · 元数据采集 · 血缘 / 影响分析'),
           ('监控管理', '数据通道 / 接口调用 / 任务告警'),
           ('系统管理', '子系统接入注册 · 日志工单审计 · 国家平台协同')]
KPI = ['可用性 ≥99.9%', '活跃并发 ≥200', '查询接口 ≥150 TPS', '单库 ≥1000 万条']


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
    p = tf.paragraphs[0]
    p.alignment = align
    p.line_spacing = ls
    r = p.add_run(); r.text = text
    sr(r, size, color, bold)
    return box


def lines(slide, x, y, w, h, items, size=7, color=INK, ls=1.15, bullet=True):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.TOP
    tf.margin_left = tf.margin_right = Inches(0.02)
    tf.margin_top = tf.margin_bottom = 0
    for i, it in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.line_spacing = ls
        p.space_after = Pt(0)
        pPr = p._p.get_or_add_pPr()
        pPr.set('marL', '91440'); pPr.set('indent', '-91440')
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


def portal_card(slide, x, y, w, h, title, items):
    sh(slide, MSO_SHAPE.ROUNDED_RECTANGLE, x, y, w, h, WHITE, BORDER, 0.6, 0.06)
    sh(slide, MSO_SHAPE.ROUNDED_RECTANGLE, x, y, w, 0.30, RED, None, radius=0.10)
    sh(slide, MSO_SHAPE.RECTANGLE, x, y + 0.18, w, 0.12, RED, None)
    tb(slide, x + 0.08, y, w - 0.16, 0.30, title, 9, WHITE, True)
    lines(slide, x + 0.08, y + 0.36, w - 0.16, h - 0.42, items, 6.8, INK, 1.20)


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

    # ── 页眉
    tb(slide, 0.42, 0.22, 8.0, 0.50, '建设范围分项（1/2）', 26, RED_DEEP, True)
    slide.shapes.add_picture(LOGO, Inches(11.14), Inches(0.18), Inches(1.50), Inches(0.48))
    hline(slide, 0.42, 12.90, 0.94, RED, 1.5)

    # ══ 左栏 用户层
    LX, LW = 0.42, 4.18
    sh(slide, MSO_SHAPE.RECTANGLE, LX, 1.04, 0.055, 0.26, RED, None)
    tb(slide, LX + 0.12, 1.04, 2.0, 0.26, '用户层', 12, RED_DEEP, True)

    cw, ch = (LW - 0.10) / 2, 1.90
    for i, (t, items) in enumerate(PORTALS):
        c, r = i % 2, i // 2
        portal_card(slide, LX + c * (cw + 0.10), 1.38 + r * (ch + 0.10), cw, ch, t, items)

    # 05 工作台
    wy = 1.38 + 2 * (ch + 0.10)
    sh(slide, MSO_SHAPE.ROUNDED_RECTANGLE, LX, wy, LW, 0.92, WHITE, RED, 0.9, 0.08)
    sh(slide, MSO_SHAPE.ROUNDED_RECTANGLE, LX + 0.08, wy + 0.12, 0.42, 0.26, RED, None, radius=0.18)
    tb(slide, LX + 0.08, wy + 0.12, 0.42, 0.26, '05', 10, WHITE, True, PP_ALIGN.CENTER)
    tb(slide, LX + 0.58, wy + 0.06, LW - 0.68, 0.22, '数据资源系统工作台', 9.5, RED_DEEP, True)
    tb(slide, LX + 0.58, wy + 0.28, LW - 0.68, 0.20,
       '编目 · 归集 · 共享 · 开放 · 登记统一操作台', 6.8, GRAY, False)
    lines(slide, LX + 0.10, wy + 0.50, LW - 0.20, 0.40, WORKBENCH, 6.8, INK, 1.15)

    # 统一支撑
    sy = wy + 0.96
    sh(slide, MSO_SHAPE.ROUNDED_RECTANGLE, LX, sy, LW, 0.92, BAND, BORDER, 0.6, 0.08)
    tb(slide, LX + 0.10, sy + 0.05, 1.4, 0.20, '统一支撑', 9, RED_DEEP, True)
    lines(slide, LX + 0.10, sy + 0.26, LW - 0.20, 0.60, SUPPORT, 6.8, INK, 1.20)

    # ══ 右栏 应用层
    RX, RW = 4.84, 8.06
    sh(slide, MSO_SHAPE.ROUNDED_RECTANGLE, RX, 1.04, RW, 5.96, WHITE, RED, 1.0, 0.03)
    tb(slide, RX + 0.16, 1.08, RW - 0.32, 0.28,
       '应用层 · 数据管理周期三大应用域 + 运行监控', 11.5, RED_DEEP, True)
    hline(slide, RX + 0.10, RX + RW - 0.10, 1.38, RED, 0.9)

    # 流程箭头
    fx, fw, fy, fh = RX + 0.16, (RW - 0.32) / len(FLOW), 1.46, 0.28
    for i, t in enumerate(FLOW):
        ch_shape = sh(slide, MSO_SHAPE.CHEVRON, fx + i * fw, fy, fw - 0.02, fh,
                      LIGHT_RED, None)
        tf = ch_shape.text_frame
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
        p = tf.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
        r = p.add_run(); r.text = t
        sr(r, 7.5, RED_DEEP, True)

    # 三大应用域
    dx0, dw, dgap = RX + 0.16, 2.54, 0.11
    dy0, dh = 1.82, 2.92
    for i, (num, name, tags, body) in enumerate(DOMAINS):
        x = dx0 + i * (dw + dgap)
        sh(slide, MSO_SHAPE.ROUNDED_RECTANGLE, x, dy0, dw, dh, WHITE, BORDER, 0.6, 0.05)
        sh(slide, MSO_SHAPE.ROUNDED_RECTANGLE, x + 0.08, dy0 + 0.08, 0.30, 0.22,
           RED, None, radius=0.20)
        tb(slide, x + 0.08, dy0 + 0.08, 0.30, 0.22, num, 8.5, WHITE, True, PP_ALIGN.CENTER)
        tb(slide, x + 0.44, dy0 + 0.06, dw - 0.52, 0.26, name, 10.5, RED_DEEP, True)
        # 字段标签胶囊
        tx, ty, tw_max = x + 0.08, dy0 + 0.40, dw - 0.16
        cx, cy = tx, ty
        for tg in tags:
            wneed = 0.11 * len(tg) + 0.14
            if cx + wneed > tx + tw_max:
                cx = tx; cy += 0.24
            sh(slide, MSO_SHAPE.ROUNDED_RECTANGLE, cx, cy, wneed, 0.20, BAND, None, radius=0.30)
            tb(slide, cx, cy, wneed, 0.20, tg, 6.8, RED_DEEP, True, PP_ALIGN.CENTER)
            cx += wneed + 0.05
        body_y = cy + 0.28
        lines(slide, x + 0.08, body_y, dw - 0.16, dy0 + dh - body_y - 0.06,
              body, 7.2, INK, 1.25)

    # 04 运行监控
    my, mh = 4.84, 1.62
    sh(slide, MSO_SHAPE.ROUNDED_RECTANGLE, dx0, my, 3 * dw + 2 * dgap, mh, BAND, BORDER, 0.6, 0.05)
    sh(slide, MSO_SHAPE.ROUNDED_RECTANGLE, dx0 + 0.08, my + 0.10, 0.30, 0.22, RED, None, radius=0.20)
    tb(slide, dx0 + 0.08, my + 0.10, 0.30, 0.22, '04', 8.5, WHITE, True, PP_ALIGN.CENTER)
    tb(slide, dx0 + 0.44, my + 0.08, 1.6, 0.26, '运行监控', 10.5, RED_DEEP, True)
    mw = (3 * dw + 2 * dgap - 0.24 - 3 * 0.08) / 4
    for i, (nm, desc) in enumerate(MONITOR):
        x = dx0 + 0.12 + i * (mw + 0.08)
        sh(slide, MSO_SHAPE.ROUNDED_RECTANGLE, x, my + 0.40, mw, mh - 0.50, WHITE, BORDER, 0.5, 0.08)
        tb(slide, x + 0.06, my + 0.42, mw - 0.12, 0.18, nm, 7.5, RED_DEEP, True, PP_ALIGN.LEFT)
        tb(slide, x + 0.06, my + 0.62, mw - 0.12, mh - 0.72, desc, 6.6, GRAY, False,
           PP_ALIGN.LEFT, MSO_ANCHOR.TOP, 1.15)

    # 指标条
    ky = my + mh + 0.10
    sh(slide, MSO_SHAPE.ROUNDED_RECTANGLE, dx0, ky, 3 * dw + 2 * dgap, 0.38, BAND, RED, 0.8, 0.20)
    kw = (3 * dw + 2 * dgap) / 4
    for i, t in enumerate(KPI):
        tb(slide, dx0 + i * kw, ky, kw, 0.38, t, 8, RED_DEEP, True, PP_ALIGN.CENTER)


def main():
    src, out = sys.argv[1], sys.argv[2]
    prs = Presentation(src)
    build(list(prs.slides)[6])
    print('P7 建设范围分项（1/2）：红色外框+白底内容，原生可编辑')
    prs.save(out)
    print(f'已保存 → {out}')


if __name__ == '__main__':
    main()
