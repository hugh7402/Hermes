#!/usr/bin/env python3
"""为旧版（v2.x）布局 SVG 补写 v6 要求的 data-pptx-bounds。

v6 的 template_structure 校验要求：每个可见的根级 <g> 必须声明它在根坐标系下的
子画布范围 data-pptx-bounds="x y width height"。v2.x 的布局原型没有这个属性，
直接注册会被 svg_quality_checker 判 `Detected N visible root-level <g> module(s)
without explicit data-pptx-bounds`。

按继承的 transform 矩阵逐层换算，对 rect/circle/ellipse/line/polyline/polygon/
path/text/image 求并集包围盒。path 用命令点近似（控制点参与求值，略偏大，安全侧）。

三处非显然的处理，改之前先想清楚：
  1. font-size 可继承——它常挂在父 <g> 上，不从 ctx 取会把文本宽度全按 16px 算。
  2. 占位符 {{NAME}} 宽度不可知，按 fs*1.2（约两位数字）估；按字数估会虚胖到
     超出画布（实测 {{CHAPTER_NUM}} 曾算出 3822px 宽 vs 画布 1280）。
  3. 包围盒夹到画布内——子画布声明不可能超出页面。

用法:
    python3 annotate_bounds.py <svg-root-dir> [--inplace] [--report]

不加 --inplace 只打印将要写入的值。改完必须重跑：
    python3 <引擎>/scripts/svg_quality_checker.py <svg>   逐个确认 0 error，
    再用 <引擎>/scripts/register_template.py <id> --kind layout 正式登记。
"""
from __future__ import annotations

import argparse
import math
import re
import sys
import xml.etree.ElementTree as ET  # 输入是本机受信的模板 SVG（非外部不可信来源），不使用 defusedxml
from pathlib import Path

SVG_NS = "http://www.w3.org/2000/svg"
NS = "{%s}" % SVG_NS
ET.register_namespace("", SVG_NS)

IDENTITY = (1.0, 0.0, 0.0, 1.0, 0.0, 0.0)


def mat_mul(m: tuple, n: tuple) -> tuple:
    """返回 m·n（先应用 n，再应用 m）。"""
    a1, b1, c1, d1, e1, f1 = m
    a2, b2, c2, d2, e2, f2 = n
    return (
        a1 * a2 + c1 * b2,
        b1 * a2 + d1 * b2,
        a1 * c2 + c1 * d2,
        b1 * c2 + d1 * d2,
        a1 * e2 + c1 * f2 + e1,
        b1 * e2 + d1 * f2 + f1,
    )


def parse_transform(raw: str | None) -> tuple:
    if not raw:
        return IDENTITY
    m = IDENTITY
    for name, args in re.findall(r"([a-zA-Z]+)\s*\(([^)]*)\)", raw):
        nums = [float(x) for x in re.findall(r"[-+]?(?:\d*\.\d+|\d+)(?:[eE][-+]?\d+)?", args)]
        if name == "translate":
            tx = nums[0] if nums else 0.0
            ty = nums[1] if len(nums) > 1 else 0.0
            step = (1.0, 0.0, 0.0, 1.0, tx, ty)
        elif name == "scale":
            sx = nums[0] if nums else 1.0
            sy = nums[1] if len(nums) > 1 else sx
            step = (sx, 0.0, 0.0, sy, 0.0, 0.0)
        elif name == "rotate":
            ang = math.radians(nums[0] if nums else 0.0)
            cos_a, sin_a = math.cos(ang), math.sin(ang)
            rot = (cos_a, sin_a, -sin_a, cos_a, 0.0, 0.0)
            if len(nums) >= 3:
                cx, cy = nums[1], nums[2]
                step = mat_mul(mat_mul((1, 0, 0, 1, cx, cy), rot), (1, 0, 0, 1, -cx, -cy))
            else:
                step = rot
        elif name == "matrix" and len(nums) >= 6:
            step = tuple(nums[:6])  # type: ignore[assignment]
        elif name == "skewX" and nums:
            step = (1.0, 0.0, math.tan(math.radians(nums[0])), 1.0, 0.0, 0.0)
        elif name == "skewY" and nums:
            step = (1.0, math.tan(math.radians(nums[0])), 0.0, 1.0, 0.0, 0.0)
        else:
            continue
        m = mat_mul(m, step)
    return m


