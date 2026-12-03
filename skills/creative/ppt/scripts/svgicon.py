#!/opt/data/.venv/bin/python3
# -*- coding: utf-8 -*-
"""svgicon.py —— 把 Lucide / Tabler 的线描 SVG 转成 PowerPoint 原生形状。

为什么不用图片：
  PNG 放大就糊、且不能在 PowerPoint 里改颜色；SVG 原生嵌入要 2016+ 才有。
  本模块把 SVG 的描边路径解析成 <a:custGeom> + <a:ln> 描边，
  一个图标 = 一个形状，双击就能改颜色和线宽，PICTURE 计数保持 0。

用法：
    from svgicon import add_icon
    add_icon(sl, x=1.0, y=2.0, size=0.32, name='database', color=RGBColor(0xBC,0x42,0x42))
"""
import math
import os
import re

from lxml import etree
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt

A = 'http://schemas.openxmlformats.org/drawingml/2006/main'
_TP = '/opt/data/ppt-master-repo/ppt-master-main/skills/ppt-master/templates/icons'
LIBS = {
    'lucide': '/opt/data/cache/icons/lucide/icons',   # 1544 线描（项目常用）
    'tabler': _TP + '/tabler-outline',                # 5039 线描
    'tabler-filled': _TP + '/tabler-filled',          # 1053 实心
    'phosphor': _TP + '/phosphor-duotone',            # 1248 双色调
    'chunk': _TP + '/chunk-filled',                   #  640 实心几何
    'brand': _TP + '/simple-icons',                   # 3651 品牌 logo
}

# ─────────────── SVG 元素解析：统一产出「子路径」列表 ───────────────
# 子路径 = {'cmds': [('M',(x,y)),('L',(x,y)),('C',(x1,y1,x2,y2,x,y)),...], 'closed': bool}
#           坐标全部是 viewBox 坐标系


def _tok(d):
    """把 path d 拆成 (命令, [数值...]) 序列，支持相对/绝对与隐式重复。"""
    out = []
    for m in re.finditer(r'([MmLlHhVvCcSsQqTtAaZz])([^MmLlHhVvCcSsQqTtAaZz]*)', d):
        cmd = m.group(1)
        nums = [float(x) for x in re.findall(r'-?\d*\.?\d+(?:[eE][-+]?\d+)?', m.group(2))]
        if not nums and cmd.upper() not in ('Z',):
            continue
        out.append((cmd, nums))
    return out


def _arc_to_beziers(x1, y1, rx, ry, phi, large, sweep, x2, y2):
    """SVG 椭圆弧 → 三次贝塞尔段列表（W3C 实现说明附录 F.6）。"""
    if rx == 0 or ry == 0:
        return [('L', (x2, y2))]
    phi = math.radians(phi)
    cphi, sphi = math.cos(phi), math.sin(phi)
    dx2, dy2 = (x1 - x2) / 2.0, (y1 - y2) / 2.0
    x1p = cphi * dx2 + sphi * dy2
    y1p = -sphi * dx2 + cphi * dy2
    rx, ry = abs(rx), abs(ry)
    lam = (x1p ** 2) / (rx ** 2) + (y1p ** 2) / (ry ** 2)
    if lam > 1:
        s = math.sqrt(lam)
        rx *= s
        ry *= s
    num = rx * rx * ry * ry - rx * rx * y1p * y1p - ry * ry * x1p * x1p
    den = rx * rx * y1p * y1p + ry * ry * x1p * x1p
    co = math.sqrt(max(0.0, num / den)) if den else 0.0
    if large == sweep:
        co = -co
    cxp = co * rx * y1p / ry
    cyp = -co * ry * x1p / rx
    cx = cphi * cxp - sphi * cyp + (x1 + x2) / 2.0
    cy = sphi * cxp + cphi * cyp + (y1 + y2) / 2.0

    def ang(ux, uy, vx, vy):
        dot = ux * vx + uy * vy
        n = math.hypot(ux, uy) * math.hypot(vx, vy)
        if n == 0:
            return 0.0
        a = math.acos(max(-1.0, min(1.0, dot / n)))
        return -a if (ux * vy - uy * vx) < 0 else a

    th1 = ang(1, 0, (x1p - cxp) / rx, (y1p - cyp) / ry)
    dth = ang((x1p - cxp) / rx, (y1p - cyp) / ry, (-x1p - cxp) / rx, (-y1p - cyp) / ry)
    if not sweep and dth > 0:
        dth -= 2 * math.pi
    elif sweep and dth < 0:
        dth += 2 * math.pi
    nseg = max(1, int(math.ceil(abs(dth) / (math.pi / 2))))
    delta = dth / nseg
    t = 4.0 / 3.0 * math.tan(delta / 4.0)
    segs = []
    for i in range(nseg):
        a1 = th1 + i * delta
        a2 = a1 + delta
        c1, s1, c2, s2 = math.cos(a1), math.sin(a1), math.cos(a2), math.sin(a2)
        e1x, e1y = c1 - t * s1, s1 + t * c1
        e2x, e2y = c2 + t * s2, s2 - t * c2
        p0 = (cx + rx * cphi * c1 - ry * sphi * s1, cy + rx * sphi * c1 + ry * cphi * s1)
        p1 = (cx + rx * cphi * e1x - ry * sphi * e1y, cy + rx * sphi * e1x + ry * cphi * e1y)
        p2 = (cx + rx * cphi * e2x - ry * sphi * e2y, cy + rx * sphi * e2x + ry * cphi * e2y)
        p3 = (cx + rx * cphi * c2 - ry * sphi * s2, cy + rx * sphi * c2 + ry * cphi * s2)
        segs.append(('C', (p1[0], p1[1], p2[0], p2[1], p3[0], p3[1])))
    return segs


