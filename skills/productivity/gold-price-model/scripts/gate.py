#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""黄金决策门 gate.py —— 输出「决策卡」，不给点值、不给底、不给周度方向断言。

只做一件事：把「价格 / 资金 / 成本 / 宏观」四个维度的可算条件摆出来，
按通过条数给出**分批执行**的分支动作，并把失效线提前写死。

用法：
  python3 gate.py                                  # 用默认参数出卡
  python3 gate.py --threshold 800 --hold-g 1.5573 --cost 770.56
  python3 gate.py --event "2026-12-10 03:00 FOMC议息结果" --event-pending
  python3 gate.py --capital 40000                  # 首批预算上限

数据源（全部直连，不依赖代理）：
  上金所 Au99.99 日线  → 东财 push2his secid=118.AU9999
  伦敦金现 XAU         → 新浪 hq.sinajs.cn/hf_XAU
  USDCNY               → 东财 push2（多 secid 兜底）
可缺失但会明确标注的：
  GLD 吨位             → data/gld_tonnes.csv（date,tonnes）；缺则资金维度记「缺失」
  10Y TIPS             → data/factors.csv 的 tips10y 列（需代理采集）；缺则宏观记「缺失」
"""
import argparse, csv, json, os, ssl, subprocess, sys, urllib.request
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(os.path.dirname(HERE), 'data')
UA = {'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)',
      'Referer': 'https://quote.eastmoney.com'}


def _get(url, header=None, timeout=15):
    """东财/新浪都会拒 python 的 TLS 指纹（RemoteDisconnected），走 curl 实测可用；
    urllib 作兜底。证书校验保持开启。"""
    h = dict(UA)
    if header:
        h.update(header)
    cmd = ['curl', '-sS', '-m', str(timeout), '-L']
    for k, v in h.items():
        cmd += ['-H', f'{k}: {v}']
    cmd.append(url)
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout + 5)
        if r.returncode == 0 and r.stdout.strip():
            return r.stdout
    except Exception:
        pass
    req = urllib.request.Request(url, headers=h)
    return urllib.request.urlopen(req, timeout=timeout,
                                  context=ssl.create_default_context()).read().decode('utf-8', 'ignore')


def fetch_au(n=400):
    """上金所 Au99.99 日线收盘 [(date, close), ...] 升序。
    主源：上金所官网 graph/Dailyhq（权威、2400+ 交易日、直连可用）
    备源：东财 push2his（会 SSL 抽风，做兜底）
    """
    try:
        body = _get('https://www.sge.com.cn/graph/Dailyhq?instid=Au99.99',
                    {'Referer': 'https://www.sge.com.cn/',
                     'X-Requested-With': 'XMLHttpRequest',
                     'Content-Type': 'application/x-www-form-urlencoded'})
        js = json.loads(body)
        rows = js['time']          # [date, open, close, low, high]
        out = [(r[0], float(r[2])) for r in rows]
        return out[-n:]
    except Exception:
        pass
    url = ('https://push2his.eastmoney.com/api/qt/stock/kline/get?'
           'secid=118.AU9999&fields1=f1,f2,f3,f4,f5&fields2=f51,f53&klt=101&fqt=0'
           f'&end=20500101&lmt={n}')
    js = json.loads(_get(url))
    return [(k.split(',')[0], float(k.split(',')[1])) for k in js['data']['klines']]


def fetch_sina():
    """一次取回：伦敦金现 XAU、上金所当日盘中 gds_AU9999、USDCNY。"""
    txt = _get('https://hq.sinajs.cn/list=hf_XAU,gds_AU9999,USDCNY',
               {'Referer': 'https://finance.sina.com.cn'})
    got = {}
    for line in txt.splitlines():
        if '="' not in line:
            continue
        key = line.split('hq_str_')[1].split('=')[0]
        body = line.split('"')[1].split(',')
        got[key] = body
    res = {}
    if 'hf_XAU' in got:
        res['xau'] = float(got['hf_XAU'][0])
    if 'USDCNY' in got:
        res['usdcny'] = float(got['USDCNY'][1])
    if 'gds_AU9999' in got:
        b = got['gds_AU9999']       # 现价,?,开,现,高,低,时间,昨收,...
        res['intraday'] = {'px': float(b[0]), 'open': float(b[2]), 'high': float(b[4]),
                           'low': float(b[5]), 'time': b[6], 'prev': float(b[7]),
                           'date': b[12] if len(b) > 12 else ''}
    return res


def rsi(closes, n=14):
    if len(closes) < n + 1:
        return None
    g = l = 0.0
    for i in range(-n, 0):
        ch = closes[i] - closes[i - 1]
        g += max(ch, 0); l += max(-ch, 0)
    if l == 0:
        return 100.0
    rs = (g / n) / (l / n)
    return 100 - 100 / (1 + rs)


def fetch_tips():
    """10Y TIPS 实际收益率（美财政部 daily real yield curve，直连可用）。
    返回 (最新值, 5个观测日前差值bp, 最新日期, 5日前日期)。"""
    yr = datetime.now().year
    url = ('https://home.treasury.gov/resource-center/data-chart-center/interest-rates/'
           f'daily-treasury-rates.csv/{yr}/all?type=daily_treasury_real_yield_curve'
           f'&field_tdr_date_value={yr}&page&_format=csv')
    txt = _get(url, timeout=25)
    rows = [r.split(',') for r in txt.strip().splitlines()[1:] if r.count(',') >= 5]
    # 返回按日期倒序（最新在前）
    rows = [r for r in rows if r[3]]
    if len(rows) < 6:
        return None, None, None, None
    def d2i(dt):
        m, d, y = dt.split('/')
        return datetime(int(y), int(m), int(d))
    rows.sort(key=lambda r: d2i(r[0]), reverse=True)
    now, ago = float(rows[0][3]), float(rows[5][3])
    return now, (now - ago) * 100, rows[0][0], rows[5][0]


def gld_5d_tonnes():
    """GLD 近 5 个观测日净增持（吨）。文件不存在或不足 6 行则返回 None。"""
    p = os.path.join(DATA, 'gld_tonnes.csv')
    if not os.path.exists(p):
        return None, None
    rows = [r for r in csv.reader(open(p, encoding='utf-8')) if r and r[0][:2] == '20']
    if len(rows) < 6:
        return None, None
    try:
        now, ago = float(rows[-1][1]), float(rows[-6][1])
    except ValueError:
        return None, None
    return now - ago, rows[-1][0]


def tips_5d():
    """TIPS 最新值与 5 个观测日前之差（bp）。读 factors.csv。"""
    p = os.path.join(DATA, 'factors.csv')
    if not os.path.exists(p):
        return None, None, None
    rows = list(csv.DictReader(open(p, encoding='utf-8')))
    rs = [r for r in rows if r.get('tips10y') not in (None, '', 'nan')]
    if len(rs) < 6:
        return None, None, None
    try:
        now = float(rs[-1]['tips10y']); ago = float(rs[-6]['tips10y'])
    except ValueError:
        return None, None, None
    return now, (now - ago) * 100, rs[-1].get('tips_date', '')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--threshold', type=float, default=800.0, help='整数关口（元/克）')
    ap.add_argument('--hold-g', type=float, default=1.5573, help='现有持仓克数')
    ap.add_argument('--cost', type=float, default=770.56, help='持仓成本价 元/克')
    ap.add_argument('--port-price', type=float, default=None, help='招行客户卖出价（有则算渠道溢价）')
    ap.add_argument('--spread-pct', type=float, default=1.30, help='来回交易成本率 %%（默认上金所口径 1.30）')
    ap.add_argument('--gld-tonnes', type=float, default=None, dest='gld_tonnes',
                    help='GLD 近5个观测日净增持吨数（手工传入，覆盖本地 csv）')
    ap.add_argument('--event', default=None, help='下一道事件门，如 "2026-12-10 03:00 FOMC议息结果"')
    ap.add_argument('--event-pending', action='store_true', help='该事件尚未落地 → 结论只能是「等」')
    ap.add_argument('--capital', type=float, default=None, help='首批预算（元），默认按缺口 30%% 估')
    ap.add_argument('--total', type=float, default=1_200_000, help='总资产（元）')
    ap.add_argument('--target-lo', type=float, default=0.10)
    ap.add_argument('--target-hi', type=float, default=0.15)
    ap.add_argument('--held-value', type=float, default=38_000, help='现有黄金市值（元，含其他渠道）')
    a = ap.parse_args()

    out, notes, info = [], [], []
    try:
        au = fetch_au(70)
    except Exception as e:
        print(f'❌ 取不到上金所行情（{e}）；先跑 gold-price-model/scripts/collect.py 或稍后再试。')
        sys.exit(1)

    dates = [x[0] for x in au]
    cl = [x[1] for x in au]
    px = cl[-1]
    chg = (px / cl[-2] - 1) * 100
    ma20 = sum(cl[-20:]) / 20
    ma60 = sum(cl[-60:]) / 60 if len(cl) >= 60 else None
    r14 = rsi(cl)
    # 关口连续收盘天数
    streak = 0
    for c in reversed(cl):
        if c >= a.threshold:
            streak += 1
        else:
            break
    hi20 = max(cl[-20:])
    ret5 = (px / cl[-6] - 1) * 100 if len(cl) >= 6 else None
    # 5 日 1σ 波动（用近 20 日日收益率）
    rs = [(cl[i] / cl[i - 1] - 1) for i in range(len(cl) - 20, len(cl))]
    mu = sum(rs) / len(rs)
    sd = (sum((x - mu) ** 2 for x in rs) / (len(rs) - 1)) ** 0.5
    sig5 = sd * (5 ** 0.5) * 100

    # 溢价 + 当日盘中
    prem = None
    intraday = {}
    try:
        sq = fetch_sina()
        intraday = sq.get('intraday') or {}
        if sq.get('xau') and sq.get('usdcny'):
            parity = sq['xau'] / 31.1035 * sq['usdcny']
            prem = (px / parity - 1) * 100
            info.append(f'溢价换算：XAU {sq["xau"]:.2f} USD/oz × USDCNY {sq["usdcny"]:.4f} ÷ 31.1035 = {parity:.2f} 元/克')
    except Exception as e:
        notes.append(f'伦敦金/USDCNY 取数失败（{e}），溢价维度缺失')

    gld_d, gld_date = gld_5d_tonnes()
    if a.gld_tonnes is not None:
        gld_d, gld_date = a.gld_tonnes, '命令行传入'
    tips_now, dtips, tips_date = None, None, None
    tips_ago_date = None
    try:
        tips_now, dtips, tips_date, tips_ago_date = fetch_tips()
    except Exception as e:
        notes.append(f'TIPS 直连取数失败（{e}），回落本地 factors.csv')
    if dtips is None:
        tips_now, dtips, tips_date = tips_5d()

    # ===== 四维判定 =====
    conds = []   # (代号, 名称, 通过?, 说明)
    floor = a.threshold * (1 - a.spread_pct / 100)
    c1 = streak >= 3 and px >= floor
    conds.append(('G1', '价格·站稳', c1,
                  f'连续 {streak} 个交易日收盘 ≥ {a.threshold:.0f}；失效线 {floor:.2f}（关口−{a.spread_pct:.1f}%）'))
    if gld_d is None:
        conds.append(('G2', '资金·同向', None, 'GLD 吨位数据缺失（data/gld_tonnes.csv）→ 本条不计入'))
    else:
        conds.append(('G2', '资金·同向', gld_d > 0,
                      f'GLD 近 5 个观测日 {gld_d:+.2f} 吨（{gld_date}）'))
    ok_cost = (prem is not None and prem <= 1.0 and sig5 / a.spread_pct >= 2)
    if prem is None:
        conds.append(('G3', '成本·剩余空间', None, '溢价数据缺失 → 本条不计入'))
    else:
        conds.append(('G3', '成本·剩余空间', ok_cost,
                      f'国内溢价 {prem:+.2f}%（阈值 ≤+1.00%）；5日1σ {sig5:.2f}% ÷ 成本 {a.spread_pct:.2f}% = {sig5/a.spread_pct:.2f}×（阈值 ≥2）'))
    if dtips is None:
        conds.append(('G4', '宏观·不逆风', None, 'TIPS 数据缺失（数据源需代理）→ 本条不计入'))
    else:
        conds.append(('G4', '宏观·不逆风', dtips <= 10,
                      f'10Y TIPS {tips_now:.2f}%，5观测日 {dtips:+.0f}bp（阈值 ≤+10bp）'))

    valid = [c for c in conds if c[2] is not None]
    passed = sum(1 for c in valid if c[2])
    nvalid = len(valid)

    # 缺口与首批
    lo, hi = a.total * a.target_lo, a.total * a.target_hi
    gap = max(0.0, lo - a.held_value)
    cap = a.capital if a.capital else gap * 0.30

    # ===== 出卡 =====
    W = 46
    print('═' * W)
    print(f'【黄金决策卡】{dates[-1]}（上金所收盘口径）')
    print('═' * W)
    print('一、现状')
    r5 = f'，5日 {ret5:+.2f}%' if ret5 is not None else ''
    print(f'  · 价格  Au99.99 {px:.2f} 元/克（{chg:+.2f}%）{r5}')
    print(f'         MA20 {ma20:.2f}（距其 {(px/ma20-1)*100:+.2f}%），20日高 {hi20:.2f}'
          + (f'，MA60 {ma60:.2f}' if ma60 else '') + (f'，RSI14 {r14:.1f}（仅背景）' if r14 else ''))
    print(f'         {streak} 日收盘站上 {a.threshold:.0f}{"（已达 3 日门槛）" if streak >= 3 else f"（门槛 3 日，差 {3-streak} 日）"}')
    if intraday and intraday.get('date', '') > dates[-1]:
        ip = intraday['px']
        print(f'         当日盘中 {ip:.2f}（{intraday["time"]}，高 {intraday["high"]:.2f} / 低 {intraday["low"]:.2f}）'
              f'—— 盘中不算收盘，判定只用上一完整交易日 {dates[-1]} 的 {px:.2f}')
    print(f'  · 资金  ' + (f'GLD 近5观测日 {gld_d:+.2f} 吨（{gld_date}）' if gld_d is not None
                          else 'GLD 吨位缺数据，资金维度此卡不参与判定'))
    print(f'  · 成本  来回成本率 {a.spread_pct:.2f}%；5日1σ {sig5:.2f}%'
          + (f'；国内溢价 {prem:+.2f}%' if prem is not None else '；溢价缺数据')
          + (f'；招行客户卖出价 {a.port_price:.2f}，较上金所收盘 {(a.port_price/px-1)*100:+.2f}%' if a.port_price else ''))
    print(f'  · 宏观  ' + (f'10Y TIPS {tips_now:.2f}%（{tips_date}），较 5 个观测日前（{tips_ago_date or "—"}）{dtips:+.0f}bp' if dtips is not None
                          else 'TIPS 缺数据（需代理），宏观维度此卡不参与判定'))
    print(f'  · 持仓  {a.hold_g:.4f} 克，成本 {a.cost:.2f}，现浮盈 {(px-a.cost)*a.hold_g:+.2f} 元'
          f'（{(px/a.cost-1)*100:+.2f}%）')
    print(f'  · 仓位  黄金 {a.held_value/10000:.1f} 万 / 总资产 {a.total/10000:.0f} 万 = {a.held_value/a.total*100:.1f}%'
          f'，目标 {a.target_lo*100:.0f}–{a.target_hi*100:.0f}%（{lo/10000:.0f}–{hi/10000:.0f} 万），缺口 {gap/10000:.1f} 万')

    print('\n二、判定（事件后第一个**完整交易日收盘**判定，不用盘中价）')
    if a.event:
        tag = '尚未落地 → 本卡结论只能是「等」' if a.event_pending else '已落地，可判定'
        print(f'  事件门：{a.event}（{tag}）')
    for code, name, ok, detail in conds:
        mark = '✔' if ok else ('—' if ok is None else '✘')
        print(f'  {mark} {code} {name}：{detail}')
    print(f'\n  通过 {passed}/{nvalid}' + (f'（另有 {len(conds)-nvalid} 条因缺数据不计）' if nvalid < 4 else ''))

    print('\n三、动作')
    if a.event and a.event_pending:
        print('  → 等事件。现在不动，不加仓也不减仓；事件后按上面四条逐项打勾再回本卡。')
    elif passed == nvalid == 4:
        print(f'  → 四条全过：首批 {cap/10000:.1f} 万（缺口 {gap/10000:.1f} 万的 {cap/gap*100 if gap else 0:.0f}%），限价买入。')
        print(f'     当日涨幅 >1.5% 不追，等回踩 {a.threshold:.0f}–{floor:.0f} 区间再执行。')
    elif passed >= 3:
        print(f'  → {passed}/{nvalid} 过：半批 {cap/2/10000:.1f} 万先建，剩余挂条件——'
              f'下一交易日收盘仍在 {floor:.0f} 上方则补另一半。')
    else:
        print(f'  → {passed}/{nvalid} 过：不加仓。下一道门：{a.event or "下一个宏观事件"}；'
              f'期间只做持仓维护。')

    print('\n四、失效线（提前写死，触发即回到观察，不解释、不改条件）')
    print(f'  · 收盘跌破 {floor:.2f}（关口 −{a.spread_pct:.1f}%）→ 本卡作废')
    print('  · 单日 Au99.99 跌幅 > 3% → 暂停加仓 3 个交易日')
    print('  · 国内溢价 > +3% → 暂停买入（历史：2026-01-30 溢价 +9.81%，两日后塌至 −0.94%，上金所单日 −12%）')
    print(f'  · 浮亏 > 8%（成本 {a.cost*0.92:.2f}）→ 复核逻辑，不自动止损')

    print('\n五、不做的事（写在卡里，防止下次自己骗自己）')
    print('  · 不给点值目标价、不给「底部已到」、不给周度方向断言')
    print('  · 不用 RSI 超卖当买点（事件式检验 60 日超额 −5.64%，反向）')
    print('  · 不用「站回 MA20」当右侧确认（20 日超额 −1.03%，反向）')
    print('  · 目标空间不到成本 1.30% 的机会不参与（周波动超过点差的历史占比仅 38%）')
    if info:
        print('\n· ' + '；'.join(info))
    if notes:
        print('⚠ 数据缺口：' + '；'.join(notes))
    print('═' * W)


if __name__ == '__main__':
    main()