def apply(m: tuple, pts: list[tuple[float, float]]) -> list[tuple[float, float]]:
    a, b, c, d, e, f = m
    return [(a * x + c * y + e, b * x + d * y + f) for x, y in pts]


def _f(elem: ET.Element, key: str, default: float = 0.0) -> float:
    raw = elem.get(key)
    if raw is None:
        return default
    try:
        return float(re.findall(r"[-+]?(?:\d*\.\d+|\d+)", raw)[0])
    except (IndexError, ValueError):
        return default


def text_estimate(elem: ET.Element) -> float:
    """按字符类型估算文本宽度（em）：CJK 记 1.0，其余 0.55。"""
    total = 0.0
    for ch in "".join(elem.itertext()):
        total += 1.0 if ord(ch) > 0x2E7F else 0.55
    return total


PATH_CMD = re.compile(r"([MmZzLlHhVvCcSsQqTtAa])|([-+]?(?:\d*\.\d+|\d+)(?:[eE][-+]?\d+)?)")


def path_points(d: str) -> list[tuple[float, float]]:
    """取 path 的命令坐标点（含控制点，属安全侧的偏大估计）。"""
    pts: list[tuple[float, float]] = []
    cur = (0.0, 0.0)
    cmd = None
    buf: list[float] = []

    def flush(c: str | None, nums: list[float]) -> None:
        nonlocal cur
        if not c or not nums:
            return
        i = 0
        while i < len(nums):
            if c in "MmLl":
                if i + 1 >= len(nums):
                    break
                x, y = nums[i], nums[i + 1]
                cur = (cur[0] + x, cur[1] + y) if c.islower() else (x, y)
                pts.append(cur)
                i += 2
            elif c in "Hh":
                cur = (cur[0] + nums[i] if c == "h" else nums[i], cur[1])
                pts.append(cur)
                i += 1
            elif c in "Vv":
                cur = (cur[0], cur[1] + nums[i] if c == "v" else nums[i])
                pts.append(cur)
                i += 1
            elif c in "Cc":
                if i + 5 >= len(nums):
                    break
                seg = nums[i : i + 6]
                if c == "c":
                    p = [(cur[0] + seg[j], cur[1] + seg[j + 1]) for j in (0, 2, 4)]
                else:
                    p = [(seg[j], seg[j + 1]) for j in (0, 2, 4)]
                pts.extend(p)
                cur = p[-1]
                i += 6
            elif c in "SsQq":
                if i + 3 >= len(nums):
                    break
                seg = nums[i : i + 4]
                if c.islower():
                    p = [(cur[0] + seg[j], cur[1] + seg[j + 1]) for j in (0, 2)]
                else:
                    p = [(seg[j], seg[j + 1]) for j in (0, 2)]
                pts.extend(p)
                cur = p[-1]
                i += 4
            elif c in "Tt":
                if i + 1 >= len(nums):
                    break
                seg = nums[i : i + 2]
                cur = (cur[0] + seg[0], cur[1] + seg[1]) if c == "t" else (seg[0], seg[1])
                pts.append(cur)
                i += 2
            elif c in "Aa":
                if i + 6 >= len(nums):
                    break
                seg = nums[i : i + 7]
                cur = (cur[0] + seg[5], cur[1] + seg[6]) if c == "a" else (seg[5], seg[6])
                pts.append(cur)
                i += 7
            else:
                break

    for m in PATH_CMD.finditer(d):
        if m.group(1):
            if cmd and buf:
                flush(cmd, buf)
            cmd = m.group(1)
            buf = []
        elif m.group(2):
            buf.append(float(m.group(2)))
    if cmd and buf:
        flush(cmd, buf)
    return pts