def parse_path(d):
    """path d → 子路径列表。"""
    subs, cur, cx, cy = [], None, 0.0, 0.0
    sx = sy = 0.0            # 当前子路径起点
    px = py = 0.0            # 上一控制点（S/T 用）
    prev = ''
    for cmd, nums in _tok(d):
        up = cmd.upper()
        rel = cmd.islower()
        i = 0
        if up == 'Z':
            if cur is not None:
                cur['closed'] = True
                subs.append(cur)
            cur, cx, cy = None, sx, sy
            prev = 'Z'
            continue
        if up == 'M':
            while i + 1 < len(nums) + 1 and i + 1 <= len(nums) - 1 or i == 0:
                if i + 1 >= len(nums) + 1:
                    break
                nx, ny = nums[i], nums[i + 1]
                if rel:
                    nx += cx; ny += cy
                if i == 0:
                    if cur is not None:
                        subs.append(cur)
                    cur = {'cmds': [('M', (nx, ny))], 'closed': False}
                    sx, sy = nx, ny
                else:
                    cur['cmds'].append(('L', (nx, ny)))
                cx, cy = nx, ny
                i += 2
                if i >= len(nums):
                    break
            prev = 'M'
            continue
        if cur is None:
            cur = {'cmds': [('M', (cx, cy))], 'closed': False}
            sx, sy = cx, cy
        if up == 'L':
            while i + 1 < len(nums):
                nx, ny = nums[i], nums[i + 1]
                if rel:
                    nx += cx; ny += cy
                cur['cmds'].append(('L', (nx, ny)))
                cx, cy = nx, ny
                i += 2
            prev = 'L'
        elif up == 'H':
            while i < len(nums):
                nx = nums[i] + (cx if rel else 0)
                cur['cmds'].append(('L', (nx, cy)))
                cx = nx
                i += 1
            prev = 'H'
        elif up == 'V':
            while i < len(nums):
                ny = nums[i] + (cy if rel else 0)
                cur['cmds'].append(('L', (cx, ny)))
                cy = ny
                i += 1
            prev = 'V'
        elif up == 'C':
            while i + 5 < len(nums):
                v = list(nums[i:i + 6])
                if rel:
                    v = [v[0] + cx, v[1] + cy, v[2] + cx, v[3] + cy, v[4] + cx, v[5] + cy]
                cur['cmds'].append(('C', tuple(v)))
                px, py, cx, cy = v[2], v[3], v[4], v[5]
                i += 6
            prev = 'C'
        elif up == 'S':
            while i + 3 < len(nums):
                v = list(nums[i:i + 4])
                if rel:
                    v = [v[0] + cx, v[1] + cy, v[2] + cx, v[3] + cy]
                if prev in ('C', 'S'):
                    c1x, c1y = 2 * cx - px, 2 * cy - py
                else:
                    c1x, c1y = cx, cy
                cur['cmds'].append(('C', (c1x, c1y, v[0], v[1], v[2], v[3])))
                px, py, cx, cy = v[0], v[1], v[2], v[3]
                i += 4
            prev = 'S'
        elif up == 'Q':
            while i + 3 < len(nums):
                qx, qy, nx, ny = nums[i:i + 4]
                if rel:
                    qx += cx; qy += cy; nx += cx; ny += cy
                c1 = (cx + 2 / 3 * (qx - cx), cy + 2 / 3 * (qy - cy))
                c2 = (nx + 2 / 3 * (qx - nx), ny + 2 / 3 * (qy - ny))
                cur['cmds'].append(('C', (c1[0], c1[1], c2[0], c2[1], nx, ny)))
                px, py, cx, cy = qx, qy, nx, ny
                i += 4
            prev = 'Q'
        elif up == 'T':
            while i + 1 < len(nums):
                nx, ny = nums[i], nums[i + 1]
                if rel:
                    nx += cx; ny += cy
                if prev in ('Q', 'T'):
                    qx, qy = 2 * cx - px, 2 * cy - py
                else:
                    qx, qy = cx, cy
                c1 = (cx + 2 / 3 * (qx - cx), cy + 2 / 3 * (qy - cy))
                c2 = (nx + 2 / 3 * (qx - nx), ny + 2 / 3 * (qy - ny))
                cur['cmds'].append(('C', (c1[0], c1[1], c2[0], c2[1], nx, ny)))
                px, py, cx, cy = qx, qy, nx, ny
                i += 2
            prev = 'T'
        elif up == 'A':
            while i + 6 < len(nums):
                rx, ry, phi, la, sw, nx, ny = nums[i:i + 7]
                if rel:
                    nx += cx; ny += cy
                cur['cmds'].extend(_arc_to_beziers(cx, cy, rx, ry, phi, int(la), int(sw), nx, ny))
                cx, cy = nx, ny
                i += 7
            prev = 'A'
    if cur is not None:
        subs.append(cur)
    return subs


