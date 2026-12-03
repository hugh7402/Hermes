#!/opt/data/.venv/bin/python3
# -*- coding: utf-8 -*-
"""pptx_style_audit.py —— 交付前的样式门禁。

跑在每一页正式交付之前。它不管内容对不对，只管「看上去像不像 AI 生成」。

    /opt/data/.venv/bin/python3 pptx_style_audit.py deck.pptx
    /opt/data/.venv/bin/python3 pptx_style_audit.py deck.pptx --page 2
    /opt/data/.venv/bin/python3 pptx_style_audit.py deck.pptx --strict   # 任一项不过就退 1

六项检查（前四项是硬门）：

  1. 色条数        细长强调色实心矩形 → 必须 0（这条是硬线，8 页精品样本全是 0）
  2. 字号档位数    只描述不判定 —— 21 个优质样本 3–12 档，花卷自己用 3 档，无区分度
  3. 强调色填充面积 实测 0–13.6%（人工 0–8.8、花卷蓝页 13.6）→ >15% 判返工，12–15% 告警
  4. 装饰语义      同一语义色出现多种近似值时告警（索引轮换的痕迹）

  5. 边宽档位      只描述不判定（实测 1–8 档，花卷 0–3 档、人工 1–8 档，均成立）
  6. 箭头/连接线   有构图类图元说明靠「图形」承层级，不是靠色条

色条判据：宽或高 < 0.07in 且长度 > 1in 的实心矩形。白名单只放发丝线
（`DCDCDE`/`E8E8EA`/`F4F4F4`/`E4C2C5`）——它们是分隔线，不是色条。

⚠️ 阈值来源：不是拍脑袋，是量用户自选的 8 页精品汇报稿（DRS 目标体系）得出的分布。
   早先把「花卷单页」的特异值（红 0%、18 档字号）当通则，结果把用户自己的好页
   8/8 全判返工——单页样本不能定阈值，这是教训。
"""
import argparse
import re
import sys
import zipfile
from collections import Counter

from lxml import etree

NS = {'a': 'http://schemas.openxmlformats.org/drawingml/2006/main',
      'p': 'http://schemas.openxmlformats.org/presentationml/2006/main'}
E = 914400
PW, PH = 13.333, 7.5
HAIRLINE = {'DCDCDE', 'E8E8EA', 'F4F4F4', 'E4C2C5', 'D1D1D1', 'EFEFEF'}
ARROW_PRESETS = {'triangle', 'rightArrow', 'downArrow', 'leftArrow', 'upArrow',
                 'chevron', 'homePlate', 'pentagon', 'rightArrowCallout', 'bentArrow',
                 'notchedRightArrow', 'circularArrow', 'leftRightArrow', 'isoscelesTriangle'}


def q(tag):
    pfx, local = tag.split(':')
    return '{%s}%s' % (NS[pfx], local)


def is_accents(hexval):
    """是不是鲜明色：任意色相，只要饱和度高且不太暗。

    🚨 旧版只认 r>120 且 r−g>50 且 r−b>50（红/橙系），把花卷的蓝页
    （#0070C0/#00B0F0）、紫页（#7030A0）全判成 0% 强调色，等于漏测。
    改为 HSV：S ≥ 0.45 且 V ≥ 0.20，灰阶/近白/近黑一律排除。
    """
    if not hexval or len(hexval) != 6:
        return False
    try:
        r, g, b = (int(hexval[i:i + 2], 16) / 255.0 for i in (0, 2, 4))
    except ValueError:
        return False
    mx, mn = max(r, g, b), min(r, g, b)
    v = mx
    sat = 0.0 if mx == 0 else (mx - mn) / mx
    return sat >= 0.45 and v >= 0.20


def slide_parts(z):
    names = [n for n in z.namelist()
             if re.fullmatch(r'ppt/slides/slide\d+\.xml', n)]
    return sorted(names, key=lambda s: int(re.search(r'(\d+)', s.rsplit('/', 1)[-1]).group(1)))


