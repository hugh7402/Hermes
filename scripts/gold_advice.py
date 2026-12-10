#!/opt/data/.venv/bin/python3
# -*- coding: utf-8 -*-
"""黄金每日决策卡 —— cron 投递用包装器（no_agent，不经模型）。

cron 环境是残缺的：PATH 短、HOME 可能不同。所以这里只用绝对路径，
不依赖 shell 配置，也不引第三方运行器。

输出即投递内容：微信单条约 2000 字符硬限，正文控制在 MAX_CHARS 以内。
非交易日/数据未更新时不沉默（用户要知道今天为什么没新结论），但会明说。
"""
import json
import os
import subprocess
import sys
from datetime import date, datetime, timedelta

PY = '/opt/data/.venv/bin/python3'
GATE = '/opt/data/skills/productivity/gold-price-model/scripts/gate.py'
DATA = '/opt/data/skills/productivity/gold-price-model/data'
CFG = os.path.join(DATA, 'gate_config.json')
STATE = os.path.join(DATA, 'gate_state.json')
MAX_CHARS = 1800

DEFAULT_CFG = {
    "threshold": 800,
    "hold_g": 1.5573,
    "cost": 770.56,
    "total": 1200000,
    "target_lo": 0.10,
    "target_hi": 0.15,
    "held_value": 38000,
    "spread_pct": 1.30,
    "event": None,
    "event_pending": False,
    "gld_tonnes": None
}


def load_json(p, default):
    try:
        with open(p, encoding='utf-8') as f:
            d = json.load(f)
        if isinstance(default, dict):
            base = dict(default); base.update(d)
            return base
        return d
    except Exception:
        return default


def save_json(p, d):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='utf-8') as f:
        json.dump(d, f, ensure_ascii=False, indent=1)


def main():
    cfg = load_json(CFG, DEFAULT_CFG)
    if not os.path.exists(CFG):
        save_json(CFG, cfg)
    state = load_json(STATE, {})

    # GLD 吨位：配置文件给了就用；否则看本地 csv 是否够新（超过 4 天视为过期，不喂）
    gld = cfg.get('gld_tonnes')
    if gld is None:
        p = os.path.join(DATA, 'gld_tonnes.csv')
        try:
            rows = [r for r in open(p, encoding='utf-8').read().splitlines()
                    if r[:2] == '20']
            if rows:
                d0 = datetime.strptime(rows[-1].split(',')[0][:10], '%Y-%m-%d').date()
                if (date.today() - d0).days <= 4:
                    pass  # 让 gate.py 自己读 csv
                else:
                    cfg['_gld_stale'] = str(d0)
        except Exception:
            pass

    cmd = [PY, GATE,
           '--threshold', str(cfg['threshold']),
           '--hold-g', str(cfg['hold_g']),
           '--cost', str(cfg['cost']),
           '--total', str(cfg['total']),
           '--target-lo', str(cfg['target_lo']),
           '--target-hi', str(cfg['target_hi']),
           '--held-value', str(cfg['held_value']),
           '--spread-pct', str(cfg['spread_pct'])]
    if cfg.get('port_price'):
        cmd += ['--port-price', str(cfg['port_price'])]
    if gld is not None:
        cmd += ['--gld-tonnes', str(gld)]
    if cfg.get('event'):
        cmd += ['--event', str(cfg['event'])]
        if cfg.get('event_pending'):
            cmd.append('--event-pending')

    r = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
    if r.returncode != 0 or not r.stdout.strip():
        err = (r.stderr or r.stdout or '').strip().splitlines()
        print('⚠ 黄金决策卡生成失败（' + datetime.now().strftime('%m-%d %H:%M') + '）')
        print('退出码 ' + str(r.returncode) + '；最后一行：' + (err[-1][:300] if err else '无输出'))
        print('排查：1) 网络是否通 www.sge.com.cn 2) 手工跑 ' + GATE)
        return 1

    card = r.stdout.strip()
    lines = card.splitlines()

    # 抽结论行（三、动作 之下第一行）
    action = ''
    for i, ln in enumerate(lines):
        if ln.startswith('三、动作'):
            for j in range(i + 1, min(i + 6, len(lines))):
                if lines[j].strip():
                    action = lines[j].strip()
                    break
            break

    # 数据新鲜度
    warn = []
    au_date = ''
    for ln in lines:
        if ln.startswith('【黄金决策卡】'):
            au_date = ln.split('】')[1].split('（')[0]
            break
    if au_date:
        try:
            gap = (date.today() - datetime.strptime(au_date, '%Y-%m-%d').date()).days
            if gap >= 3:
                warn.append(f'⚠ 最新收盘仍是 {au_date}（距今 {gap} 天），可能休市或数据未更新')
        except Exception:
            pass
    if state.get('last_au_date') == au_date:
        warn.append('⚠ 与上一次推送的收盘日相同，本卡没有新行情')
    if cfg.get('_gld_stale'):
        warn.append(f'⚠ GLD 吨位本地文件停在 {cfg["_gld_stale"]}，资金维度按缺失处理')

    head = ['🟡 黄金决策卡 · ' + datetime.now().strftime('%m-%d %H:%M')]
    if action:
        head.append(action.replace('→ ', '结论：', 1))
    if warn:
        head += warn
    body = '\n'.join(head) + '\n\n' + card

    if len(body) > MAX_CHARS:
        body = body[:MAX_CHARS - 30] + '\n…（超长截断，完整卡见 output/）'

    print(body)
    state['last_au_date'] = au_date
    state['last_run'] = datetime.now().isoformat(timespec='seconds')
    save_json(STATE, state)
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except Exception as e:
        print(f'⚠ 黄金决策卡包装器异常：{type(e).__name__}: {e}')
        sys.exit(1)