def _ellipse_sub(cx, cy, rx, ry):
    k = 0.5522847498
    return {'closed': True, 'cmds': [
        ('M', (cx - rx, cy)),
        ('C', (cx - rx, cy - ry * k, cx - rx * k, cy - ry, cx, cy - ry)),
        ('C', (cx + rx * k, cy - ry, cx + rx, cy - ry * k, cx + rx, cy)),
        ('C', (cx + rx, cy + ry * k, cx + rx * k, cy + ry, cx, cy + ry)),
        ('C', (cx - rx * k, cy + ry, cx - rx, cy + ry * k, cx - rx, cy)),
    ]}


def _rect_sub(x, y, w, h, rx=0.0, ry=0.0):
    if rx <= 0 and ry <= 0:
        return {'closed': True, 'cmds': [('M', (x, y)), ('L', (x + w, y)),
                                         ('L', (x + w, y + h)), ('L', (x, y + h))]}
    rx = min(rx, w / 2); ry = min(ry, h / 2)
    k = 0.5522847498
    return {'closed': True, 'cmds': [
        ('M', (x + rx, y)), ('L', (x + w - rx, y)),
        ('C', (x + w - rx + rx * k, y, x + w, y + ry - ry * k, x + w, y + ry)),
        ('L', (x + w, y + h - ry)),
        ('C', (x + w, y + h - ry + ry * k, x + w - rx + rx * k, y + h, x + w - rx, y + h)),
        ('L', (x + rx, y + h)),
        ('C', (x + rx - rx * k, y + h, x, y + h - ry + ry * k, x, y + h - ry)),
        ('L', (x, y + ry)),
        ('C', (x, y + ry - ry * k, x + rx - rx * k, y, x + rx, y)),
    ]}


