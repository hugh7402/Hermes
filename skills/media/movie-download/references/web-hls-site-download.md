# 网页播放站直下（HLS + AES-128，无磁链、无 yt-dlp）

适用于只有网页播放器的站点：拿不到 `.torrent`、没有 `magnet:`、yt-dlp 也不认这个站。
播放器走的是 **HLS（m3u8）+ AES-128 加密分片**，地址由页面用带签名的 token 换来。

典型场景：AI 短剧站、自建播放站。

## 判据：什么时候该走这条路

三条同时成立：

1. 站点有播放器、能正常播放
2. 资源站 / BTDigg / 磁力熊 全搜不到这个片名（无磁链可喂 PikPak）
3. `yt-dlp <页面URL> --dump-json` 报 `Unsupported URL` 或拿不到流

## 第 1 步：定位详情页与真实集数

详情页通常是 JS 渲染的（Next.js / Nuxt），**页面 HTML 里已经带着结构化数据**，不用跑浏览器就能拿到集数与权限：

```bash
curl -s -m 30 -A "$UA" "<详情页URL>" -o /tmp/detail.html
```

在 HTML 里找 `episodes` 数组或 `episodeCount` 字段。常见站点会在播放器配置里给出每集的
`episode`（集号）、`durationText`（`07:29` 这种）、`isFree` / `vip` / `needVip` 之类的权限位。

**必须先看权限分布，再决定下哪些。** 实测形态：共 16 集，第 1 集与第 16 集免费、第 2–15 集要会员。
用户口述的「好像出了 14 集」往往正好是**会员锁住的那一段**，不是总集数。

首页上搜不到片名时，从列表页 HTML 里按标题定位 `href`，再用 `/watch/details/<id>` 这类详情页地址。
同一个站常有多个域名（`.cc` / `.com` / 二级变体），meta 里的 `og:url` / `canonical` 才是正牌域名。

## 第 2 步：判会员墙（这一步决定后面还有没有戏）

拿到播放列表地址后先请求一次看状态码：

```bash
curl -s -m 25 -A "$UA" -H "Referer: <详情页URL>" \
  "<播放接口>/<id>/<集号>.m3u8?t=<token>&line=<n>" \
  -o ep.m3u8 -w "  HTTP=%{http_code} 大小=%{size_download}B\n"
```

| 返回 | 含义 | 动作 |
|---|---|---|
| `200` + 几百字节起 | 免费集，可下 | 继续第 3 步 |
| **`402 Payment Required`、0 字节** | **服务端付费墙** | 停。这一集拿不到，如实告诉用户需要账号 |
| `403` | token 无效或过期 | 回浏览器重抓 token；仍 403 就是权限问题 |
| `200` 但内容是 JSON/HTML | 返回的是错误体不是播放列表 | 读一下错误体的 `message` 字段 |

**402 是硬拦，不是前端遮罩**——页面上看不出来（页面只是不给你播放按钮），但接口层已经判了。
**不要尝试伪造 token、扒 key、逆解密去绕过付费墙。** 可下的照常下，锁住的单独列给用户。

## 第 3 步：抓真实播放地址

地址形如 `<站点>/api/v1/play/<dramaId>/<ep>.m3u8?t=<ts>..<sig>&line=<n>`，
`t` 是签名 token，**有时效**，抓完尽快用。

抓法（真实浏览器里跑，比猜接口可靠）：

```javascript
// 进播放页，等播放器真的放起来（分片请求发出后才读得到）
performance.getEntriesByType('resource').map(e => e.name)
  .filter(u => /m3u8|\.ts(\?|$)|\/key\//.test(u))
```

同时用这个能看清整体骨架：播放列表、密钥、分片各是什么地址、CDN 落在哪个域名。

> 注入 `XMLHttpRequest` / `fetch` 钩子再 reload 也能抓，但**钩子只对注入之后新建的文档生效**，
> 新开标签页会丢。`performance` 资源计时反过来——只列**已经发出去过的**请求，
> 所以顺序是「先让它真的播起来，再读」。播放器不起播就读不到任何东西，
> 此时先点一下播放器 / 调 `video.play()` 再等几秒。

## 第 4 步：取片 → 解密 → 拼接 → 转封装

用 `scripts/hls_aes_download.py`，一行到底：

```bash
python3 scripts/hls_aes_download.py \
  --m3u8 "<带 token 的 m3u8 地址>" \
  --referer "<详情页URL>" \
  --out ep01.mp4
```

它做的事：取 m3u8 → 取 16 字节 AES-128 key → 逐片 `curl`（带重试与字节校验）→
`openssl aes-128-cbc -d`（IV 默认全 0）→ 按序拼 `ts` → `ffmpeg -c copy` 转 mp4 → `ffprobe` 复核。

**为什么不用 `ffmpeg -i <m3u8>`：** 实测在这类站上 ffmpeg 的 hls demuxer 会**静默卡死**——
进程还在，日志正常显示 `Opening 'crypto+https://...seg_000.ts'` 之后就没下文，
不报错、不退出、不生成文件，`/proc/<pid>/io` 的 `read_bytes`/`write_bytes` 全是 0。
同一批分片用 curl 逐片取却稳定 200。
**判据是 io 归零**，不是慢；给 ffmpeg 加 `-protocol_whitelist`、加 `-stats`、加超时都救不了，
直接在第一个分片后停住，别在这上面反复调参。

## 校验（必须做）

```bash
ffprobe -v error -show_entries format=duration,size \
        -show_entries stream=codec_type,codec_name,width,height \
        -of default=nw=1 ep01.mp4
```

- **总时长与站点标注对得上**（站点写 `07:29`，就得是 448–449 秒）。对不上就是漏片
- 视频/音频流都在，分辨率与站点画质相符
- 入库前与源文件做**字节数比对**（`cp` 之后 `stat -c%s` 两边对一遍），不要凭文件名信

**同一部剧里画幅可能不统一**：实测同一部 16 集的短剧，第 1 集是竖屏 `720×1254`、
第 16 集是 `1282×720` 横屏。**不要因为画幅不一致就判定下错了**，以时长和集号为准，
交付时把画幅差异讲清楚即可。

## 复盘要点

- 集数以选集区总数为准，用户口述的集数往往是「能点开的那几集」
- 先打一次接口拿状态码，402 就别再折腾浏览器自动化了
- ffmpeg 卡死（io=0）就换 curl+openssl，这是这类站的默认打法而不是应急手段
- token 有时效，抓地址和下载要在同一轮里做完；跨会话保留的 token 经常已经废了
