#!/bin/bash
# auto-git-backup: 自动备份 /opt/data 到 GitHub
# 无变更时静默退出（stdout 为空，cron 不投递）
#
# 2026-11-01 修复：之前把 chrome/installs/tools 里的浏览器二进制（199MB、257MB）提交进 git，
# 被 GitHub 单文件 100MB 限制拒收，导致 10-12 起连续 6 次推送失败、提交堆积。
# 现在加两道闸：① .gitignore 排除大目录 ② 提交前扫超限文件，超了就拆下来并告警。
set -u

MAX_MB=90           # 单文件上限，GitHub 硬限 100MB，留 10MB 余量
BIG_DIRS="chrome installs tools"

# 确保代理运行，且**出口真的能通**
# 🚨 2026-11-30 故障：sing-box 进程活着、10808 也在监听，但上游节点 pq.us03.yydjc.top 已死，
#    日志全是 context deadline exceeded。proxy.sh start 只判断 PID 在不在，报「已在运行」就撒手，
#    结果推送报 cannot complete SOCKS5 connection，提交在本地卡了一整周（周一/四两次都失败）。
#    所以这里必须实测出口，不通就自动换节点。
proxy_ok() {
  curl -s -o /dev/null --max-time 8 -x socks5h://127.0.0.1:10808 https://github.com 2>/dev/null
}
bash /opt/data/proxy-skill/proxy.sh start >/dev/null 2>&1
sleep 2
if ! proxy_ok; then
  echo "⚠️ 代理出口不通，自动切换节点…"
  timeout 420 bash /opt/data/proxy-skill/proxy_auto_switch.sh 2>&1 | tail -6
  sleep 2
fi

cd /opt/data || exit 1

# 无变更且没有待推送提交 → 静默退出
DIRTY="$(git status --porcelain)"
AHEAD="$(git rev-list --count origin/main..HEAD 2>/dev/null || echo 0)"
if [ -z "$DIRTY" ] && [ "$AHEAD" -eq 0 ]; then
  exit 0
fi

git add -A

# ── 闸一：超大文件从暂存区拆下来，不让它进提交
BIG=""
while IFS= read -r f; do
  [ -n "$f" ] || continue
  [ -f "$f" ] || continue
  sz=$(stat -c%s "$f" 2>/dev/null || echo 0)
  if [ "$sz" -gt $((MAX_MB * 1048576)) ]; then
    BIG="$BIG$((sz / 1048576))MB  $f"$'\n'
    git restore --staged -- "$f" 2>/dev/null || git rm --cached -q -- "$f" 2>/dev/null
  fi
done < <(git diff --cached --name-only)

if [ -n "$BIG" ]; then
  echo "⚠️ 以下文件超过 ${MAX_MB}MB，已从本次提交中剔除（未删除原文件）："
  printf '%s' "$BIG"
  echo ""
  echo "如果这类目录本就不该进 git，请把它的上级目录加进 /opt/data/.gitignore。"
fi

# ── 闸二：确认大目录没被重新跟踪
for d in $BIG_DIRS; do
  if git ls-files --error-unmatch "$d" >/dev/null 2>&1; then
    echo "⚠️ 目录 $d 仍被 git 跟踪，正在从索引移除（文件保留）"
    git rm -r --cached -q "$d" 2>/dev/null
  fi
done

# ── 没有新内容可提交，但**仍有待推送提交**时绝不能直接退出
# 🚨 否则上次推送失败留下的提交永远补不上：DIRTY 为空 → AHEAD>0 通过首检 → 这里 quiet 为真 → exit 0
if git diff --cached --quiet; then
  if [ "$AHEAD" -eq 0 ]; then
    exit 0
  fi
else
  git commit -q -m "auto backup $(date +%Y-%m-%d)" || exit 0
fi

# ── 推送（失败先换节点重试一次，仍失败才告警）
push_ok=0
git push origin HEAD 2>&1 && push_ok=1
if [ "$push_ok" -eq 0 ]; then
  echo "⚠️ 首次推送失败，切换节点后重试…"
  timeout 420 bash /opt/data/proxy-skill/proxy_auto_switch.sh 2>&1 | tail -6
  sleep 3
  git push origin HEAD 2>&1 && push_ok=1
fi
if [ "$push_ok" -eq 0 ]; then
  echo "❌ 推送失败。常见原因："
  echo "  - 代理不通：bash /opt/data/proxy-skill/proxy.sh status"
  echo "  - 仍有超大文件：git ls-files -z | xargs -0 ls -la 2>/dev/null | awk '\$5>90000000'"
  echo "  - 远端有新提交：git pull --rebase origin main"
  exit 1
fi

echo "✅ 已备份 $(git rev-parse --short HEAD)"
exit 0