def load_svg(name, lib=None):
    """读取图标 → (layers, viewBox w, viewBox h, stroke-width)

    layers = [{'subs': [...], 'mode': 'stroke'|'fill', 'alpha': 0.0~1.0}, ...]
    双色调图标的底层（opacity=0.2 那层）会被识别成 alpha=0.2 的填充层。
    """
    path = None
    order = [lib] if lib else ['lucide', 'tabler', 'tabler-filled', 'phosphor', 'chunk', 'brand']
    for lb in order:
        p = os.path.join(LIBS[lb], f'{name}.svg')
        if os.path.exists(p):
            path = p
            break
    if not path:
        raise FileNotFoundError(f'图标不存在: {name}（试过 {"/".join(order)}）')
    root = etree.fromstring(open(path, 'rb').read())
    vb = (root.get('viewBox') or '0 0 24 24').replace(',', ' ').split()
    vbw, vbh = float(vb[2]), float(vb[3])
    sw = float(root.get('stroke-width') or 2)
    root_fill = root.get('fill') or 'none'
    root_stroke = root.get('stroke') or 'none'
    TAG = '{http://www.w3.org/2000/svg}'
    layers = []

    def emit(el_subs, mode, alpha, el=None):
        if el_subs:
            layers.append({'subs': el_subs, 'mode': mode, 'alpha': alpha})

    for el in root.iter():
        t = el.tag.replace(TAG, '')
        if t not in ('path', 'circle', 'ellipse', 'rect', 'line', 'polyline', 'polygon'):
            continue
        subs = []
        if t == 'path' and el.get('d'):
            subs = parse_path(el.get('d'))
        elif t == 'circle':
            subs = [_ellipse_sub(float(el.get('cx', 0)), float(el.get('cy', 0)),
                                 float(el.get('r', 0)), float(el.get('r', 0)))]
        elif t == 'ellipse':
            subs = [_ellipse_sub(float(el.get('cx', 0)), float(el.get('cy', 0)),
                                 float(el.get('rx', 0)), float(el.get('ry', 0)))]
        elif t == 'rect':
            subs = [_rect_sub(float(el.get('x', 0)), float(el.get('y', 0)),
                              float(el.get('width', 0)), float(el.get('height', 0)),
                              float(el.get('rx', el.get('ry', 0) or 0)),
                              float(el.get('ry', el.get('rx', 0) or 0)))]
        elif t == 'line':
            subs = [{'closed': False, 'cmds': [
                ('M', (float(el.get('x1', 0)), float(el.get('y1', 0)))),
                ('L', (float(el.get('x2', 0)), float(el.get('y2', 0))))]}]
        elif t in ('polyline', 'polygon'):
            pts = [float(v) for v in re.findall(r'-?\d*\.?\d+', el.get('points', ''))]
            if len(pts) >= 4:
                cmds = [('M', (pts[0], pts[1]))]
                cmds += [('L', (pts[i], pts[i + 1])) for i in range(2, len(pts) - 1, 2)]
                subs = [{'closed': t == 'polygon', 'cmds': cmds}]
        if not subs:
            continue
        f = el.get('fill') or root_fill
        st = el.get('stroke') or root_stroke
        op = float(el.get('opacity') or 1.0)
        # 判定：显式描边 → stroke；显式填充 → fill；都没写时按根元素
        if st not in ('none', 'transparent') and st:
            emit(subs, 'stroke', op)
        elif f not in ('none', 'transparent') and f:
            emit(subs, 'fill', op)
        else:
            emit(subs, 'stroke', op)
    if not layers:
        raise ValueError(f'{name}: 未解析出任何可绘制路径')
    return layers, vbw, vbh, sw


def _fmt(v):
    return str(int(round(v)))


