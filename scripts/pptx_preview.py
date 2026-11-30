#!/opt/data/.venv/bin/python3
# -*- coding: utf-8 -*-
"""pptx → PNG 粗略预览器（无 soffice 时的替代方案）

本机没有 libreoffice/soffice，ppt/dpptx 无法转图。这个脚本用 PIL 从形状几何
直接画近似预览：背景、形状填充/描边、文本（字号/颜色/加粗/对齐/换行）、图片、表格。

够用来判断：文字墙有多密、有无重叠、字号是否偏小、配色是否统一、留白够不够。
不够精确的地方（不追求像素级还原）：阴影/渐变/艺术字/自动缩放/文本锚点微调。

用法：
    python3 pptx_preview.py <in.pptx> <outdir> [--width 1600] [--slides 1,3,5]
"""
import argparse
import io
import pathlib
import sys

from PIL import Image, ImageDraw, ImageFont
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE
from pptx.enum.text import PP_ALIGN
from pptx.util import Emu

FONT_CANDIDATES = [
    '/opt/data/home/.fonts/NotoSansCJKsc-Regular.otf',
    '/opt/data/home/.fonts/NotoSansCJKsc-Bold.otf',
    '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc',
    '/usr/share/fonts/opentype/noto/NotoSansSC-Regular.otf',
    '/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc',
    '/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc',
]
BOLD_CANDIDATES = [
    '/opt/data/home/.fonts/NotoSansCJKsc-Bold.otf',
    '/opt/data/home/.fonts/NotoSansCJKsc-Regular.otf',
    '/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc',
    '/usr/share/fonts/opentype/noto/NotoSansSC-Bold.otf',
    '/usr/share/fonts/truetype/noto/NotoSansCJK-Bold.ttc',
]

_font_cache = {}


def find_font(bold=False):
    cands = BOLD_CANDIDATES if bold else FONT_CANDIDATES
    for p in cands:
        if pathlib.Path(p).exists():
            return p
    for p in FONT_CANDIDATES:
        if pathlib.Path(p).exists():
            return p
    return None


def get_font(size_px, bold=False):
    key = (int(size_px), bold)
    if key in _font_cache:
        return _font_cache[key]
    path = find_font(bold)
    try:
        f = ImageFont.truetype(path, max(6, int(size_px)))
    except Exception:
        f = ImageFont.load_default()
    _font_cache[key] = f
    return f


def rgb_of(color_obj, default=None):
    try:
        if color_obj is None or color_obj.type is None:
            return default
        v = color_obj.rgb
        return (v[0], v[1], v[2])
    except Exception:
        return default


def text_width(s, font):
    try:
        return font.getlength(s)
    except Exception:
        return len(s) * font.size * 0.6


def wrap_cn(text, font, max_w):
    """按像素宽度折行，中文按字断、英文尽量按词断。"""
    if not text:
        return ['']
    lines, cur = [], ''
    for ch in text:
        trial = cur + ch
        if text_width(trial, font) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = ch
    if cur:
        lines.append(cur)
    return lines


def draw_text_frame(d, tf, box, scale):
    left, top, w, h = box
    if w <= 1:
        return
    # 收集行：(text, font, color, align, size_px, bold)
    rendered = []
    for para in tf.paragraphs:
        runs = [r for r in para.runs if (r.text or '').strip()] or list(para.runs)
        if not runs:
            rendered.append(None)
            continue
        size_pt = None
        color = (0, 0, 0)
        bold = False
        for r in runs:
            if r.font.size:
                size_pt = r.font.size.pt
                break
        if size_pt is None:
            for r in runs:
                if r.font.size:
                    size_pt = r.font.size.pt
                    break
        size_pt = size_pt or 12
        for r in runs:
            c = rgb_of(r.font.color, None)
            if c:
                color = c
                break
        bold = any(bool(r.font.bold) for r in runs)
        align = para.alignment
        text = ''.join((r.text or '') for r in runs)
        rendered.append((text, size_pt, color, align, bold))

    # 行高按最大字号
    sizes = [x[1] for x in rendered if x] or [12]
    base_px = sizes[0] * scale * 12700
    y = top
    for item in rendered:
        if item is None:
            y += base_px * 0.8
            continue
        text, size_pt, color, align, bold = item
        size_px = max(6, int(size_pt * 12700 * scale))
        font = get_font(size_px, bold)
        lh = int(size_px * 1.32)
        for ln in wrap_cn(text, font, w - 4):
            tw = text_width(ln, font)
            if align == PP_ALIGN.CENTER:
                x = left + (w - tw) / 2
            elif align == PP_ALIGN.RIGHT:
                x = left + w - tw
            else:
                x = left + 2
            if y + lh > top + h + lh:  # 溢出也画出来，方便看出溢出
                pass
            try:
                d.text((x, y), ln, font=font, fill=color)
            except Exception:
                pass
            y += lh


