# 微信投递失败与补发机制（2026-11-30 修复记录）

## 现象

用户反馈「cron 有任务没起来」。实际排查结果：**6 个任务全部按时触发、全部 `completed`，
没有一次漏跑**。失败发生在投递环节。

近 14 天 `executions` 表真实统计（`delivery_outcome` 字段）：

| 任务 | 执行 | delivered | failed |
|---|---|---|---|
| 思源笔记同步入库 | 15 | 8 | **7** |
| 每日文档自动入库 | 15 | 5 | **3** |
| 黄金每日简报 | 9 | 6 | **3** |
| auto-git-backup | 4 | 4 | 0 |
| 扫描件OCR补入库 | 685 | —（空输出不投递） | 0 |

合计 **13 / 43 ≈ 30% 投递失败**。`cron_incidents` 无未解决项，所以没有告警堆积，
但用户确实经常收不到简报。

## 根因

微信 iLink 网关报：

```
iLink sendmessage session not ready: ret=-2 errcode=None errmsg=prepare failed
— the user must send the bot a message first (or re-pair)
```

`plugins/platforms/weixin/adapter.py` 第 987 行附近：`-2` 会先**去掉 context_token 重试一次**，
仍失败则 fail-fast。**iLink 不允许在会话窗口外主动推送**——必须用户先发消息。
`weixin.extra` 里的 `send_chunk_retries: 5 / 15s` 只解决分片网络抖动，治不了会话未就绪。

结论：**这是平台限制，改配置无解。** 唯一可行的办法是「失败后等下一次会话窗口再补发」。

## 修复

新增 cron 任务 `失败投递补发`（job_id `7b542815f5a8`，`*/30 8-23 * * *`，`no_agent=true`，
脚本 `redeliver_failed.py`）。

逻辑：

1. 查 `executions` 里最近 12 小时 `delivery_outcome='failed'` 的行
2. 找到对应 `cron/output/<job_id>/*.md`，抽出要发的正文
3. 打印到 stdout → cron 自动投递到微信
4. **两相确认**：打印时写 `inflight`；下一轮读自己**最新一条已结算**的
   `delivery_outcome`，若是 `delivered` 才把 `inflight` 转 `sent`；若是 `failed` 就重打同一份。
   这样既不重复轰炸，也不会丢。

无待补发内容时 stdout 完全为空 → cron 不投递 → 不打扰。

## 三个坑（写新脚本时会再遇到）

1. **`jobs.json` 的主键字段是 `id`，不是 `job_id`**。读错会导致任务名全解析不出来
   （列表里显示一串十六进制哈希）。兼容写法 `j.get('id') or j.get('job_id')`。
2. **output 文件名用的是「结束时间」，不是 `started_at`**。
   思源同步 12:05:51 开始、文件却叫 `2026-11-30_12-06-16.md`，按开始时间 glob 必然漏。
   改为「在 job 的 output 目录里找时间最接近的一份，容差 ±15 分钟」。
3. **`last_self_outcome` 必须排除本轮自己**。cron 在脚本启动前就写好了本轮的 execution 行
   （`delivery_outcome` 还是 NULL），不加 `AND delivery_outcome IS NOT NULL` 会永远返回 None，
   导致每轮重复打印同一份内容。

另外：agent 类任务（非 `no_agent`）的 output 文件是**完整会话记录**，
思源同步那份有 53KB，混着 prompt 和工具输出。必须切 `## Response` 取正文，
否则整份发出去会撑爆微信单条消息上限。脚本类任务的 output 是纯 stdout，另有一个
`# Cron Job: ... \n---\n` 的头部需要剥掉。

## 验收

- 最小环境跑通：`env -i HOME=/opt/data PATH=/usr/bin:/bin /opt/data/.venv/bin/python3 /opt/data/scripts/redeliver_failed.py` → exit 0
- 实跑补发 2 条（思源 12:05、黄金 13:45），`delivery_outcome=delivered`
- 幂等：紧接着再跑一次输出 **0 字节**，`inflight` 已全部转入 `sent`

## 下次怎么查

```bash
# 看每个任务真实的投递成败
sqlite3 /opt/data/cron/executions.db \
  "SELECT job_id, delivery_outcome, COUNT(*) FROM executions
   WHERE started_at >= date('now','-14 day') GROUP BY job_id, delivery_outcome;"

# 看未解决的告警
sqlite3 /opt/data/cron/executions.db \
  "SELECT job_id,failure_type,state,error FROM cron_incidents WHERE state NOT IN ('resolved','closed');"

# 手动触发一次补发
#   cronjob_manage(action='run', job_id='7b542815f5a8')
```

## 遗留

`知识库月度健康巡检`（`f1e56e8511d3`）的 `last_error` 还挂着 11-01 的旧账
（`uv: command not found`）。脚本当时已改为 `/opt/data/.venv/bin/python3`，
已手工触发验证通过，12-01 20:00 正常跑后该字段会被覆盖。