def elem_points(elem: ET.Element, ctx: dict | None = None) -> list[tuple[float, float]]:
    ctx = ctx or {}
    tag = elem.tag.replace(NS, "")
    if tag == "rect":
        x, y = _f(elem, "x"), _f(elem, "y")
        w, h = _f(elem, "width"), _f(elem, "height")
        return [(x, y), (x + w, y + h)]
    if tag == "circle":
        cx, cy, r = _f(elem, "cx"), _f(elem, "cy"), _f(elem, "r")
        return [(cx - r, cy - r), (cx + r, cy + r)]
    if tag == "ellipse":
        cx, cy = _f(elem, "cx"), _f(elem, "cy")
        rx, ry = _f(elem, "rx"), _f(elem, "ry")
        return [(cx - rx, cy - ry), (cx + rx, cy + ry)]
    if tag == "line":
        return [(_f(elem, "x1"), _f(elem, "y1")), (_f(elem, "x2"), _f(elem, "y2"))]
    if tag in {"polyline", "polygon"}:
        nums = [float(x) for x in re.findall(r"[-+]?(?:\d*\.\d+|\d+)", elem.get("points", ""))]
        return list(zip(nums[0::2], nums[1::2]))
    if tag == "path":
        return path_points(elem.get("d", ""))
    if tag == "image":
        x, y = _f(elem, "x"), _f(elem, "y")
        return [(x, y), (x + _f(elem, "width"), y + _f(elem, "height"))]
    if tag == "text":
        fs = _f(elem, "font-size", 0.0) or float(ctx.get("font_size") or 16.0)
        x, y = _f(elem, "x"), _f(elem, "y")
        raw_text = "".join(elem.itertext())
        # 占位符宽度不可预知：按 ~2 位数字的实际宽度估，按字数估会虚胖到超画布
        w = fs * 1.2 if "{{" in raw_text else text_estimate(elem) * fs
        w += _f(elem, "letter-spacing", 0.0) * max(len(raw_text) - 1, 0)
        return [(x, y - fs), (x + w, y + fs * 0.28)]
    return []


def collect_bbox(
    elem: ET.Element,
    matrix: tuple,
    out: list[tuple[float, float]],
    ctx: dict | None = None,
) -> None:
    """递归收集元素在根坐标系下的采样点。

    ctx 携带可继承的呈现属性（目前是 font-size），SVG 里这些属性常挂在父 <g> 上，
    不继承会把文本宽度算成默认 16px。
    """
    if ctx is None:
        ctx = {"font_size": None}
    matrix = mat_mul(matrix, parse_transform(elem.get("transform")))
    inherited = dict(ctx)
    own_fs = elem.get("font-size")
    if own_fs:
        nums = re.findall(r"[-+]?(?:\d*\.\d+|\d+)", own_fs)
        if nums:
            inherited["font_size"] = float(nums[0])
    pts = elem_points(elem, inherited)
    if pts:
        out.extend(apply(matrix, pts))
    for child in elem:
        collect_bbox(child, matrix, out, inherited)


def annotate(path: Path, inplace: bool) -> list[str]:
    tree = ET.parse(path)
    root = tree.getroot()
    canvas_w = _f(root, "width", 1280.0) or 1280.0
    canvas_h = _f(root, "height", 720.0) or 720.0
    changed: list[str] = []
    for g in list(root):
        if g.tag != NS + "g":
            continue
        if g.get("data-pptx-bounds"):
            continue
        # 离屏 morph staging 分组不参与模块区校验
        if (g.get("data-pptx-morph-staging") or "").strip().lower() == "true":
            continue
        pts: list[tuple[float, float]] = []
        collect_bbox(g, IDENTITY, pts)
        if not pts:
            continue
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
        # 子画布声明不可能超出页面：夹到画布矩形内
        x0, y0 = max(x0, 0.0), max(y0, 0.0)
        x1, y1 = min(x1, canvas_w), min(y1, canvas_h)
        gid = g.get("id") or "<no-id>"
        if x1 - x0 <= 0 or y1 - y0 <= 0:
            changed.append(f"    skip {gid}: degenerate bbox")
            continue
        bounds = f"{round(x0, 1):g} {round(y0, 1):g} {round(x1 - x0, 1):g} {round(y1 - y0, 1):g}"
        g.set("data-pptx-bounds", bounds)
        changed.append(f"    {gid}: {bounds}")
    if inplace and changed:
        tree.write(path, encoding="utf-8", xml_declaration=True)
    return changed


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("target")
    ap.add_argument("--inplace", action="store_true")
    ap.add_argument("--report", action="store_true")
    args = ap.parse_args()
    target = Path(args.target)
    files = sorted(target.rglob("*.svg")) if target.is_dir() else [target]
    touched = 0
    for f in files:
        changes = annotate(f, args.inplace)
        if changes:
            touched += 1
            print(f"  {f.relative_to(target.parent) if target.is_dir() else f.name}  ({len(changes)} 个根级 g)")
            if args.report:
                for c in changes:
                    print(c)
    verb = "已写入" if args.inplace else "待写入"
    print(f"\n  {verb}: {touched} 个文件")
    return 0


if __name__ == "__main__":
    sys.exit(main())