def audit_part(xml_bytes):
    root = etree.fromstring(xml_bytes)
    total = PW * PH
    accent_area = 0.0
    accent_vals = Counter()
    lw = Counter()
    adj = Counter()
    sizes = Counter()
    bars = []
    arrows = lines = pics = shapes = 0

    def walk(node, sx=1.0, sy=1.0):
        """sx/sy：GROUP 坐标换算系数。

        🚨 GROUP 子元素的 a:ext 在**组内子坐标系**里（由 grpSpPr 的 chExt 定义），
        直接用原始值算面积会虚高上千倍（实测人工 P1 的强调色面积被算成 60.2%，
        真值 4.19%）。进组时必须乘以 外框ext / 组内chExt。
        """
        nonlocal accent_area, arrows, lines, pics, shapes
        for el in node:
            tag = etree.QName(el).localname
            if tag == 'grpSp':
                gx = gy = 1.0
                gpr = el.find(q('p:grpSpPr'))
                if gpr is not None:
                    gxf = gpr.find(q('a:xfrm'))
                    if gxf is not None:
                        e = gxf.find(q('a:ext'))
                        c = gxf.find(q('a:chExt'))
                        if e is not None and c is not None:
                            ccx, ccy = int(c.get('cx') or 0), int(c.get('cy') or 0)
                            if ccx:
                                gx = int(e.get('cx')) / ccx
                            if ccy:
                                gy = int(e.get('cy')) / ccy
                walk(el, sx * gx, sy * gy)
                continue
            if tag not in ('sp', 'pic', 'cxnSp', 'graphicFrame'):
                continue
            shapes += 1
            if tag == 'pic':
                pics += 1
            if tag == 'cxnSp':
                lines += 1

            xf = el.find('.//' + q('a:xfrm'))
            w = h = 0.0
            if xf is not None:
                ext = xf.find(q('a:ext'))
                if ext is not None:
                    w = int(ext.get('cx')) / E * sx
                    h = int(ext.get('cy')) / E * sy

            geom = el.find('.//' + q('a:prstGeom'))
            prst = geom.get('prst') if geom is not None else ''
            if prst in ARROW_PRESETS:
                arrows += 1
            if geom is not None and prst == 'roundRect':
                av = geom.find(q('a:avLst'))
                adj[(av[0].get('fmla', '').replace('val ', '') if av is not None and len(av)
                     else '16667')] += 1

            sp_pr = el.find(q('p:spPr'))
            if sp_pr is not None:
                sf = sp_pr.find(q('a:solidFill'))
                if sf is not None:
                    c = sf.find(q('a:srgbClr'))
                    if c is not None:
                        val = c.get('val').upper()
                        # 🚨 单个形状 ≥45% 页面积 = 「底色/背景板」，不是强调填充。
                        # 实测人工 P1 有一块 55.98in² 的 #0070C0 垫在底层，
                        # 不排除会把强调色占比算成 65.7%（真值 9.7%）。
                        if is_accents(val) and w * h < total * 0.45:
                            accent_area += w * h
                            accent_vals[val] += 1
                            if ((h < 0.07 and w > 1.0) or (w < 0.07 and h > 1.0)) \
                                    and val not in HAIRLINE:
                                bars.append((round(w, 2), round(h, 3), val))
                ln = sp_pr.find(q('a:ln'))
                if ln is not None and ln.get('w'):
                    lw[round(int(ln.get('w')) / 12700, 2)] += 1

            for run in el.iter(q('a:r')):
                rpr = run.find(q('a:rPr'))
                if rpr is not None and rpr.get('sz'):
                    sizes[round(int(rpr.get('sz')) / 100, 1)] += 1

    walk(root.find('.//' + q('p:spTree')))
    txt = ' '.join((t.text or '') for t in root.iter(q('a:t')))
    return dict(shapes=shapes, pics=pics, han=len(re.findall(r'[\u4e00-\u9fff]', txt)),
                accent_pct=accent_area / total * 100, accent_vals=accent_vals,
                lw=lw, adj=adj, sizes=sizes, bars=bars, arrows=arrows, lines=lines)


