#!/opt/data/.venv/bin/python3
# -*- coding: utf-8 -*-
"""失败投递补发 — 微信 iLink 会话窗口导致的 cron 投递失败自动补发

背景：iLink 不允许在会话窗口外主动推送（ret=-2 session not ready）。
cron 任务本身全部执行成功，只是消息没送出去，14 天里失败率约 30%。

机制：
  1. 查 executions 表，找出最近 N 小时内 delivery_outcome='failed' 的运行
  2. 读它们对应的 output/<job_id>/<时间戳>.md
  3. 有未补发的就 print 到 stdout —— cron 会把 stdout 投递到微信
  4. 本轮投递是否成功，由 *下一轮* 读自己上一条 execution 的 delivery_outcome 判断：
     - 上轮 delivered  → 说明上轮打印的内容已经送到，标记已补发
     - 上轮 failed     → 说明上轮没送到，本轮重新打印同一份
     这样既不会重复轰炸，也不会丢。

无待补发内容时 stdout 完全为空 → cron 不投递、不打扰。
"""
import json
import pathlib
import sqlite3
import sys
from datetime import datetime, timedelta, timezone

CST = timezone(timedelta(hours=8))
HOME = pathlib.Path('/opt/data')
DB = HOME / 'cron' / 'executions.db'
JOBS = HOME / 'cron' / 'jobs.json'
OUTROOT = HOME / 'cron' / 'output'
STATE = HOME / 'cron' / '.redeliver_state.json'

SELF_NAME = '失败投递补发'
LOOKBACK_HOURS = 12        # 只补发 12 小时内的
MAX_PER_RUN = 3            # 单次最多补发几条，避免刷屏
MAX_CHARS = 1500           # 单条正文上限（微信单条约 2000 字符，留余量）

# 这些 job 的失败不需要补发（空输出任务 / 本身就是通知类）
SKIP_JOBS = {'aae86abc9bc3'}   # 扫描件OCR补入库重试：正常是空输出


def load_names():
    try:
        d = json.loads(JOBS.read_text())
    except Exception:
        return {}, {}
    jobs = d if isinstance(d, list) else d.get('jobs', [])
    # jobs.json 的主键字段是 'id'（不是 'job_id'），写错会导致任务名解析不出来
    def key(j):
        return j.get('id') or j.get('job_id')
    by_id = {key(j): j.get('name') or key(j) for j in jobs}
    by_name = {v: k for k, v in by_id.items()}
    return by_id, by_name


def extract_body(raw):
    """从 output 文件里抽出真正要发的内容。

    两种形态：
      - 脚本类 job（no_agent=True）：文件就是脚本 stdout，直接用
      - agent 类 job：文件是完整会话记录（含 prompt、工具输出），
        正文在 '## Response' 之后。思源同步那份有 53KB，整份发出去会炸微信。
    """
    txt = raw
    # 去掉 cron 给 output 文件加的头部（# Cron Job / **Job ID** / **Run Time** / **Mode** / ---）
    if txt.lstrip().startswith('# Cron Job:'):
        parts = txt.split('\n---\n', 1)
        if len(parts) == 2:
            txt = parts[1]
    marker = '## Response'
    if marker in txt:
        txt = txt.split(marker, 1)[1]
    txt = txt.strip()
    # 再兜底：去掉尾部的元信息行
    for tail in ('**Response Characters:**', 'Response Characters:'):
        if tail in txt:
            txt = txt.split(tail, 1)[0].strip()
    if len(txt) > MAX_CHARS:
        txt = txt[:MAX_CHARS].rstrip() + '\n\n…（内容过长已截断）'
    return txt


def last_self_outcome(job_id):
    """自己上一条 execution 的 delivery_outcome，用来判断上轮补发是否送达。"""
    if not job_id:
        return None
    try:
        c = sqlite3.connect(DB)
        # 🚨 必须排除本轮自己：cron 在脚本启动前就写好了 execution 行，
        #   本行的 delivery_outcome 还是 NULL。取最新一条 *已结算* 的记录才是上轮。
        r = c.execute(
            "SELECT delivery_outcome FROM executions "
            "WHERE job_id=? AND delivery_outcome IS NOT NULL "
            "ORDER BY rowid DESC LIMIT 1", (job_id,)
        ).fetchone()
        c.close()
        return r[0] if r else None
    except Exception:
        return None