def add_icon(slide, x, y, size, name, color, width_pt=None, lib=None,
             height=None, fixed_stroke=True, tint=None):
    """在 slide 上放一个原生形状图标（线描 / 实心 / 双色调都支持）。

    x / y / size : 英寸（size 为边长；height 可单独给，做非正方形）
    color        : RGBColor —— 主线色
    width_pt     : 线宽（pt）。None = 按 SVG 的 stroke-width 等比换算
    tint         : 双色调底层的浅色。None = 主线色降透明度（alpha 18%）
    """
    layers, vbw, vbh, sw = load_svg(name, lib)
    h_in = height if height is not None else size
    shp = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y),
                                 Inches(size), Inches(h_in))
    shp.shadow.inherit = False
    W, H = 100000, 100000
    sx, sy = W / vbw, H / vbh

    # 只保留主层（第一个非双色调底层的层）用于决定形状自身的填充/描边
    main = None
    for ly in layers:
        if ly['alpha'] >= 0.99:
            main = ly
            break
    main = main or layers[0]
    if main['mode'] == 'stroke':
        shp.fill.background()
        ln = shp.line
        ln.color.rgb = color
        if width_pt is None:
            width_pt = sw / vbh * h_in * 72 * (0.62 if fixed_stroke else 1.0)
        ln.width = Pt(max(0.4, min(6.0, width_pt)))
        lnEl = shp.line._get_or_add_ln()
        lnEl.set('cap', 'rnd')
        if lnEl.find(qn('a:round')) is None:
            lnEl.append(lnEl.makeelement(qn('a:round'), {}))
    else:
        shp.fill.solid()
        shp.fill.fore_color.rgb = color
        shp.line.fill.background()

    def paths_xml(subs):
        out = []
        for sub in subs:
            seg = []
            for cmd, pts in sub['cmds']:
                if cmd == 'M':
                    seg.append(f'<a:moveTo><a:pt x="{_fmt(pts[0]*sx)}" y="{_fmt(pts[1]*sy)}"/></a:moveTo>')
                elif cmd == 'L':
                    seg.append(f'<a:lnTo><a:pt x="{_fmt(pts[0]*sx)}" y="{_fmt(pts[1]*sy)}"/></a:lnTo>')
                elif cmd == 'C':
                    seg.append('<a:cubicBezTo>' + ''.join(
                        f'<a:pt x="{_fmt(pts[i]*sx)}" y="{_fmt(pts[i+1]*sy)}"/>'
                        for i in (0, 2, 4)) + '</a:cubicBezTo>')
            if sub.get('closed'):
                seg.append('<a:close/>')
            if seg:
                out.append('<a:path w="%d" h="%d">%s</a:path>' % (W, H, ''.join(seg)))
        return ''.join(out)

    xml = ('<a:custGeom xmlns:a="%s"><a:avLst/><a:gdLst/><a:ahLst/><a:cxnLst/>'
           '<a:rect l="0" t="0" r="%d" b="%d"/><a:pathLst>%s</a:pathLst></a:custGeom>'
           % (A, W, H, paths_xml(main['subs'])))
    spPr = shp._element.spPr
    old = spPr.find(qn('a:prstGeom'))
    if old is not None:
        spPr.replace(old, etree.fromstring(xml))
    else:
        spPr.insert(0, etree.fromstring(xml))

    # 双色调底层：单独一个形状铺在下面
    under = [ly for ly in layers if ly['alpha'] < 0.99]
    made = []
    for ly in under:
        b = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y),
                                   Inches(size), Inches(h_in))
        b.shadow.inherit = False
        b.fill.solid()
        b.fill.fore_color.rgb = tint if tint is not None else color
        if tint is None:
            # 用透明度还原 duotone 的浅底
            sf = b.fill.fore_color._xFill.find(qn('a:srgbClr'))
            if sf is not None:
                sf.append(sf.makeelement(qn('a:alpha'), {'val': str(int(ly['alpha'] * 100000))}))
        b.line.fill.background()
        x2 = ('<a:custGeom xmlns:a="%s"><a:avLst/><a:gdLst/><a:ahLst/><a:cxnLst/>'
              '<a:rect l="0" t="0" r="%d" b="%d"/><a:pathLst>%s</a:pathLst></a:custGeom>'
              % (A, W, H, paths_xml(ly['subs'])))
        sp2 = b._element.spPr
        o2 = sp2.find(qn('a:prstGeom'))
        if o2 is not None:
            sp2.replace(o2, etree.fromstring(x2))
        else:
            sp2.insert(0, etree.fromstring(x2))
        # 移到主层下面
        spEl = shp._element.getparent()
        spEl.remove(b._element)
        shp._element.addprevious(b._element)
        made.append(b)
    shp._icon_layers = made
    return shp


def icon_names(lib='lucide', limit=None):
    d = LIBS[lib]
    ns = sorted(f[:-4] for f in os.listdir(d) if f.endswith('.svg'))
    return ns[:limit] if limit else ns


if __name__ == '__main__':
    import sys
    tot = sum(len(icon_names(l)) for l in LIBS)
    print('图标库合计', tot, '个：', {l: len(icon_names(l)) for l in LIBS})
    nm = sys.argv[1] if len(sys.argv) > 1 else 'database'
    lb = sys.argv[2] if len(sys.argv) > 2 else None
    layers, vbw, vbh, sw = load_svg(nm, lb)
    print(f'{nm}: viewBox {vbw:g}x{vbh:g} stroke {sw:g} 层 {len(layers)}')
    for ly in layers:
        print(f"   mode={ly['mode']:6s} alpha={ly['alpha']:.2f} 子路径={len(ly['subs'])} "
              f"段数={sum(len(s['cmds']) for s in ly['subs'])}")
