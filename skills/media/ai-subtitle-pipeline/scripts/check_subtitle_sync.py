#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""外挂字幕对轴校验：字幕末条时间码 vs 视频实际时长，逐集算余量并判级。

用法：
    python3 check_subtitle_sync.py <视频目录> [字幕子目录名|字幕目录绝对路径]

判据：
    余量 = 视频时长 - 字幕末条起播时间
    40~180 秒  → ✔ 对齐（落在片尾字幕/黑场区间）
    -3~40 秒   → ⚠ 偏短，可能片尾字幕被裁，肉眼抽查一次
    < -3 秒    → ✘ 字幕比片子还长，不是同一版
    > 180 秒   → ✘ 字幕明显提前结束，多半不是同一版
整季里忽大忽小（标准差大）也算异常：串集/混版的包常常只坏一两集。
"""
import glob
import json
import os
import re
import subprocess
import sys

VID_EXTS = ('.mkv', '.mp4', '.avi', '.ts', '.m2ts')


def video_duration(path):
    r = subprocess.run(
        ['ffprobe', '-v', 'error', '-print_format', 'json',
         '-show_format', path],
        capture_output=True, text=True, timeout=120)
    try:
        return float(json.loads(r.stdout or '{}')['format']['duration'])
    except Exception:
        return None


def last_cue_start(path):
    txt = open(path, encoding='utf-8', errors='ignore').read()
    tcs = re.findall(r'(\d{1,2}):(\d{2}):(\d{2})[,.]\d{3}\s*-->', txt)
    if not tcs:
        return None
    h, m, s = tcs[-1]
    return int(h) * 3600 + int(m) * 60 + int(s)


def ep_key(name):
    m = re.search(r'[Ss](\d{1,2})[Ee](\d{1,3})', name)
    if m:
        return f'S{int(m.group(1)):02d}E{int(m.group(2)):02d}'
    m = re.search(r'(?i)\bE(?:P)?(\d{1,3})\b', name)
    return f'E{int(m.group(1)):02d}' if m else None


def verdict(margin):
    if margin is None:
        return '??', '读不到时长'
    if margin < -3:
        return '✘', '字幕比片子还长，不是同一版'
    if margin < 40:
        return '⚠', '余量偏短，肉眼抽查片尾'
    if margin > 180:
        return '✘', '字幕提前结束，多半不是同一版'
    return '✔', '对齐'


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    vdir = os.path.abspath(sys.argv[1])
    sdir = sys.argv[2] if len(sys.argv) > 2 else '中文字幕'
    if not os.path.isabs(sdir):
        sdir = os.path.join(vdir, sdir)
    if not os.path.isdir(sdir):
        sdir = vdir

    subs = {}
    for p in glob.glob(os.path.join(sdir, '*.srt')) + glob.glob(os.path.join(sdir, '*.ass')):
        k = ep_key(os.path.basename(p))
        if k:
            subs.setdefault(k, p)

    vids = {}
    for p in glob.glob(os.path.join(vdir, '*')):
        b = os.path.basename(p)
        if not (b.endswith(VID_EXTS) or re.search(r'\.partial$', b)):
            continue
        k = ep_key(b)
        if k:
            vids.setdefault(k, p)

    if not vids:
        sys.exit(f'没在 {vdir} 找到视频文件')

    print(f'视频 {len(vids)} 个 | 字幕 {len(subs)} 个 | 字幕目录 {sdir}\n')
    print(f"{'集':<8}{'时长(分)':>10}{'字幕末条':>10}{'余量(秒)':>10}  判定")
    margins, bad = [], []
    for k in sorted(vids):
        dur = video_duration(vids[k])
        sp = subs.get(k)
        st = last_cue_start(sp) if sp else None
        margin = (dur - st) if (dur and st is not None) else None
        mark, why = verdict(margin)
        if margin is not None:
            margins.append(margin)
        if mark != '✔':
            bad.append(k)
        print(f"{k:<8}{('-' if dur is None else f'{dur/60:.1f}'):>10}"
              f"{('-' if st is None else f'{st/60:.1f}'):>10}"
              f"{('-' if margin is None else f'{margin:.1f}'):>10}  {mark} {why}"

    missing = sorted(set(vids) - set(subs))
    if missing:
        print(f'\n没有对应字幕: {missing}')
    if len(margins) > 1:
        spread = max(margins) - min(margins)
        print(f'\n余量范围 {min(margins):.1f}~{max(margins):.1f} 秒，极差 {spread:.1f} 秒'
              + ('  ← 极差过大，怀疑混版/串集，逐集抽查' if spread > 90 else '  ← 一致，整季同版'))
    print('异常集:', bad or '无')


if __name__ == '__main__':
    main()