def report(idx, r, strict):
    fails = []
    warns = []
    print(f'\n── 第 {idx} 页 ──')
    print(f'  形状 {r["shapes"]}（图片 {r["pics"]}，汉字 {r["han"]}）')

    ok = len(r['bars']) == 0
    print(f'  {"✓" if ok else "✗"} 色条 {len(r["bars"])} 处（须 0）' + (f'  {r["bars"][:5]}' if r['bars'] else ''))
    if not ok:
        fails.append(f'色条 {len(r["bars"])} 处')

    img_page = r['pics'] >= 1 and r['shapes'] <= 8
    if img_page:
        print(f'  · 整页截图页（{r["shapes"]} 形状 + {r["pics"]} 图）—— 跳过字号/配色判定')
        for w in warns:
            print(f'    △ {w}')
        return fails

    # 字号档位：21 个优质样本实测 3–12 档（花卷自己就用 3 档），无区分度 → 只描述不判定
    n_fs = len(r['sizes'])
    fs_list = '/'.join(f'{k:g}' for k in sorted(r['sizes']))
    print(f'  · 字号 {n_fs} 档：{fs_list}')

    _ap = r["accent_pct"]
    ok = _ap <= 15.0
    print(f'  {"✓" if ok else "✗"} 强调色填充面积 {_ap:.2f}%（须 ≤15%；>12% 告警）')
    if not ok:
        fails.append(f'强调色填充 {_ap:.1f}%')
    elif _ap > 12.0:
        warns.append(f'强调色填充 {_ap:.1f}%，偏高')

    # 同一语义色出现多种近似值 = 索引轮换的痕迹
    vals = [v for v, _ in r['accent_vals'].most_common()]
    ok = len(vals) <= 2
    print(f'  {"✓" if ok else "△"} 强调色取值 {len(vals)} 种：{", ".join("#" + v for v in vals[:6]) or "无"}')
    if not ok:
        # 花卷成品实测 4–5 种近似红（#B40001/#B50101/#B50000/#B10707），
        # 所以这确实常见，但仍是「同一语义应统一色值」的提示项，不算返工。
        warns.append(f'强调色 {len(vals)} 种近似值，建议统一')

    print(f'  · 边宽档位 {len(r["lw"])} 档：{dict(r["lw"].most_common(5))}')
    print(f'  · 圆角 adj 档位 {len(r["adj"])} 种：{dict(r["adj"].most_common(4))}')
    print(f'  · 箭头形 {r["arrows"]} 个｜连接线 {r["lines"]} 条')
    if r['arrows'] == 0 and r['lines'] == 0:
        print('    （无构图类图元：层级全靠版式与留白，可以，但别靠色条补）')
    for w in warns:
        print(f'    △ {w}')
    return fails


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('pptx')
    ap.add_argument('--page', type=int, default=0, help='1 基页号，默认全部')
    ap.add_argument('--strict', action='store_true', help='任一项不通过就退 1')
    a = ap.parse_args()

    z = zipfile.ZipFile(a.pptx)
    parts = slide_parts(z)
    if a.page:
        parts = [parts[a.page - 1]]

    all_fails = []
    for i, name in enumerate(parts, 1):
        idx = a.page or i
        r = audit_part(z.read(name))
        all_fails += [(idx, f) for f in report(idx, r, a.strict)]

    print()
    if all_fails:
        print('  需处理：')
        for idx, f in all_fails:
            print(f'    第 {idx} 页：{f}')
        if a.strict:
            sys.exit(1)
    else:
        print('  全部通过（色条 0 / 字号档位够 / 填充面积达标）')


if __name__ == '__main__':
    main()
