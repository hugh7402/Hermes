# 升级回退清单（2026-12-04）

本次批量升级的全部前置版本。回退时按此精确回退，不要只回退主包——
markitdown 的转换能力依赖 markdownify/urllib3/soupsieve 这几个，只降主包会处于不一致状态。

## markitdown 0.1.6 → 0.1.10

连带变更的依赖（uv 实际输出的全量增量）：

| 包 | 升级前 | 升级后 |
|---|---|---|
| markitdown | 0.1.6 | **0.1.10** |
| markdownify | 1.2.3 | 1.2.4 |
| numpy | 2.5.1 | 2.5.5 |
| onnxruntime | 1.27.0 | 1.32.0 |
| packaging | 26.2 | 26.4 |
| protobuf | 7.35.1 | 7.36.2 |
| soupsieve | 2.8.4 | 4.1.4 |
| urllib3 | 2.7.0 | 2.8.0 |

回退命令（**整体回退，不要逐个降**）：

```bash
cd /opt/data
uv pip install --python /opt/data/.venv/bin/python3 \
  markitdown==0.1.6 markdownify==1.2.3 numpy==2.5.1 onnxruntime==1.27.0 \
  packaging==26.2 protobuf==7.35.1 soupsieve==2.8.4 urllib3==2.7.0
```

> 回退时要挂代理（`export HTTPS_PROXY=http://127.0.0.1:10808`），
> 否则 PyPI 直连只有 ~200KB/s，几十 MB 的包会卡到超时。

## edge-tts 7.3.1 → 7.4.2

连带：multidict 6.7.1→7.2.1、propcache 0.5.2→0.5.4、yarl 1.24.2→1.25.1

```bash
uv pip install --python /opt/data/.venv/bin/python3 \
  edge-tts==7.3.1 multidict==6.7.1 propcache==0.5.2 yarl==1.24.2
```

## rclone 1.75.1 → 1.76.0

二进制已在 `/opt/data/bin/rclone-v1.75.1.bak`（82M，实测可运行 v1.75.1）。

```bash
cp -f /opt/data/bin/rclone-v1.75.1.bak /opt/data/bin/rclone && chmod +x /opt/data/bin/rclone
```

## sing-box 1.11.4 → 1.14.7

备份在 `/opt/data/proxy-skill/`：`sing-box-v1.11.4.bak`（33M）+ `reality_active.json.v1.11.4.bak`

```bash
cd /opt/data/proxy-skill
bash proxy.sh stop
cp -f sing-box-v1.11.4.bak sing-box && chmod +x sing-box
bash proxy.sh start
curl -s -o /dev/null -w '%{http_code}\n' -m 12 -x http://127.0.0.1:10808 https://www.google.com/generate_204
# 必须 204 才算回退成功
```

## yt-dlp

venv 内由 uv 管理，`/opt/data/bin/yt-dlp` 是包装器（unset PYTHONPATH 后 exec），
**不要把它换成软链**，否则 PYTHONPATH 污染会让它 import 崩。

## humanize-ppt v0.9.0 → v1.1.2

git 仓库，回退点标签 `backup-v0.9.0-a4ee3c6`。

```bash
git -C /opt/data/humanize-ppt checkout backup-v0.9.0-a4ee3c6
```
