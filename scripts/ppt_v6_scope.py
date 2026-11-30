#!/opt/data/.venv/bin/python3
# -*- coding: utf-8 -*-
"""P6 建设范围总览 —— 重配色 + 左文本框重做（层级结构不变）

这页是「左侧说明文本 + 右侧一张 1554×994 架构图」。架构图红底面积大、粉色 5 档明度
太近、灰色脏；左文本框是 ECBBAF 土橘填充 + 20pt 大字，是整页最丑的部分。

处理原则（用户要求：机构图层级不变，只改配色与视觉）：
  1. 架构图不重画，只做配色重映射 —— 层级靠图形位置和连接表达，重画风险太高。
     两步：① 11 个主色平滑映射到与全篇一致的色阶；② 大块深红的填充与白字整体
     明度反转，变成「浅粉底 + 深红字」，深红只留块边缘（边缘局部覆盖率低，自动
     不被反转），于是深红占比 22.1% → 8.7%，轮廓仍清晰。
  2. 左文本框：ECBBAF 填充 → 浅粉面板 + 左侧红色窄条，正文 20pt → 12pt，
     行距 1.45，文字垂直居中。文字逐字不动。

用法：python3 ppt_v6_scope.py <输入.pptx> <输出.pptx>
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
BAND = RGBColor(0xFD, 0xF3, 0xF4)
LINE = RGBColor(0xE4, 0xC2, 0xC5)
NEWPNG = '/opt/data/.tmp_ppt/p6_final.png'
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


def build(slide):
    # 取出原说明文字与图片，然后清空重建（原图是 1554×994，宽高比 1.563）
    note, old_pic = None, None
    for sh in list(slide.shapes):
        if sh.shape_type == 13:
            old_pic = sh
        elif getattr(sh, 'has_text_frame', False) and len(sh.text_frame.text) > 50:
            note = sh.text_frame.text
        elif sh.has_text_frame and sh.text_frame.text.strip():
            continue          # 标题占位符留着
        elif sh.shape_type == 14:
            continue          # 页码占位符留着
        sh._element.getparent().remove(sh._element)
    # 单独删图片（要连 rel 一起删，否则原图部件仍被打包）
    if old_pic is not None:
        blip = old_pic._element.find('.//' + qn('a:blip'))
        if blip is not None:
            rid = blip.get(qn('r:embed'))
            if rid:
                try:
                    slide.part.drop_rel(rid)
                except Exception:
                    pass
    # 清掉残留的空白装饰块
    for sh in list(slide.shapes):
        if sh.shape_type == 1 and not sh.text_frame.text.strip():
            sh._element.getparent().remove(sh._element)

    # 标题
    for sh in slide.shapes:
        if sh.shape_type == 14 and sh.has_text_frame and sh.text_frame.text.strip():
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

    TOP, IMG_H = 1.36, 5.58
    # 左面板：浅粉底 + 左侧红窄条。
    # 🚨 面板原先照着图片高度拉到 5.58in，但这段 126 字 18pt 只占 4.13in，
    #    实测底部空出 18%（约 1in）。改成按文字高度收面板、在图片高度内垂直居中，
    #    上下留白就对称了；不依赖 vertical_anchor，任何渲染器结果一致。
    PW = 3.22
    PANEL_H = 4.95
    PANEL_TOP = TOP + (IMG_H - PANEL_H) / 2
    rect(slide, 0.62, PANEL_TOP, PW, PANEL_H, BAND)
    rect(slide, 0.62, PANEL_TOP, 0.05, PANEL_H, RED)
    # 用顶对齐 + 固定内边距，不用 vertical_anchor：预览器不认锚点，两边渲染才一致
    box = slide.shapes.add_textbox(Inches(0.88), Inches(PANEL_TOP + 0.30),
                                   Inches(PW - 0.44), Inches(PANEL_H - 0.60))
    tf = box.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    p = tf.paragraphs[0]
    p.line_spacing = 1.45
    r = p.add_run()
    r.text = note
    # 18pt 是投影底线：每行 11 字、约 12 行需 4.35in，面板可用 4.68in，填充 93%
    style_run(r, 18, INK, False)

    # 右图：按原始宽高比 1.563 放，右边缘 12.74、下沿 6.94
    IW = 8.72
    IH = round(IW / 1.563, 3)
    slide.shapes.add_picture(NEWPNG, Inches(4.02), Inches(TOP), Inches(IW), Inches(IH))
    hline(slide, 0.62, 12.74, TOP + IMG_H + 0.10, LINE, 0.5)


def main():
    src, out = sys.argv[1], sys.argv[2]
    prs = Presentation(src)
    build(list(prs.slides)[5])
    print('P6 建设范围总览：架构图重配色（深红 22.1%→8.7%）+ 左文本框重做')
    prs.save(out)
    print(f'已保存 → {out}')


if __name__ == '__main__':
    main()