def draw_shape(d, sh, scale, imgdir):
    try:
        left = int(sh.left * scale) if sh.left is not None else 0
        top = int(sh.top * scale) if sh.top is not None else 0
        w = int(sh.width * scale) if sh.width is not None else 0
        h = int(sh.height * scale) if sh.height is not None else 0
    except Exception:
        return
    box = (left, top, w, h)
    st = sh.shape_type

    if st == MSO_SHAPE_TYPE.GROUP:
        for sub in sh.shapes:
            draw_shape(d, sub, scale, imgdir)
        return

    if st == MSO_SHAPE_TYPE.PICTURE:
        try:
            blob = sh.image.blob
            im = Image.open(io.BytesIO(blob)).convert('RGBA')
            im = im.resize((max(1, w), max(1, h)))
            d._image.paste(im, (left, top), im)
        except Exception:
            d.rectangle([left, top, left + w, top + h], outline=(180, 180, 180))
            d.text((left + 4, top + 4), '[img]', font=get_font(14), fill=(120, 120, 120))
        return

    if getattr(sh, 'has_table', False):
        try:
            tbl = sh.table
            rows, cols = len(tbl.rows), len(tbl.columns)
            # 🚨 原来这里用 h/rows、w/cols 均分，既不认逐行行高、也不认逐列列宽，
            #    单元格填充/字色/字号更是全部丢失 —— 结果设了 0.96in 的行看着和别的行一样高、
            #    表头浅底和隔行底纹完全看不见，表格页的样式根本没法核验。
            #    改成：按 tbl.rows[i].height / tbl.columns[j].width 真实比例切分，
            #    填充与边框从 tcPr 读，文字复用 draw_text_frame（带逐 run 字号配色）。
            from pptx.oxml.ns import qn as _qn
            tot_h = sum((r.height or 0) for r in tbl.rows) or 1
            tot_w = sum((c.width or 0) for c in tbl.columns) or 1
            ys = [top]
            for r in tbl.rows:
                ys.append(ys[-1] + (r.height or 0) / tot_h * h)
            xs = [left]
            for c in tbl.columns:
                xs.append(xs[-1] + (c.width or 0) / tot_w * w)

            def _edge(tcPr, tag):
                if tcPr is None:
                    return None, 0
                ln = tcPr.find(_qn(tag))
                if ln is None:
                    return None, 0
                wd = int(ln.get('w') or 0)
                sf = ln.find(_qn('a:solidFill'))
                if wd <= 0 or sf is None:
                    return None, 0
                s = sf.find(_qn('a:srgbClr'))
                if s is None:
                    return None, 0
                # 🚨 PIL 的 line(fill=) 不认不带 '#' 的十六进制串（'C00000' 会被当成颜色名报错），
                #    必须先转成 (r,g,b)。之前直接返回字符串，异常被外层 except 吞掉，
                #    结果只有第一个单元格被画出来。
                hexs = s.get('val')
                return tuple(int(hexs[k:k + 2], 16) for k in (0, 2, 4)), wd

            for i in range(rows):
                for j in range(cols):
                    x0, x1, y0, y1 = xs[j], xs[j + 1], ys[i], ys[i + 1]
                    try:
                        cell = tbl.cell(i, j)
                    except Exception:
                        continue
                    cfill = None
                    try:
                        if cell.fill.type is not None and int(cell.fill.type) == 1:
                            cfill = rgb_of(cell.fill.fore_color, None)
                    except Exception:
                        cfill = None
                    d.rectangle([x0, y0, x1, y1], fill=cfill)
                    tcPr = cell._tc.find(_qn('a:tcPr'))
                    for tag, seg in (('a:lnT', (x0, y0, x1, y0)), ('a:lnB', (x0, y1, x1, y1)),
                                     ('a:lnL', (x0, y0, x0, y1)), ('a:lnR', (x1, y0, x1, y1))):
                        col, wd = _edge(tcPr, tag)
                        if col:
                            d.line(seg, fill=col, width=max(1, int(wd / 6350)))
                    try:
                        if cell.text_frame.text.strip():
                            draw_text_frame(d, cell.text_frame,
                                            (x0, y0, x1 - x0, y1 - y0), scale)
                    except Exception:
                        pass
        except Exception:
            pass
        return

    # 自动形状 / 文本框 / 连接线
    # 🚨 .fore_color 在 _NoFill/_NoneFill 上会直接抛 TypeError，必须在取值处兜住，
    #    不能指望 rgb_of() 兜 —— 异常在实参求值阶段就发生了。
    fill = None
    try:
        if sh.fill.type is not None and int(sh.fill.type) == 1:  # MSO_FILL.SOLID
            fill = rgb_of(sh.fill.fore_color, None)
    except Exception:
        fill = None
    line_col = None
    try:
        if sh.line.fill.type is not None and int(sh.line.fill.type) == 1:
            line_col = rgb_of(sh.line.color, None)
    except Exception:
        line_col = None

    if w > 0 and h > 0:
        # 按自动图形类型画，否则圆形/齿轮/云全被画成方块，图标组合根本没法核验
        kind = None
        try:
            kind = str(sh.auto_shape_type) if sh.auto_shape_type is not None else None
        except Exception:
            kind = None
        try:
            if kind and 'OVAL' in kind:
                d.ellipse([left, top, left + w, top + h], fill=fill, outline=line_col)
            elif kind and ('ROUND' in kind):
                rad = max(1, min(w, h) // 6)
                d.rounded_rectangle([left, top, left + w, top + h], radius=rad,
                                    fill=fill, outline=line_col)
            elif kind and ('CLOUD' in kind or 'GEAR' in kind):
                d.ellipse([left, top, left + w, top + h], fill=fill, outline=line_col)
            elif fill or line_col:
                d.rectangle([left, top, left + w, top + h], fill=fill, outline=line_col)
        except Exception:
            if fill or line_col:
                d.rectangle([left, top, left + w, top + h], fill=fill, outline=line_col)
    if getattr(sh, 'has_text_frame', False):
        try:
            txt = sh.text_frame.text
        except Exception:
            txt = ''
        if txt.strip():
            draw_text_frame(d, sh.text_frame, box, scale)


def render(pptx_path, outdir, width=1600, only=None):
    pathlib.Path(outdir).mkdir(parents=True, exist_ok=True)
    prs = Presentation(pptx_path)
    scale = width / prs.slide_width
    height = int(prs.slide_height * scale)
    outs = []
    for i, slide in enumerate(prs.slides, 1):
        if only and i not in only:
            continue
        img = Image.new('RGB', (width, height), (255, 255, 255))
        d = ImageDraw.Draw(img)
        d._image = img.image if hasattr(img, 'image') else img
        # 背景
        try:
            bg = slide.background.fill
            c = rgb_of(bg.fore_color, (255, 255, 255))
            if c:
                d.rectangle([0, 0, width, height], fill=c)
        except Exception:
            pass
        for sh in slide.shapes:
            try:
                draw_shape(d, sh, scale, outdir)
            except Exception:
                continue
        out = pathlib.Path(outdir) / f'slide_{i:02d}.png'
        img.save(out)
        outs.append(str(out))
    return outs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('pptx')
    ap.add_argument('outdir')
    ap.add_argument('--width', type=int, default=1600)
    ap.add_argument('--slides', default='')
    a = ap.parse_args()
    only = {int(x) for x in a.slides.split(',') if x.strip()} if a.slides else None
    outs = render(a.pptx, a.outdir, a.width, only)
    print(f'渲染 {len(outs)} 页 → {a.outdir}')
    for o in outs:
        print(' ', o)


if __name__ == '__main__':
    main()
