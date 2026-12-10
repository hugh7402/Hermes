#!/usr/bin/env python3
"""番剧集号覆盖分析器（蜜柑计划 mikanani.me）。

回答两类问题：『能不能从第 1 集开始看』『能连续看的起点在哪一集』。
命中数不等于可连续观看——必须按集号做覆盖分析。

用法:
    mikan_episode_map.py <关键词> [--proxy http://127.0.0.1:10808] [--json out.json]
    mikan_episode_map.py 哆啦A梦新番
    mikan_episode_map.py 'One Piece' --json /tmp/op.json

输出:
    1. 每集最佳版本（分辨率优先，同级取简体 GB 优先）
    2. 连续段（按长度降序）→ 决定推荐下载起点
    3. 按百集分段的画质分布 → 找出画质分水岭
    4. 缺口计数

依赖 python3 stdlib + curl。追番站直连多为 000，默认走本机代理，用 --proxy '' 关闭。
"""
import argparse
import collections
import html as H
import json
import pathlib
import re
import subprocess
import sys
from urllib.parse import quote

UA = ('Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
      '(KHTML, like Gecko) Chrome/120.0 Safari/537.36')
SEARCH = 'https://mikanani.me/Home/Search?searchstr={}'
RSS = 'https://mikanani.me/RSS/Search?searchstr={}'

TITLE_RE = re.compile(r'<a[^>]*class="magnet-link-wrap"[^>]*>(.*?)</a>', re.S)
EP_RE = re.compile(r'[\[\(【](\d{2,4})[\]\)】]')


def fetch(url, proxy, timeout=70):
    cmd = ['curl', '-sL', '-A', UA, '-m', str(timeout)]
    if proxy:
        cmd += ['-x', proxy]
    cmd.append(url)
    try:
        r = subprocess.run(cmd, capture_output=True, timeout=timeout + 10)
        return r.stdout.decode('utf-8', errors='replace')
    except Exception as e:  # noqa: BLE001
        print(f'  ! curl 失败: {e}', file=sys.stderr)
        return ''


def quality(title):
    """返回 (分辨率权重, 是否简体)。分辨率权重用于跨版本比较。"""
    if re.search(r'2160[Pp]|4K', title):
        res = 2160
    elif re.search(r'1080[Pp]', title):
        res = 1080
    elif re.search(r'720[Pp]|1280', title):
        res = 720
    else:
        res = 480
    gb = bool(re.search(r'\bGB\b|简日|简体|简中', title))
    return res, gb


def collect(keyword, proxy):
    page = fetch(SEARCH.format(quote(keyword)), proxy)
    titles = [H.unescape(re.sub(r'<[^>]+>', '', t)).strip()
              for t in TITLE_RE.findall(page)]
    titles = [re.sub(r'\s+', ' ', t) for t in titles if t]
    best = {}
    for t in titles:
        m = EP_RE.search(t)
        if not m:
            continue  # SP / 特别篇 / 无集号条目不计入连续段
        ep = int(m.group(1))
        if not 1 <= ep <= 3000:
            continue
        res, gb = quality(t)
        score = (res, 1 if gb else 0)
        if ep not in best or score > best[ep][0]:
            best[ep] = (score, t)
    return page, titles, best


def sizes_from_rss(keyword, proxy):
    """RSS 最多 100 条，只用来给近期条目附加体积，缺失属正常。"""
    x = fetch(RSS.format(quote(keyword)), proxy)
    out = {}
    for item in re.findall(r'<item>(.*?)</item>', x, re.S):
        t = re.search(r'<title>(?:<!\[CDATA\[)?(.*?)(?:\]\]>)?</title>', item, re.S)
        l = re.search(r'<enclosure[^>]*length="(\d+)"', item)
        if not (t and l):
            continue
        m = EP_RE.search(H.unescape(t.group(1)))
        if m:
            ep = int(m.group(1))
            out[ep] = max(out.get(ep, 0), int(l.group(1)))
    return out


def runs(eps):
    if not eps:
        return []
    out, start, prev = [], eps[0], eps[0]
    for e in eps[1:]:
        if e == prev + 1:
            prev = e
        else:
            out.append((start, prev))
            start = prev = e
    out.append((start, prev))
    return sorted(out, key=lambda r: -(r[1] - r[0]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('keyword')
    ap.add_argument('--proxy', default='http://127.0.0.1:10808',
                    help="默认 http://127.0.0.1:10808；传 '' 关闭代理")
    ap.add_argument('--json', dest='json_out')
    ap.add_argument('--min-res', type=int, default=720,
                    help='连续段与推荐起点只统计不低于该分辨率的集（默认 720）')
    args = ap.parse_args()

    page, titles, best = collect(args.keyword, args.proxy)
    print(f'══ 「{args.keyword}」页面 {len(page)}B ｜ 标题 {len(titles)} 条 ｜ 带集号的不同集 {len(best)} 个')
    if not best:
        print('  ⚠️ 0 个集号：先确认代理是否生效、关键词是否要对（中文名/英文名/短关键词各试一遍）')
        return 2

    eps = sorted(best)
    print(f'  集号范围 {eps[0]} ~ {eps[-1]}，缺口 {eps[-1] - len(eps)} 集')

    good = [e for e in eps if best[e][0][0] >= args.min_res]
    gr = runs(good)
    print(f'\n── 连续段（≥{args.min_res}p，按长度降序，前 8 段）')
    for a, b in gr[:8]:
        print(f'   {a:>4} – {b:<4}  {b - a + 1:>4} 集')
    if gr:
        a, b = gr[0]
        print(f'   → 能连续观看的最佳起点：第 {a} 集（到第 {b} 集）')
    if eps[0] > 1:
        print(f'   → 第 1 ~ {eps[0] - 1} 集无源，不要对用户说「可以从第一集开始」')

    print('\n── 按百集分段的画质分布（找画质分水岭）')
    lo = (eps[0] // 100) * 100 + 1
    hi = eps[-1]
    for a in range(lo, hi + 1, 100):
        b = min(a + 99, hi)
        seg = [e for e in eps if a <= e <= b]
        if not seg:
            continue
        c = collections.Counter(best[e][0][0] for e in seg)
        print(f'   集{a:>4}-{b:<4} 可下 {len(seg):>3} 集  ' +
              ' / '.join(f'{r}p {n}' for r, n in sorted(c.items(), reverse=True)))

    rss = sizes_from_rss(args.keyword, args.proxy)
    known = [v for k, v in rss.items() if k in best]
    if known:
        avg = sum(known) / len(known)
        print(f'\n  已知体积 {len(known)} 集，单集均值 {avg / 1024**2:.0f}MB')
        for a, b in gr[:3]:
            est = [rss[e] for e in range(a, b + 1) if e in rss]
            if est:
                tot = sum(est) / len(est) * (b - a + 1) / 1024**3
                print(f'    下 {a}-{b}（{b - a + 1} 集）约 {tot:.0f}GB')

    print('\n── 最早 8 集（用户问「从第一集开始」时给他看这个）')
    for e in eps[:8]:
        (res, gb), t = best[e]
        print(f'   集{e:>4}  {res}p  {"简体" if gb else "非简标"}  {t[:76]}')

    if args.json_out:
        p = pathlib.Path(args.json_out)
        p.write_text(json.dumps(
            {str(k): {'res': v[0][0], 'gb': v[0][1], 'title': v[1]} for k, v in best.items()},
            ensure_ascii=False, indent=1), encoding='utf-8')
        print(f'\n落盘 → {p}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