def find_failed(window_start):
    """返回 [(job_id, name, started_at, output_path)]，按时间升序。"""
    by_id, _ = load_names()
    out = []
    try:
        c = sqlite3.connect(DB)
        c.row_factory = sqlite3.Row
        rows = c.execute(
            "SELECT job_id, started_at, delivery_outcome FROM executions "
            "WHERE delivery_outcome='failed' AND started_at >= ? "
            "ORDER BY started_at ASC", (window_start,)
        ).fetchall()
        c.close()
    except Exception:
        return out

    for r in rows:
        jid = r['job_id']
        if jid in SKIP_JOBS:
            continue
        try:
            dt = datetime.fromisoformat(r['started_at'])
        except Exception:
            continue
        # 🚨 output 文件名用的是 **结束时间**，跟 started_at 差几秒到几十秒
        #   （思源同步 12:05:51 开始、12:06:16 落盘），按开始时间去 glob 会漏。
        #   改成：在 job 的 output 目录里找时间最接近的那份，容差 ±15 分钟。
        d = OUTROOT / jid
        if not d.is_dir():
            continue
        best, best_gap = None, None
        for p in d.glob('*.md'):
            try:
                ft = datetime.strptime(p.stem[:19], '%Y-%m-%d_%H-%M-%S').replace(tzinfo=dt.tzinfo)
            except Exception:
                continue
            gap = abs((ft - dt).total_seconds())
            if gap <= 900 and (best_gap is None or gap < best_gap):
                best, best_gap = p, gap
        if best is None:
            continue
        out.append((jid, by_id.get(jid, jid), r['started_at'], best))
    return out


def main():
    now = datetime.now(CST)
    by_id, by_name = load_names()
    self_id = by_name.get(SELF_NAME)

    # ① 上轮补发送达了 → 把当时打印的条目标记为已补发
    state = {}
    if STATE.exists():
        try:
            state = json.loads(STATE.read_text())
        except Exception:
            state = {}
    state.setdefault('sent', {})
    state.setdefault('inflight', {})

    prev = last_self_outcome(self_id)
    if prev == 'delivered' and state['inflight']:
        for k in list(state['inflight']):
            state['sent'][k] = now.isoformat()
        state['inflight'] = {}
    elif prev in ('failed', None) and state['inflight']:
        # 上轮没送到，本轮继续重打这批
        pass

    window_start = (now - timedelta(hours=LOOKBACK_HOURS)).isoformat()
    failed = find_failed(window_start)

    pending = [
        f for f in failed
        if f"{f[0]}|{f[2]}" not in state['sent']
    ]

    if not pending:
        # 清掉过期 inflight，写回状态后静默退出（stdout 为空 = cron 不投递）
        state['inflight'] = {}
        STATE.write_text(json.dumps(state, ensure_ascii=False, indent=1))
        return 0

    pending = pending[:MAX_PER_RUN]
    chunks = []
    keys = []
    for jid, name, started, path in pending:
        try:
            raw = path.read_text(encoding='utf-8', errors='ignore')
        except Exception:
            continue
        body = extract_body(raw)
        if not body:
            state['sent'][f"{jid}|{started}"] = now.isoformat()
            continue
        t = started[:16].replace('T', ' ')
        chunks.append(f"📮 【补发】{name}（原定 {t}）\n\n{body}")
        keys.append(f"{jid}|{started}")

    if not chunks:
        state['inflight'] = {}
        STATE.write_text(json.dumps(state, ensure_ascii=False, indent=1))
        return 0

    state['inflight'] = {k: now.isoformat() for k in keys}
    STATE.write_text(json.dumps(state, ensure_ascii=False, indent=1))

    print('\n\n'.join(chunks))
    return 0


if __name__ == '__main__':
    sys.exit(main())
