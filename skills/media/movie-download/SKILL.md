---
name: movie-download
title: 影视资源下载（BT磁链 → PikPak → WebDAV）
description: 下载电影/剧集（含内嵌中文字幕版）：从 BT 影视资源站找磁链 → PikPak 离线 → WebDAV 15 并发拉回本地（aria2 已废，CDN 直连 08-27 起封）→ ffprobe 校验重命名入库。适用于任何非番号影视内容。
version: 1.0.0
tags: [下载, 磁力, 磁链, BT, 电影, 剧集, 中文字幕, PikPak, aria2, movie, torrent, magnet]
trigger: 用户要求下载某部电影/剧集/纪录片，或提到"下载XX片"、"找中字版"、"内嵌字幕"、资源站清单
---

# 影视资源下载（电影/剧集，非 JAV）

用户要求下载电影、剧集、纪录片等**非番号影视内容**时使用本 skill。番号视频走 `jav-auto-download`，两者共用 PikPak 离线 + aria2 拉回管线，但**资源发现路径完全不同**。

## 🚨 用户硬性规则（2026-08-01 明确）

**不要外挂中文字幕。选磁链时必须选内嵌中文的版本**（文件名含 `中字`/`简繁字幕`/`中英字幕`/`国语`/`CHS`/`简中` 等标注，或压制组内封字幕流）。

- 不主动找外挂 .srt 来配（与 jav-auto-download 的 subtitlecat 流程相反）
- 若只有原版无中字磁链，**不要直接用**——继续找内嵌中字版，找不到就如实告诉用户
- 下载后可用 `ffprobe -v error -select_streams s -show_entries stream=index,codec_name -of csv=p=0 file.mp4` 验证确有字幕流（注意：mkv 内封软字幕也算内嵌，播放器直接可显）

#### 🚨 内封软字幕轨：必须按 index 抽出来数汉字，交付时必须告诉用户「要手动选轨」

有字幕流 ≠ 那条流是中文 ≠ 用户能看见。软字幕是**可开关的轨**，默认可能落到英文轨或根本不显示，
跟烧录硬字幕是两套交付口径。三步都要做：

1. **列轨认语言**：`ffprobe -v error -show_entries stream=index,codec_type:stream_tags=language,title -of json file.mkv`
   —— 流媒体源（ATVP / CATCHPLAY / 台版 WEB-DL）常带 40+ 条轨，认 `language=chi` 再看 `title`
   （`Simplified` / `Traditional` / `Taiwan` 分别对应简中、繁中、台湾繁中；**同一条 chi 可能有两三个不同译本，别只取第一条**）
2. **抽出来验内容**（文件名标着「中文字幕」不算证据）：
   ```bash
   ffmpeg -v error -i file.mkv -map 0:<index> -f srt - | grep -o '[\u4e00-\u9fff]' | wc -l
   ```
   汉字数为 0 或极少（<1000）说明该轨是空壳/英文轨/时间轴残片。合格的整集简中轨约 **6000-15000 汉字**。
   顺手看**时间轴尾点**是否贴近片长（尾点 41:44 对 43:01 的片正常，尾点 5 分钟就是坏轨）。
3. **交付话术**：明确写「字幕是内封轨，播放时要手动选中文字幕（选 `Simplified` 那条）」，
   不要只说「有中文字幕」——用户拿盒子/电视自带播放器常常选不了轨。
   提供后路：**可以问要不要把简中轨烧进画面重新封装**（体积略增，但任何播放器都能看）。

对照：烧录硬字幕抽帧就能看见、不用选轨，但**不能关**；内封轨可开关可选简繁，但要用户动手。
两种都算合格的内嵌中字，**汇报时把是哪一种讲清楚**。

## 🚨 交付两条硬规矩（用户明令，适用于番号/动画/电影/剧集全部下载类任务）

**① 下载完成必须主动发一条完成消息。** 用户原话：「不管是谁番号还是动画片、电影、电视剧的下载，
当我让你下载的内容下载完毕时，请给我一个信息，提示我已经下载完成了」。所以**每一条真正落到本地并通过
字节 / ffprobe 校验的片子，都要单独回一条完成通知**（片名 / 体积 / 分辨率与码率 / 字幕形态 / 入库路径），
不要等用户来问，也不要只把结论留在后台日志里；批量时按条报，别只丢一句「全部完成」。
失败或缺项（无中字版、集数不全、某集被限制）在同一段里说清，不要混在成功项里含糊带过。

**② 用户单独要「字幕」时，不受本 skill「不要外挂字幕」那条约束。** 那条硬规则管的是**下视频时选版本**
（不许拿无中字版 + 外挂 srt 凑合）；用户直接说「帮我搜某剧的中文字幕」是另一件事，
走 `ai-subtitle-pipeline`，拿到人工作品后**原样交付**——不转格式、不拆双语、不清样式标签、不改名。

## 🚨 用户规则：不要自动续下后续季 / 系列续作（2026-09-15 明确）

交付一季/一部之后，**不要自己接着下载后续季或同系列续作**。用户原话：

> “不要下载黑钱胜地第二季，我先看看第一季，如果好看我会告诉你下载”

- 可以**列出**后续季的可下性（hash / 源 / 体积）供用户决策，但**不要直接加离线、不要开始下载**
- 用户没明确说“继续下”之前，下一季一律不动
- 同理适用于系列电影、同一 UP 主/压制组的其他作品（例：B站搜到其他米兰纪录片时，先问再下）

## 🚦 第 0 步：开工前先确认「这片子存在 + 已上映」

用户报「片名 + 年份」时，**先用豆瓣 suggest 接口把同名条目一次列全**，别直接开搜资源站：

```bash
curl -s --noproxy '*' -A "$UA" "https://movie.douban.com/j/subject_suggest?q=<urlencode 片名>"
# → JSON 数组：[{"title":"街头霸王","year":"2026","type":"movie","id":"36344100"}, ...]
```

比 `web_search` 干净得多（无影评噪音），**是“这片名到底有哪几版”的最快证据**。

**系列 / 动画 / 有续集的作品，先列全条目再定下哪几个**：一次 suggest 往往会同时返回
「剧集版（早年）+ 大电影 + 续集 + 番外/学前篇」。用户说「包括电影版」= **剧集与所有电影版都要**，
不是只要电影；反过来只说片名时，先把「剧集 / 第一二部」列给他确认，不要默认只下最新那部。
本类内容的“中字”要求还有特殊判定——见「国语原声片不算缺中字」那一条。

**实测案例（2026-10-01）**：用户要「美国片《街头霸王》，2006上映」。suggest 返回：
1994（尚格·云顿）/ 1994（日本动画）/ 2009（春丽传奇）/ 2014（暗杀拳）/ 2026（未上映）——
**2006 年根本没有这部片子**（「2006」只出现在 2006-11 卡普空宣布要拍新街霸电影的新闻里，
那部后来成了 2009 年的《春丽传奇》）。

**此时的做法**：**不要猜着下**。列出全部条目 + 用 `clarify` 让用户指认，用户确认后再开工。
（本次用户答「是2026刚上映的街头霸王」→ 才发现是未上映新片。）

### 🚨 未上映 = 无源，不是「找不到」

**上映日期 ≠ 有资源**。核实渠道：片方/发行方官网 + 猫眼 `maoyan.com/films/<id>`（中国内地档期最准）+ 豆瓣。

- 北美上映日还没到 → 全网无数字版。**不要报“找不到资源”，要报“还没上映”**
- **枪版通常上映后 1-3 天**就出现在国内站；**正片数字版一般 45-90 天**（流媒体/蓝光）
- 交付时把「北美上映日 / 台湾港澳 / 中国内地档期」一并查清报给用户

**三站搜一遍就足以证明无源**：SeedHub `/s/<中文片名>` + 悠悠MP4 `search.htm?keyword=` + 磁力熊 站内搜。
本次《街头霸王》三站均无 2026 版条目（SeedHub 只有 1994 版 id=3351、2009 春丽传奇 id=3281）。

### ⚠️ 「未上映新片资源」一律是木马

搜「<未上映片名> 电影 下载」会命中一批站点，声称提供「<年份>真人版<片名>电影流鼻血版本下载」，
实际下载物是 **24MB 安卓 APK**（实测 `m.shouyouuv.com`）。**必须主动警告用户别点。**

### 未上映时给用户的三条路

1. **挂 cron 每天查源**（推荐）——上映/出枪版后自动通知
2. **先下同 IP 的旧版垫着**（例：《街头霸王》1994 版 SeedHub 有 4K 升频 2160p HDR10 21.02GB +
   1080p 4.55/7.95/8.11GB 四个版本，但**均无中字标注**，要中字得另找）
3. **上映后用户再喊**

### 同一片名在 SeedHub 可能对应多个 movie id

用中文名搜 `/s/<kw>` 后**每个 id 都要点开看年份再挑**——
实测「街头霸王」→ `3351` = 1994 版、`3281` = 2009 春丽传奇。**别默认第一个命中就是你要的那部。**

## 资源站清单

**14 个影视资源站**（用户提供 + 补充）保存在 `/opt/data/movie_sources.md`，含每个站的定位说明：
- BT之家 https://www.1lou.me/（Discuz 论坛，实测可 web_extract 拿种子，**首选**）
- 6V电影 https://www.66s6.cc/、BT部落天堂 https://www.btbuluo.net/、Rarbg https://rargb.to/、SeedHub https://www.seedhub.cc/、Grab4K https://www.grab4k.cn/、飘花 https://www.piaohua.com/、磁力熊 https://www.cilixiong.org/（⚠️ .com 已停放，用 .org）、悠悠MP4 https://www.uump4.cc/、BTDigg https://btdig.com/、1337x https://1337x.to/、YTS https://yts.mx/、电影天堂 https://www.dytt8899.com/、BT蚂蚁 https://btmayi.cc/（磁力搜索导航入口，聚合多站资源）

## 标准流程

```
① 站内搜磁链（内嵌中字优先）
② 磁链 → PikPak 离线（Inbox-JAV，动态取 folder id）
③ 就绪后取 CDN URL → aria2 拉回 /tmp
④ ffprobe 校验 → 重命名入库（用户给中文名则用之）
```

### 🎬 47BT 压制组 —— 中字美剧/剧集首选源（2026-09-15 黑钱胜地实战）

国内压制组，命名 `[47BT][中文剧名+季数]英文名.季.2160p.WEB-DL.HEVC.AAC`，**mp4 内为中英双语硬字幕**（无字幕流，须 ffprobe + 抽帧 OCR 验证，见下）。

- **搜法**：BTDigg 用**中文剧名**搜（`https://btdig.com/search?q=黑钱胜地`）比搜英文名命中率高得多——中文名条目往往是国内压制组的中字版
- 实测该组覆盖 Ozark 全四季（S01-S04 均有 2160p）
- 单集 2-5GB，一季 10 集约 33.5GB；离线 + WebDAV 15 并发约 25 分钟拉完
- 种子内含「封面以及截图」子目录（webp/jpg）——入库时可一并保留

### 🎬 Apple TV+ 纪录片：悠悠MP4 是首选（2026-09-25 史前星球 S3 实战）

Apple TV+ 独家的自然纪录片（《史前星球》系列等）**有完整中文压制版**，走悠悠MP4 一次命中：

- `curl -sL --noproxy '*' -A "$UA" "https://www.uump4.cc/search.htm?keyword=<urlencode 中文名>"`
- 结果标题格式：`[BT下载][史前星球：冰川时代][全5集][WEB-MKV/28.95G][简繁英字幕][4K-2160P][H265][流媒体][Apple][BlackTV]`
- 取帖子页的 `.torrent` 直链 → `torrent_to_magnet.py` 得 btih
- **BlackTV / ParkTV / DDHDTV** 是 Apple TV+ 源常见压制组，均带**简繁英内封字幕**

**实测（史前星球 S3 4K 版）**：28.95GB / 5 集 / btih `aa5880c9d48b090d6637c094dcb45342c933e73d`；mkv 内**41 条字幕轨**（含 `chi,Simplified` + `chi,Traditional`）；视频 hevc 3840×2160 **10bit**（真 HDR 色深）+ eac3 5.1。
- 种子含 3 个 `更多电视剧集请访问高清剧集网官网（www.DDHDTV/BTHDTV/BPHDTV）.png` 广告 → 离线后移出视频、删广告、删空文件夹
- PikPak 离线 **~1 分钟就全完成**；WebDAV 5 并行实测 ~60MB/s，29GB 约 **7 分钟**

**同期搜索实测**：磁力熊站内搜索 POST 返回 302（改了）；电影天堂搜“史前星球”无结果；6V 搜索 URL 404。**搜悠悠MP4 命中率最高**（该片中文名即命中），BTDigg 返回 429 限流。
⚠️ 但这不代表中文名总够用——**中文名和英文原名要各搜一遍**，流媒体剧常只在英文名下有条目（见「悠悠MP4」节）。

### 🎬 SeedHub —— 批量中字磁链的**最强来源**（2026-09-27 变形金刚全系列实战）

**可用域名：`www.seedhub.cc`**（⚠️ `seedhub.icu` 已死）。

> 🚨 **2026-11-30 起 SeedHub 已挂 Cloudflare，「Just a moment...」人机校验挡住一切访问**：
> curl 直连 403、走 socks5 代理 HTTP 000、**真实浏览器（headless CDP）等 45 秒也过不去**。
> 判定：本文下面所有 SeedHub 抓取流程（`/s/<kw>`、`/movies/<id>/`、base64 磁链）**当前全部不可用**，
> `scripts/seedhub_fetch.py` 同样会失败。**不要在它上面耗时间**，直接转：
> - **磁力熊 `www.cilixiong.org`**（2026-11-30 实测直连 200）
> - **悠悠MP4 `www.uump4.cc`**（2026-11-30 实测直连 200）
> 恢复与否用 `curl -sL --noproxy '*' -o /dev/null -w '%{http_code}' https://www.seedhub.cc/s/test` 探，
> 返回 200 才能按下文流程走；403 就是仍被 CF 拦。

（以下 SeedHub 流程为历史记录，站点恢复后仍适用。）
每部片子有 **60~130 个版本**，且**每个版本都有中字/国英标注**，是找「国英多音轨+简繁中字」4K 版的首选。

**两步工作流：**

1. **搜索拿电影 id**：`https://www.seedhub.cc/s/<urlencode 关键词>` → 正则 `/movies/(\d+)/`
   （⚠️ `/search?keyword=` 会 403；`/index/search` 404；**只有 `/s/<kw>` 能用**）
2. **取版本列表**：`https://www.seedhub.cc/movies/<id>/`，每个版本一个 `<li>`：
   ```
   title="变形金刚5[国英多音轨+简繁英字幕].Transformers...2160p.x265.10bit.HDR.4Audio-MiniHD[36.64G]"
     href="/link_start/?seed_id=493331&movie_title=..."
   / <code class="size">36.64G</code> <code class="seed-feature">蓝光</code>...
   ```
3. **磁链就在 link_start 页面的 base64 里**（关键发现）：
   `GET /link_start/?seed_id=<id>&movie_title=x`（带 `Referer: /movies/<id>/`）
   → 页面 HTML 里搜 40+ 字符 base64 串 → `base64.b64decode()` → 得到 `magnet:?xt=urn:btih:<40位>`
   （例：`bWFnbmV0Oj94dD11cm46YnRpaDo3YTgy...` → `magnet:?xt=urn:btih:7a826b0a97...`）
   ⚠️ **磁链不在页面文本/属性里**，正则 `magnet:` 搜不到，必须做 base64 解码。

**站点特征**：所有版本标 `蓝光`/`4K`/`杜比` 特征码；末尾 `[xx.xxG]` 就是体积；
部分片只有网盘版（href 是 `?redirect_to=pan_id_xxx` 而非 `?seed_id=`）——那就是**无 BT 种子**，别硬找。

**实战数据**：变形金刚 1-5+大黄蜂+超能（SeedHub 电影 id 272/788/607/759/2710/115450/110779），
选 HDH 系压制组（SSDSSE / DreamHD / MiniHD）的「国英多音轨+简繁中字」4K 版，7 部共 **236.5GB**，
PikPak 离线 **60 秒全部完成**，WebDAV 7 并行 **90 MiB/s / 52 分钟**拉完。

### 🚨 PikPak 限速的三层判定：直连 / 代理 / 换节点（PikPak 拉回必读）

拉回慢或停滞时**不要靠调线程数解决**——`--transfers` / `--multi-thread-streams` / 重试次数对这个限制无效。按下面三层依次判，**每层排除再往下**：

**第 0 层：先排除自己造成的假象。**两个 rclone 进程写同一个目标目录时，进度会互相覆盖——症状是体积**来回跳**（涨到 3.35G 又掉回 2.06G）、partial 数量反复变化、进程数 >1。先杀掉多余的，只留一个再谈速度。

**第 1 层：直连慢 → 加 `--http-proxy`。**webdav 后端是纯 HTTP，rclone 支持这个 flag：

```bash
/opt/data/bin/rclone copy "pikpak:/Movie" /tmp/dest \
  --include "<片名>*" \
  --http-proxy "http://127.0.0.1:10808" \
  --transfers 15 --buffer-size 32M \
  --multi-thread-streams 8 --multi-thread-cutoff 50M \
  --timeout 180s --contimeout 60s --retries 5
```

实测：同一 1.33GB 文件，直连 6 分钟爬到 34% 后掉到 25KB/s（ETA 十几小时），走代理 **66 秒拉完 / 25-31 MiB/s**。

**第 2 层：代理也慢（几百 KB/s 或同样停滞）→ 换代理节点，不要换文件版本。**
代理**节点自身的出口配额也会被打光**——用同一个节点连续下几个 GB 之后，该节点就掉到 500KB/s 级别，这时加代理和直连一样没用。判据：`bash /opt/data/proxy-skill/proxy.sh status` 看出口 IP，然后换节点：

```bash
bash /opt/data/proxy-skill/proxy_auto_switch.sh --node us05
bash /opt/data/proxy-skill/proxy.sh status   # 确认出口 IP 已变
```

实测：同一批 2.85GB 文件，旧节点（新加坡）566KB/s 且中途归零，切到圣何塞05 后**立刻 25MB/s**，8.27GB 六分钟拉完。

**第 3 层：只有「同期别的文件快、唯独这个文件慢」时才换版本。**这才是真正的**单文件限速**；如果换小版本/换磁链之后速度依旧，说明问题在第 2 层（节点配额），换版本是白费功夫。

代理端口用前先探：`curl -s -x http://127.0.0.1:10808 -o /dev/null -w '%{http_code}' -m 15 https://www.google.com/generate_204`，返回 204 才可用。

**别把「慢」误判成「坏」**：进度虽慢但 partial 一直在长 → 只是限速，不是断源，别急着重下；**连续两轮体积完全不变**才是真的停。注意 `partial` 自身体积也被预分配，判断「在不在爬」要看 rclone `--stats` 报的已传字节，不是 `ls -la` 的大小。

**一次下载里不同文件可能撞上不同的层**：实测 29 集里 28 集 15 分钟下完，唯独第 22 集掉到 150 KB/s——这轮是「部分文件被限」而不是「整批被限」，**不要因为大部队很快就把慢的那个当偶发忽略掉**，单拎出来挂代理重下即可。

#### 三级限速诊断表（2026-11-08 小黄人三连扑实战，三种撞上两种）

| 症状 | 根因 | 解法 |
|---|---|---|
| 进度**卡在固定百分比不动**，体积不涨，进程还在 | 出口 **IP 配额**用尽 | 加 `--http-proxy` |
| **几百 KB/s 但一直在爬**（如 150-360 KiB/s） | 单文件限速 **或** 出口 IP 配额见底——两者临床特征相同，**光看速度分不出来** | **先加 `--http-proxy` 试一次**（零成本，一分钟见分晓）；代理也无效、且该片确实有更小版本时才换版本 |
| 加了代理、换了小版本**依旧几百 KB/s** | **代理节点**配额也用尽 | **换节点**（`proxy_auto_switch.sh`） |

🚨 **试的顺序是「先代理、后换版本」，不是反过来。** 实测同一集卡在 63%、150-185 KB/s、ETA 35 分钟，挂上 `--http-proxy` 后**同一文件立刻 25-28 MiB/s、90 秒下完**——而当时该片并没有更小的版本可换，按旧版「几百 KB/s → 换小体积版本」这条会直接卡死。**该片只有一个版本时，代理是唯一出路。**

关键教训：**小版本也慢 ≠ 文件大小问题**。本次大版本（4.9/6.39/8.13G）被限后换成小版本（2.6-2.85G）依旧只有 39-566 KB/s，真正原因是当天早上已用同一代理节点下了 1.33GB，节点额度耗尽。切到另一个节点（us05）后立刻回到 25MB/s，8.27GB 六分钟拉完。

**换节点命令**（前提：加载 `proxy` skill）：
```bash
bash /opt/data/proxy-skill/proxy_auto_switch.sh --node us05
bash /opt/data/proxy-skill/proxy.sh status   # 确认新出口 IP
```
注意 `proxy_auto_switch.sh` 用 javdb 做连通性测试，javdb 被封的节点不代表 PikPak 也不可用——只要能连上就先拿 PikPak 测速度，别只看 javdb 结果就排除节点。

**大文件优先换版本而不是硬爬**：被限速的 4.9G 文件 ETA 显示 14 周～13 年（速度掉到 11-571 B/s），这种就别等了，直接换源。小版本（2.6-2.9G / 1080P / 内嵌中字）画质上区别不大，动画片尤其能接受。

#### 🚨 第 4 层：账号级累计限流——rclone 这条路走不通时，改 WebDAV 直连 curl 分块并行

三层都排除了、换节点也只能全速十几 G 就又掉到几十 KB/s，那是**账号级累计流量限流**（当天拉过几十 G 之后触发）。这时的两个事实决定了打法：

1. **rclone 被 kill 会删 `.partial`，没有断点续传**——反复「杀掉重启换全速」会一直把在途分片清零，越折腾越慢。
2. **WebDAV 本身支持 Range**，用 `curl` 直连可以断点续传 + 分段并行，两个好处都拿到。

**通道对比（同一时刻同一文件实测）**：单流直连 2.1 MB/s、单流走代理 63 KB/s、**6 段并行直连聚合 7.37 MB/s**。
注意这跟「先加代理」的默认顺序相反——**限流期直连常常比代理快，两路都测一次再定**，别默认套代理。

```bash
# 单文件续传（302 必须跟随，否则只拿到几百字节跳转体）
curl -sSL -u '<user>:<pass>' -C - \
  "http://dav.mypikpak.com:80/Movie/<urlencode 目录>/<urlencode 文件名>" -o out.mp4

# 分段并行（每段独立，聚合带宽≈分段数×单流，到 8 段左右饱和）
for i in 0 1 2 3 4 5; do
  curl -sSL -u '<user>:<pass>' -r "$((i*200*1024*1024))-$((i*200*1024*1024+209715199))" \
       "$URL" -o part$i &
done; wait; cat part0 part1 ... > out.mp4
```

**凭据**：WebDAV 用明文 user/pass（`rclone config show pikpak` 里的 `pass` 是混淆串，`rclone reveal` 也解不出可用明文，别在这上面浪费时间）。URL 路径必须逐段 `urllib.parse.quote`。

直接跑 `scripts/pikpak_webdav_chunks.py`——它把「列文件 → 比对本地已有 → 分块并行 → 逐段重试 → 拼装 → 字节校验」全做完了，**杀掉进程再跑一次也不会重下已完成的文件**，适合被限流反复打断的场批。

**并发数不是越大越好**：`--transfers 15` 叠 `--multi-thread-streams 8`（≈120 条连接）会把配额打得更快，实测同一条链路 `--transfers 6` 反而稳定得多。被限流时**先降并发**，再谈换通道。

### 🚨 分块 Range 必须带 User-Agent，否则 CDN 忽略 Range 返回整个文件

WebDAV 会 302 跳到 CDN（`dl-a10b-xxxx.mypikpak.net`）。**不带 UA 请求 Range 时 CDN 可能返回 200 + 完整文件体**，于是每个分块都写满整片、尺寸校验必然失败，脚本只会报「段失败 p03」这种没有信息量的错。

**判据**：分块失败但整段 GET 正常 → 先怀疑 UA，不是文件坏。
```bash
curl -sS -A 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)' -r 0-1048575 -D - -o /dev/null "$CDN_URL"
# 必须看到 HTTP/1.1 206 + Content-Range: bytes 0-1048575/<总长>
```
同一个文件加上 UA 后 8 段并行从「全失败」变成一次通过（实测 14 集全绿，聚合 ~50 MB/s）。
`scripts/pikpak_webdav_chunks.py` 已内置这条 UA，**不要自己另写一个不带 UA 的分块脚本**——
本次就是因为手写版缺 UA，14 个文件白报了「分段失败」，回头加一行 header 就全过了。

### 🚨 文件「消失」先问用户，别当存储故障

交付过的文件后来不见了，第一反应应该是**问用户是不是自己移走了**，不要急着归因于存储层。

本 skill 曾错误记录过「FUSE 存储会吞掉 13–15 GB 大文件」——实际是用户自己把文件移走了，同目录 3–7 GB 的文件一直完好这一「反证」也被误解了。教训：**只有用户确认没动过，才继续往存储故障方向查**，否则会白花几十分钟重新下载 27 GB。

仍然成立的两条好习惯：入库后隔几分钟 `ls -l` 复查一次再报完成；云端源等用户确认留存后再 purge。

### 🚨 `pkill -f` / `ps | awk` 杀 rclone 时别把匹配串写进同一条命令

本 skill 已记过 `pkill -f` 自匹配，但**用 `ps -eo pid,cmd | awk '/rclone/ {print $1}'` 同样会自杀**——因为执行这条命令的 `bash -c` 命令行里就含着 `rclone` 字样，awk 把它自己也匹进去了，结果 `kill -9` 干掉当前 shell，表现为 `exit_code: -9` 且后续命令全没执行。

**安全做法**：把匹配串换成**不含字面量的形式**，或者**分两次调用**——第一次只 `ps` 看 PID，第二次单独 `kill <精确PID>`，两次命令里都不要再出现 `rclone` 这个字面串。

### 🚨 跨文件系统 mv 的坑：`stat -f -c %d` 会返回 0！

本机 **`/tmp` 在 overlay，`/opt/data` 在 zfsv3**，是两个文件系统。但用
`[ "$(stat -f -c %d /tmp)" = "$(stat -f -c %d /opt/data)" ]` 判断时**两边都返回 `0`**（失败值，不是 device id）
→ 误判为“同一文件系统” → 用 `mv` 实际触发 **236GB 跨盘拷贝**，被 terminal 超时打断，
**留下一个名字对但字节数截断的目标文件**（`-rw-------` 权限，大小只有一半）。

**正确做法**：
- 不要用 `stat -f` 判文件系统；查挂载点用 `df /tmp /opt/data`（看 Mounted on 列）
- 跨盘入库用 **`cp` + 字节比对 + 删源**，脚本**放后台跑**（`background=true, notify=true`）
- 拷贝前先检查目标是否已存在且字节数一致（幂等），可避免重复拷
- 截断判断依据只有一条：`源字节数 == 目标字节数`，不要相信文件名字或 `mv` 的返回值

### 🎬 8ziyuan.com —— 磁链从搜索摘要直接拿（2026-09-27 变形金刚实战）

**关键技巧**：`www.8ziyuan.com/forum.php?mod=viewthread&tid=<id>` 被 **Cloudflare 拦 curl（403）**，
但 **`web_search` 的 `description` 里会直接带着明文 `magnet:?xt=urn:btih:<40位>`** —— 不必打开页面！
搜 `"片名" 国英双音轨 特效双字 1080P 磁力` 常能一次命中。

实测《变形金刚》2007 由此拿到 `magnet:?xt=urn:btih:47C9F0CF48A9C9995342C5E7D8CCCCD6D51D9362`，
倒入 PikPak 后 **10 秒就离线完成**，文件为：
`变形金刚1(蓝光国英双音轨特效双字幕).Transformers.2007.BD-1080p.X265.10bit.HDR10.2AUDIO.AAC.CHS.ENG-UUMp4.mp4`

**UUMp4（悠悠MP4 自家压制组）命名解读**：`2AUDIO` = 国英双音轨，`CHS.ENG` = 中英双字幕，
`BD-1080p.X265.10bit.HDR10` = HDR10 10bit。

⚠️ **实测该组文件字幕是「烧录硬字幕」**：`ffprobe -select_streams s` 无输出（无字幕流），
但抽帧 OCR（**必须补 `mp4` 后綴看到**）出了中英双语对白：900s `别担心 / No,no,no. No worries.`、
3600s `比《世界末日》劲爆一百倍我对天发誓 / This is easily a hundred times cooler than Armageddon...` → **合格**。

⚠️ **两件事一定告知用户**：
1. **画面顶部有硬水印** `悠悠MP4 www.uump4.me`（该压制组所有文件都有）
2. **体积/码率偏低**：1080p + 双音轨只有 3.48GB（视频码率 **2.99 Mbps**，144 分钟）—— 远低于“高清大版本”标准，
   交付时要主动说明，别当高清版报上去

### 🎬 高码率中字版常只有夸克网盘（BT 磁链根本不存在）

实测《变形金刚》2007 的 4K 中字版只有网盘渠道，**别在这上面死磕**：

| 版本 | 规格 | 体积 | 渠道 |
|---|---|---|---|
| FRDS | `Transformers.2007.BluRay.2160p.x265.10bit.HDR.4Audio.mUHD-FRDS` 国英音轨+特效字幕 | 34.43GB | 夸克网盘（melost.cn / haoke100.com）|
| THDBST@HDSky | 欧版原盘 原生中字 DIY 次世代国语 简繁特效 | 89.17GB | bdshare.org（需登入）|
| tvmkv | `[BD-MKV/34.43GB][国英多音轨/简繁英字幕][4K-2160P]` | 34.43GB | tvmkv.com 帖子**回复可见**（磁链不在 HTML 里）|

**发現它们的方式**：`web_search "片名 4K 国英音轨 特效字幕 磁力"` → 搜到目录站（melost.cn / haoke100 / pd.qq.com）
能看到 **文件清单**（确认规格）+ 网盘链接，但**磁链拿不到**。要如实告诉用户，并给 BT 可得的最优替代。

### 🏆 SeedHub —— 内嵌中字影视资源的头号来源（2026-09-27 变形金刚全系列实战）

**抖音/磁力熊/悠悠MP4全没中字版时，SeedHub 一次解决。** 本 skill 自带的 `scripts/seedhub_fetch.py` 已封装全部流程。

**域名**：用 `www.seedhub.cc`。⚠️ `seedhub.icu` 已死（直连/代理均 HTTP 000）。
**⚠️ 2026-11-30 复测：seedhub.cc 已被 Cloudflare 人机校验拦截（curl 403 / 代理 000 / 浏览器 45s 不过），本节流程暂不可用，转磁力熊 + 悠悠MP4。**
**curl 一律带 `-L`**：`/s/<关键词>` 会 **301** 跳到带尾斜杠的地址，不加 `-L` 得到 0 字节 / 空列表，
看起来像被防了或没结果；`-w '%{http_code} %{url_effective}'` 一眼就能区分 301 和真 403。

| 用途 | 正确写法 |
|---|---|
| 搜索 | `https://www.seedhub.cc/s/<urlencode 关键词>` ← **唯一可用**（`/search?keyword=` 一律 403）|
| 影片页 | `https://www.seedhub.cc/movies/<id>/` |
| 取磁链 | `https://www.seedhub.cc/link_start/?seed_id=<id>&movie_title=x`（**必须带 `-e <影片页URL>` Referer**）|

**🚨 磁链是 base64 藏在 link_start 页面里的**——页面里搜不到 `magnet:` 字符串，但有一段裸 base64：
```
bWFnbmV0Oj94dD11cm46YnRpaDo3YTgyNmIwYTk3NzU1M2RiZDkwMWM2NDFhMDk1ZjM5ODU4NDlkMWVk
解码 → magnet:?xt=urn:btih:7a826b0a977553dbd901c641a095f3985849d1ed
```
抓法：正则捞 `\b[A-Za-z0-9+/]{40,200}={0,2}\b` → 逐个 `base64.b64decode` → 取 `startswith('magnet:')` 的那个。

**影片页版本表解析**（一次拿到全部版本，含中文标注、体积、特征）：
```html
<a title="变形金刚5：最后的骑士[国英多音轨+简繁英特效字幕].Transformers.….UHD.BluRay[36.86G]"
   href="/link_start/?seed_id=493330&movie_title=…">…</a> / <code class="size">36.86G</code>
   <code class="seed-feature">蓝光</code><code class="seed-feature">4K</code></li>
```
正则：`title="([^"]{10,400})"[^>]*href="/link_start/\?seed_id=(\d+)[^"]*"[^>]*>.*?</a>\s*/\s*<code class="size">([^<]*)</code>(.*?)</li>`

**⚠️ `seed_id=` vs `redirect_to=pan_id_` —— 决定性的判据**：
- `href="/link_start/?seed_id=NNN"` → **有 BT 种子**，能解析出磁链 ✅
- `href="/link_start/?redirect_to=pan_id_NNN"` → **只有网盘链接（夸克/阿里/百度），没有磁链** ❌

**先数 `seed_id=` 的个数再动手**。实测《变形金刚：起源》(2024) 整页 96 个 link_start **全是 `pan_id_`** → 该片在 SeedHub 拿不到 BT 磁链，要去别处（该片至今只有网盘渠道）。

**⚠️ `seedhub_fetch.py magnet` 偶发解析失败 → 重试 2-3 次即可**：同一 `movie_id` + `seed_id` 第一次报「❌ 解析失败」，隔几秒重跑就出磁链（link_start 页面偶发返回空壳）。**不要因为一次失败就换版本**，先原地重试；连续 3 次都失败才说明这个 seed 真没种子。同理 `/s/<kw>` 搜索偶发 HTTP 000 / 0 字节，`-m` 给足 + 重试。

**🚨 搜索结果为空时，先跑一次「对照组」再下结论**：手写正则解析搜索结果页极易一条都抓不到
（标题不在 `<a>` 文本里，而在别的属性/层级），症状是「全站没有这部片」的假结论。
**用 `scripts/seedhub_fetch.py search` 而非手写正则**；已经手写了的话，拿一部**刚下过的片名**做对照查询：
对照组有结果、目标片没有，才是真的没有；对照组也空，问题就在解析器或站点，不在片源。

**实测命中率**：变形金刚系列 **7/8 部**一次拿到 `[国英多音轨+简繁中字]` 的 4K UHD 磁链（HDH 系压制组 **SSDSSE / DreamHD / MiniHD**），单部 25-39GB；每部影片页 56-133 个版本，其中带中文字样的 7-35 个。

**版本挑选：按「规格匹配」，不要按「体积最大」**（本 skill 的"高清大版本"偏好在这里会翻车）：
- ✅ 首选 `[HDR+杜比视界双版本][国英多音轨+简繁英特效字幕].<年份>.UHD.BluRay.2160p.x265.DV.HDR.TrueHD.Atmos-SSDSSE`
- ❌ 同片的 `...UHD.BluRay.REMUX...-NukeHD` 会到 60-77GB。**本次按"体积最大"自动挑，差点选中 61.92G 的 REMUX**，应选同规格 25.42G 的 DreamHD 版。
- 规则：**先锁定规格（2160p + 国英多音轨 + 简繁中字 + DV/HDR），再在同规格里挑体积大的**。

### ① 找磁链——站点可用性实测（2026-08-01）

| 站点 | 状态 | 说明 |
|:----|:----|:----|
| **磁力熊 cilixiong.org** | ✅ **影视剧首选源** | 用户 2026-08-04 定：**质量比电影天堂好**。⚠️ **cilixiong.com 域名已停放（2026-08-27 验证），用 `.org`**。`/drama/<id>.html` 整季页面列出多版本（2160p/1080p，含大小标注），`web_extract` 直接拿全部 `magnet:?xt=urn:btih:` 明文。优先 `web_search site:cilixiong.com 片名` |
| **磁力熊站内搜索（EmpireCMS）** | ✅ 2026-08-27 验证 | POST `https://www.cilixiong.org/e/search/index.php`，**必须带全参数** `classid=1,2&show=title&tempid=1&keyboard=关键词`（缺参数返回"信息提示"JS 跳转页，不是搜索结果）。需 `Referer` + UA，且**必须直连**（`curl --noproxy '*'`）——2026-09-16 实测：**走代理返回空/骨架页，直连 HTTP 200**。同类：国内影视站一律先直连试，别默认套代理。**电影结果在 `/movie/<id>.html`，剧集在 `/drama/<id>.html`**（旧版只记了 drama——电影分类在 movie 下）。压制组中字版常在这里，如 `摔跤吧！爸爸.2016.1080p.简繁中字￡CMCT梦幻.12GB` |
| **BTDigg btdig.com** | ⚠️ 限流严重 | 2026-08-27 验证：`web_extract`/浏览器失败，**curl `-x http://127.0.0.1:10808` 代理可访问**。文件名在磁链 href 的 `dn=` 参数（HTML 转义 `&amp;` 需 replace 回 `&`，再 urllib unquote；BTDigg 标题在嵌套 div 里，别从 `<a>` 文本提取）。**连续请求被限流**（返回 <2000B），每部搜索间隔 10-12s + 失败重试 3 次 |
| 1lou.me（BT之家） | ✅ | Discuz，`web_extract` 直接可读全文，种子附件页 `attach-download-<id>.htm` 可用 curl 下载 |
| twlkbt 等 Discuz 论坛 | ✅ | `web_extract` 可拿 magnet hash（页面里直接有 `magnet:?xt=urn:btih:` 明文） |
| 电影天堂 dytt8899.com | ✅ | 站内搜索：POST `https://www.dytt8899.com/e/search/index.php`（`--data-urlencode keyboard=关键词`，需 Referer 头，**GBK 编码**），无结果返回"没有搜索到相关的内容"提示页。剧集页每集一个磁链（`dn=剧名XX.mp4`）。**搜不到的美剧直接转磁力熊，别死磕** |
| yts.mx / 1337x / bt4g | ❌ | Cloudflare 拦截（`Just a moment...`），curl 直连/代理都不行 |
| btmayi.cc（BT蚂蚁） | ⚠️ | **实为导航站**：列出磁力搜索器入口（btmayi.top/btfox.icu/TorrentKitty 等），不直接给磁链。搜索格式 `?s=关键词`，结果页是各站链接。不如磁力熊直接 |
| nbwin / 云盘集 | ⚠️ | 文章页可读但下载链接常已失效；海外 IP 拉正文可能超时 |
| assrt.net（射手网伪站） | ⚠️ | 反爬严，curl 返回 812B 错误页，需浏览器 |
| zimuku 字幕库 | ⚠️ | 有云锁验证码页，需浏览器 |
| subhd.tv | ⚠️ | 云锁验证码（代理也触发），验证码页 HTML 埋"伪搜索结果"诱饵（如"YYeTs字幕组..."实为防火墙页）——解析前先确认标题不是"网站防火墙/安全验证" |

### 🎬 找内嵌中字版：悠悠MP4（磁力熊无中字时第一站，中字源储备最厚）

**磁力熊只有国际版无中字时，第一站转悠悠MP4**（磁力熊给 YTS/RMTeam 无字版、页面自己写“下载字幕请前往 Subhd/Zimuku” = 不符合内嵌中字硬规则时）；悠悠MP4 一次能搜出 **40+ 个版本**，国语/中字版一应俱全。

- 搜索（**直连**）：`curl -sL --noproxy '*' -A "<UA>" "https://www.uump4.cc/search.htm?keyword=<urlencode 片名>"`

#### 🚨 片名必须中文名和英文原名各搜一遍——只搜一种会误判「无源」

**两种译名在悠悠MP4 上互为盲区，必须都搜。** 实测同一部剧：搜正式中文译名「心灵猎人」→ **0 个帖子**；
换英文原名 `Mindhunter` → **11 个帖子**，里面就有全 9 集的 1080p 中英字内嵌版。
反过来也有站点是中文剧名命中、英文名落空（国内压制组的中字版爱用中文剧名）。

**判据**：搜索结果页 `grep -oE 'thread-[0-9]+\.htm' | sort -u | wc -l` 为 0 时，
**不要就此下「本站无源」的结论**，换另一种语言的名字再搜一遍；两种都是 0 才转下一站。
流媒体剧（Netflix / Apple TV+ / DAZN 等）尤其容易**只在英文原名下有条目**。

**还要试「短关键词」——带副标题/系列前缀的全名经常搜不到。** 实测同一部剧搜 `追缉：炸弹客` → 0 条，
只搜核心名词 `炸弹客` → 命中「全8集 1080P 中文字幕」。冒号、顿号、系列前缀都会把命中切碎。
顺序：全名 → 去副标题的核心名词 → 英文原名，三种都 0 才算无源。

**同名的另一面：短名会撞一堆无关条目，靠「集数 + 年份」辨认。** 搜 `黑鸟` 会同时返回 1995 粤语版、
2012 版、2019 版等同名电影和另一部同名剧。**剧集认标题里的 `全N集`**（`[全06集]` + 年份 + 压制组），
电影认年份，**不要按第一个结果或体积最大的走**。

**站点分工实测**：现代美剧（Netflix / Apple TV+ / Starz 等）磁力熊覆盖率很低（站内搜常 0 条），
**悠悠MP4 才是主战场**；磁力熊的长处是经典老片和压制组影碟版。别因为磁力熊 0 条就判定无源。

#### 🚨 标题写着「中字」不等于能看：老剧的中字版常是 576p 级旧压制

**帖子数多不等于找到能下的版本，选之前先读分辨率。** 2010 年代前后的剧，悠悠MP4 上标着
「双语字幕 / 中英字幕」的往往是当年甚至首播当年的旧压制——实测某剧第一季的中字版全是
`BD-HR.AC3.1024X576` / `BDrip.720X400` / `HDTVrip.624X352`，在高分屏上就是糊的。文件名里直接能判：

- ✅ `1080P` / `2160P` / `1920X1080`
- ❌ `1024X576` / `720X400` / `624X352` / `HR-HDTV` / `HDTVrip` —— **哪怕标了「双语字幕」也别选**

只有低分辨率中字版时的正确动作：**如实告诉用户「中字版只有 576p 级」**，同时去 BTDigg 用
**中文剧名**搜国内压制组（`[47BT][中文剧名+第N季]…1080p/2160p`，中字美剧的高清版常只在这条路径上），
而磁力熊那侧给的 1080p 版通常是无中字的国外组（Grym / ROVERS / SiGMA / RARBG）发布——
看 `dn=` 里有没有 `中字|字幕|chs` 再决定，不要因为体积大、分辨率高就当成中字版。
**绝不要为了凑出「有中字版」把 576p 报成可用源。**

#### 🚨 「种子发布了」的帖子可能是空壳

标题齐全、字数也不少，但正文只有标题 + 版权行、`.torrent` 直链 **0 个** → 该帖已废，
不是你的解析器写错了。**判据：`grep -c 'bt\.uump4\.cc/btdown'` 为 0 且页面 <20KB**，
直接换下一个帖子，别在它上面反复抓或换 Referer 重试。

#### 帖子页四类下载链接——先分类再挑，别把外挂字幕包当内嵌

一个帖子页常挂着 **60+ 个 `.torrent` 直链**混在一起，按文件名分四类，**只有第一类是内嵌中字**：

| 文件名特征 | 是什么 | 取用 |
|---|---|---|
| `<剧名>.SxxExx.<规格>.chs.eng.mp4.torrent`<br>`中文名.<剧名>.SxxExx.720p-官方中字.mp4.torrent` | **中字烧录在 mp4 里**（硬字幕），单文件、零外挂 | ✅ **选它** |
| `...FIX.rar` / `....zip` / `...FIX字幕侠.torrent` | **外挂字幕包**，配原版视频用 | ❌ 违反不外挂硬规则 |
| `...WEB-DL...MZABI[rartv].torrent` / `...WEBRip...ION10.torrent`／文件名无 `chs`·`中字` 字样 | 原版**无中字** | ❌ 除非确实找不到中字版且用户同意 |
| `<剧名>.Sxx.整季.chs.eng.rar` | 整季打包 | ⚠️ 逐集能拿就别用整季包，逐集可控 |

**`.chs.eng.mp4` 是中英双行字幕烧进画面的硬字幕命名**（`chs` 简中 / `eng` 英语），
与 `UUMp4` 组同款命名——该组画面顶部固定有 `悠悠MP4 www.uump4.me` 硬水印，
**入库前抽帧确认水印，交付时主动说明**。

**🚨 抽帧除了验中文字幕，还要查有没有商业贴片广告。** 同一季里各集的处理可能不一致：实测 9 集里只有 1 集右下角间歇性压着一整块「医美 APP」贴片广告（同组其他集干净），另有若干集只在左下角带压制组小字水印。**水印/广告要按集核，抽查一集就推定全季一致会漏。** 发现整块商业广告必须主动告知用户，并给出「换另一套同源干净版本」的选项（代价是清晰度降档），不要默认用户能接受。

**同一季可能由不同组分别做**（实测 S02 的 E01/E02/E08/E09 是 Ncarbbs 的 WEBRip、E03–E07 是 MZABI 的 NF WEB-DL），
**凑齐全季要逐集取磁链，不是整取一包**；画质有细微差别，交付时讲明白。
每集 `torrent_to_magnet.py` 会报「外挂字幕文件: 0 个」+「文件数: 1」，两个都对上才是合格的内嵌版。
- 结果标题自带规格，直接筛：`[国英多音轨+简繁英双语特效字幕]` / `[简繁英字幕]` / `[国语配音/中文字幕]` / `[无字片源]`，加 `1080P` / `4K-2160P` 与体积
- 帖子页正文**没有磁链**，但页面里有 **`.torrent` 直链**（`https://bt.uump4.cc/btdown/YYYY/MM/DD/<hash>.torrent`）→ curl 下载后用 bencode 解析 info dict 得 btih 转磁链（`scripts/torrent_to_magnet.py`）
- 常见优质压制组：**DreamHD**（`片名[国英多音轨+简繁英双语特效字幕].2025.2160p.iTunes.WEB-DL.DDP.5.1.Atmos.HDR10+.H.265-DreamHD`，**字幕内封在 mkv**，不是外挂文件）；PandaQT 也常见
**版本挑选**：先按**分辨率 ≥1080p** 卡线（用户最新规则），再在同分辨率里挑码率/规格更好的。
4K 2160p HDR10+ 与 1080p H.264 都可以选，**选了 HDR/H.265 要主动说明需要支持设备**。

**同日直连实测**：✅ 6V电影 66s6.cc、SeedHub seedhub.cc、飘花 piaohua.com、电影天堂 dytt8899.com、BT蚂蚁 btmayi.cc（导航站，`?s=` 只给其他搜索引擎入口，不给磁链）；❌ `1lou.me`/`btbuluo.net`/`grab4k.cn` 直连 HTTP 000（改用 `web_extract` 试）；⚠️ `hdchd.cc`/`space-empires.com` 等高清 Discuz 论坛（DreamHD/REMUX 首发，标题写明“国英多音轨+特效中文字幕”）**只剩 3-5KB 登录壳页，拿不到 magnet**——别在这耗时间，去悠悠MP4 找同版种子。

**搜索技巧**：`web_search` 搜 `"片名" 年份 1080p 中字 magnet` 或 `"片名" 年份 btih`，命中 Discuz 论坛页后用 `web_extract` 直接提取 `magnet:?xt=urn:btih:<40位hash>`。

### ② 种子文件 → 磁链（btih 提取）

**悠悠MP4 的 `.torrent` 直链可用，但要验证取到的是完整文件**：`thread-<id>.htm` 帖子页里有完整的
`https://bt.uump4.cc/btdown/YYYY/MM/DD/<hash>.torrent`，带 `-e <帖子URL>` Referer 直接 curl。
路径：搜索页 `search.htm?keyword=` 拿 `thread-<id>.htm` 列表 → 逐个进帖子读标题规格 → 取 .torrent。
同站往往还有另一个帖子只放明文磁链，`grep -oE 'magnet:\?xt=urn:btih:[A-Za-z0-9]+'` 直接捞，比种子更省事。

🚨 **第一次下载常被截断**：同一 URL 第一遍可能只拿到 57344 B，`torrent_to_magnet.py` 报
`ValueError: bad bencode at <偏移>`。**判据是 bencode 能解析到底，不是 HTTP 200**。
报 bad bencode 就 `rm` 重下 1-3 次（实测重下即得完整的 108666 B），不要因为一次失败就换源：

```bash
for i in 1 2 3; do
  curl -sL --noproxy '*' -A "$UA" -e "https://www.uump4.cc/thread-<id>.htm" \
    "<torrent_url>" -o /tmp/x.torrent
  [ "$(stat -c%s /tmp/x.torrent)" -gt 100000 ] && break
  sleep 3
done
python3 scripts/torrent_to_magnet.py /tmp/x.torrent   # 输出里看「外挂字幕文件: 0 个 → 内封」
```

1lou 等站点只提供 `.torrent` 附件时：下载附件 → 用 bencode 解析 info dict → SHA1 得 btih：

```bash
curl -sL --proxy http://127.0.0.1:10808 -A "Mozilla/5.0" \
  "https://www.1lou.me/attach-download-<id>.htm" -o /tmp/movie.torrent
# 然后 python 解析（见 scripts/btih_from_torrent.py）
```

得到 `magnet:?xt=urn:btih:<HASH>&dn=<名称>` 后加入 PikPak。

### ③ PikPak 离线 + 拉回本地

与番号流程一致，详见 `pikpak-webdav-manager`：
- 动态取 `/Movie` 或 `/Inbox-JAV` folder id（不硬编码；pikpakapi 的 `path_to_id('/')` 可能返回空，用 `file_list(parent_id='')` 从根目录找 Movie 文件夹）
- **🚨 拉回通道（2026-08-27 CDN 直连 IP 已封，aria2 方案作废）**：离线完成后用 **WebDAV 15 并发**拉回——`bash /opt/data/pikpak.sh copy15 /Movie /tmp/dl`（或 `--files-from` + `--transfers 15 --buffer-size=32M`）。aria2 CDN 直链（`get_download_url` 取 `web_content_link`）**不可用**，仅历史参考
- 下载到 /tmp → ffprobe 校验 → 后台 cp 入库（跨文件系统，前台 mv 会超时截断），**不要直接下载到目标目录**（防幽灵 inode）

### ④ 重命名入库（2026-08-02 用户明确）

**普通电影**：下载完成后**必须改名**为 `中文片名.英文片名.年份.扩展名`（如 `致命黑兰.Colombiana.2011.mkv`、`应召女王.Madame.Claude.2021.mkv`、`池畔谋杀案.Swimming.Pool.2003.mkv`），存 **`/opt/data/Movie/`**（电影独立目录，与番号分开）。
**剧集（多集）**：建子目录 `Movie/剧名第一季(年份)/`，集数文件保留原名（如 `Stranger.Things.S01E01.1080p.BluRay.x264-SHORTBREHD.mkv`），字幕同目录。
**没有季概念的单季剧 / 短剧**：目录 `Movie/剧名(年份)/`，文件 `剧名-第NN集.mp4`（集号两位补零，便于播放器排序）。
目录名里的年份按**实际发行年**写，不要照搬文件名里压制组写的年份（见下「文件名里的年份不可信」）。

**改名时必须剥掉压制站的广告前后缀**：`[最新电影www.xxx.com]`、`【更多高清影视请访问 www.xxx.com】`
这类一律正则清掉（`re.sub(r'\[[^\]]*www\.[^\]]*\]', '', n)`、`re.sub(r'【[^】]*www\.[^】]*】', '', n)`），
文件夹名同样要剥。**0 字节的纯广告文件（.DOC/.MP4/.MKV）直接不拷**。
剧集按集号补两位前缀 `01.`…`29.` 便于播放器排序——云端的 `22.xxx` 有时是单数字，混排会乱。
**番号视频**（NMSL-011 等）：走 jav-auto-download 规则命名（`番号-女优名-描述.mp4`），存 `/opt/data/PikPak/Inbox-JAV/`。**两个规则不要混用**——用户明确纠正过：番号视频不能按电影规则命名入库。

> 🚨 **最新规则（2026-12-03 用户明确，覆盖下面所有体积限制）**：
> **不再卡「单片 10G 以内 / 单集 1.2G 以内」——只要清晰度 ≥1080p 就可以下。**
> 原话：“以后下载电影电视剧不用完全按照必须超过1.2G的规定，只要是清晰度超过1080p就可以下载”。
> 实操：**先看分辨率，≥1080p 即合格**；体积只用来在同清晰度里做取舍（同档取码率/规格更好的）。
> 曾经的「尽量 10G 以内」只在**清晰度相同**时作为次要参考，不再一票否决。
> 例外仍然成立：**中字是硬门槛，比体积和清晰度都优先**——无中字版分辨率再高也不能选。
> 另一个例外：**画幅决定的高度不足不算降级**。Apple TV+ 等 2:1 画幅的源是 `1920×960`（横向满 1920、
> 上下无黑边），文件名叫 1080p 但高度只有 960；这是原片画幅，补黑边到 1920×1080 一帧内容都不多。
> **判据：看宽度是否 ≥1920，而不是只看高度**——宽度够就是合格源，不要为此去换「补边版」。
>
> ⚠️ **历史规则（2026-09-27，已被上条覆盖，仅留档）**：
> **单片尽量 10G 以内，同档优先清晰度高的**。原话：“以后下载不要下载 30 多GB 大小一个的影片，尽量下载 10G 以内，优先清晰度高的下载”。
>
> 实操含义：
> - **先看体积，再看规格**——30-60G 的 REMUX / 4K 原盘不要选（即使带中字），除非用户特别要求
> - **剧集按「单集」体积衡量，不是整季总量**：这条规则管的是单个文件。29 集 4K 共 25.84G（0.89G/集）完全合规，
>   不要因为总量过了 10G 就退档选 1080p。单集 ≤ ~1.2G 即可，整季 20-35G 属正常
> - 在 **≤ ~11G** 的候选中挑**清晰度最高**的：4K/2160p + HDR > 4K 无 HDR > 1080p BluRay > WEB-DL
> - 实测最优档通常是 **`2160p.iTunes.WEB-DL.DD5.1.HDR.H.265-*`（BATWEB / PandaQT）**：约 9-11G，带 4K HDR + 国英多音轨 + 简繁英字幕，性价比最高
> - 其次 `UHD.BluRay.2160p...x265.10bit.HDR-ALT` 约 12-13G（稍超但源更好，可酌情）
> - 旧规则（2026-08-04“选最大版本”，如怪奇物语选 26.69G）**作废**，不要再按体积取最大

- 移入用 cp 后台 + 校验大小一致（rsync 未安装，用 `cp` + 手动对比字节数；跨文件系统 mv 会超时被截断）
- 移入后删 /tmp 源文件

## 🎬 番剧 / 多集动画（TV 版）：电影站搜不到不是无源，换追番站

用户要「有很多集的动画」「TV 版」「新番」时，**不要在悠悠MP4 / 磁力熊 / 电影天堂上死磕**——这几个站收的是电影和剧场版，TV 番剧命中率接近 0（搜「新番」「TV版」「第N集」「大山版」全部 0 条不代表没有，是站不对）。追番站才是主战场：

| 站 | 直连 | 代理 | 定位 |
|---|---|---|---|
| **蜜柑计划 mikanani.me** | 000 | ✅ 可用 | **中文字幕组主战场**，RSS + 站内搜索都通 |
| **nyaa.si** | 000 | ✅ 可用 | 英文字幕为主（Ommex / NanakoRaws），中字组也会搬 |
| share.dmhy.org | 000 | 200 但 0 字节 | 别当可用，除非另找到可用入口 |
| kisssub.org | 200（人机验证墙） | —— | 有 visitor-test 验证码，不要在它上面耗时间 |
| acg.rip | 000 | 000 | 不可用 |

**追番站一律走 `curl -x http://127.0.0.1:10808`**。直连返回 000 是网络位置问题，不是站点挂了——先用代理复测再换站。

### 蜜柑两条取数通道

- **站内搜索**（要「集号 → 标题」全集时）：`https://mikanani.me/Home/Search?searchstr=<urlencode 关键词>`，单页可上千条，标题在 `<a class="magnet-link-wrap">…</a>` 里
- **RSS**（要体积与放送日期时）：`https://mikanani.me/RSS/Search?searchstr=<关键词>`，**一次最多回 100 条**，`<enclosure length>` 是字节、`<pubDate>` 是日期
- **磁链不用下种子再解析**：站内搜索页每行都带 `data-magnet="magnet:?xt=urn:btih:..."`（HTML 实体要 `unescape`），一次搜索就能拿到上千条「集号 + 磁链」，比「逐集下 `.torrent` → bencode → btih」快一个量级。只有需要文件清单/外挂字幕判定时才下种子。

标题格式固定：`[字幕组]番名[集号][放送日期][编码][分辨率][语言标记]`。语言标记：`GB`=简体、`BIG5`/`繁`=繁体、`GB_JP`=简日双语。集号取 `[\[【](\d{3,4})[\]】]`，`[SP]`/`[生日特别篇]` 之类是特别篇，不计入连续段。

### 先算「能不能从头看」，再报方案

用户问「能不能从第一集开始下」时，**命中数不是答案**——533 条命中可能只有 533 个不同集、也可能中间缺 400 集。必须做集号覆盖分析，直接跑 `scripts/mikan_episode_map.py <关键词>`，它输出每集最佳画质、连续段、缺口、按百集分段的画质分布。判据：

- **连续段决定推荐起点**：在筛掉画质不达标的集之后，找最长的连续区间，报「能连续看的起点是第 N 集」，不要只报总集数
- **最初若干集缺失时如实说「最早只有第 N 集，第 1~N-1 集全网无源」**，不要拿剧场版或重制 SP 冒充
- **画质有硬分水岭**：老集常是 720P 老压制，某个集号之后突然全 1080P。把分水岭报给用户，并给两个选项——「画质优先从第 N 集起」和「故事线优先但前段只有 720P」
- **长篇番剧全量是几百 GB / 上千个磁链**，必须让用户先划区间（起止集 / 最近 N 集 / 某年份），不要默认下全集；先提议下 20 集试片源质量与水印，确认后再批量
- 逐集提交离线时**每集一个磁链**，不是整包；间隔 ~1.5s 避免限频，入库走「剧集」命名规则
- **提交完必须核对云端条目数 = 预期集数**。少的那些不是「还没下完」，多半是**死种**（无 seeder，离线永远不出文件）：同一集往往有多个字幕组版本，从搜索页拿该集的**另一个版本**重提即可；**只有唯一版本又下不来的，如实报给用户「第 N 集全网只有这一个种子且已死」**，不要默默少一集就交付。

### 答「这个情节出自哪一集」时，别把第 1 集当开头

番剧开播第 1 集往往是独立的日常小故事，**起源 / 设定交代另有其人**：多集 TV 的第 1 集、后来的重制 SP、剧场版，三者可能承载同一段设定且互相不一致。查证顺序：先在追番站按情节关键词搜集标题，再核「开播第 1 集的真实标题到底是什么」，最后才指向剧场版。回答时把「哪一版、哪一年、TV 还是剧场版」一并说清，不要让用户去翻一集根本不是那内容的第一集。

## 无 BT 源的流媒体独家内容（DAZN / Netflix 原创纪录片等）→ B站 + yt-dlp

有一类片子**在 BT 圈根本不存在**：流媒体独家出品、无蓝光/DVD 发行的体育/平台自制纪录片（案例：AC米兰 DAZN 纪录片《我们在一起很好 / Stavamo bene insieme》2022，用户要下载）。

**无源判定**：BTDigg 用**原文名 + 平台名 + 中文名**三路搜都没有相关命中（注意排除同名噪音：搜 `Stavamo bene insieme` 只出无关意大利语杂志 → 就是没有），就**不要再在 BT 站上耗时间**，转 B站。

**替代路径：B站（bilibili）**——国内字幕组/球迷会搬这类片子，常带机翻中文字幕：

1. `web_search`：`B站 中文片名 原名 全片 bilibili BV`
2. 探测确认是**全片**：`yt-dlp --no-warnings --dump-json "https://www.bilibili.com/video/BVxxxx"` → 核 `title` / `uploader` / `duration`，**时长与豆蔻/IMDb 对得上**（案例 93.5 分钟 vs 豆蔻 93 分钟）才是全片；否则只是片段
3. 下载（带字幕）：
```bash
yt-dlp -f "bv*[height<=1080]+ba/b[height<=1080]/b" --merge-output-format mp4 \
  --write-subs --write-auto-subs --sub-langs "all" --embed-subs \
  --retries 5 --fragment-retries 10 \
  -o "<目标目录>/<中文名>.<外文名>.年份.%(ext)s" "<B站URL>"
```
4. B站**未登录**通常最高 1080p（1080p60/4K 要大会员）——**分辨率上限就是搬运源的上限**，如实告知用户“这是全网最佳可得版本”，不要承诺 4K
5. 交付时说明“BT 无源”的结论 + 画质现实（用户关心源质量，别假装下了高清版）

**⚠️ B站标题里的“机翻中文字幕”可能是空头支票**（2026-09-16 AC米兰纪录片实测）：标题明写“机翻中文字幕”，但 `yt-dlp --list-subs` 只列出 `danmaku`；B站 API `https://api.bilibili.com/x/player/v2?aid=<aid>&cid=<cid>` 返回 `subtitle.subtitles: []`；全片 9 个时间点抽帧 OCR 也只有球衣名/水印 → **实际零字幕**。**下载前先核这三项**，别下完才发现没字幕（aid/cid 从 `yt-dlp --dump-json` 输出里捞）。

**确认无字幕时不要放弃**：不搞外挂字幕、也不用退货——用 `ai-subtitle-pipeline` skill 走 ASR 转写 + AI 翻译 + 内嵌（本次 93.5 分钟意大利语纪录片端到端约 15 分钟，生成 1319 条中文字幕，成功率取决于 ASR 是否支持该语种）。

**yt-dlp 安装**（本机 .venv 用 uv，PEP 668 环境无 pip）：
```bash
uv pip install --python /opt/data/.venv/bin/python yt-dlp
```

实战细节（含 47BT 与 B站两条路的分工、字幕模式）见 `references/streaming-exclusive-bilibili.md`。

## 只有网页播放、没有磁链的站（HLS + AES-128）

第三类源：既没有磁链、yt-dlp 也解析不了——**网页播放站**下发的是带 token 的 HLS 播放列表，
分片 AES-128 加密。**不要往 PikPak 离线那条路上绕**（没有磁链可喂），直接在本地拼流。

完整判据与实测数据见 `references/web-hls-site-download.md`，
脚本 `scripts/hls_aes_download.py` 已封装「取片 → 解密 → 拼接 → 转封装 → 校验」。

三条硬规矩：

- **先判权限，再谈下载。** 锁住的集，播放接口直接回 **HTTP 402 / 0 字节**——这是服务端拦截，
  不是前端遮罩，页面上看不出来。402 就是拿不到，如实告诉用户需要账号。
  **不要尝试伪造 token、扒 key、逆解密绕过付费墙**；已确认可下的集照常下，锁住的单独列出来。
- **ffmpeg 直接吃这类站的 m3u8 会静默卡死。** 症状是进程活着、不报错、不生成文件，
  `/proc/<pid>/io` 的 `read_bytes`/`write_bytes` 全是 0。**同一批分片用 curl 逐片取是稳的。**
  判据是「io 归零」而不是「慢」——慢就等，io 为 0 就换打法，别在 ffmpeg 上反复调参。
- **交付校验只认两样**：`ffprobe` 总时长与站点标注对得上，以及每个分片字节数非零。
  分片数 × 单片刻长 与总时长对不上就是漏片，别急着入库。

**集数要自己数，不要信用户口述的集数。** 选集区的权限分布常是「首尾免费、中间全锁」，
用户看到的集数往往只是他能点开的或他数到的那一段——以选集区总集数为准，
把「共 N 集 / 免费哪几集 / 会员哪几集」摊开报给用户，别只报「下到了几个」。

### 🚨 rclone 远端路径必须带 `pikpak:` 前缀，漏了它 rclone 当本地目录找

`rclone copy "Movie/某目录" /tmp/dest`（漏 remote 名）不会报「路径非法」，而是按**本地相对路径**去找，
连打 10 轮 `error reading source root directory: directory not found` 后以 **exit 3** 退出——
看起来像「云端目录不存在 / 离线没完成」，实际只是命令写错了。

**判据：日志里出现 `Local file system at <路径>`** —— 只要有 `Local file system`，就说明 rclone 根本没走
remote，回去补 `pikpak:`，不要去查云端、更不要重新提交离线。

### 🚨 rclone 从云端拉回**必须加 `--include` 过滤**（2026-09-27 驯龙高手事故）

云端 `/Movie` 里可能压着**历史遗留目录**（实测 `周星馳全集.Stephen.Chow.1988-2017.BluRay` **67.9GB / 25 个文件**）。
若直接 `rclone copy pikpak:/Movie /tmp/xxx` 而不加过滤，**会把它们全部拉下来**（已误拉 4.1GB 才发现）。

**正确写法**：
```bash
rclone copy pikpak:/Movie /tmp/dest \
  --include "How.to.Train.Your.Dragon*" \   # ← 必写，按本次片名过滤
  --transfers 3 --buffer-size 32M -v
```
- 多部不同名时堆多个 `--include`；片名有中文就用中文片名通配
- 下载后**立刻 `ls` 目标目录确认只有本次内容**，别等跑完
- 一旦误拉：`ps -eo pid,cmd | awk '/[r]clone copy/ {print $1}'` 取 PID（**不要用 `pgrep -f`，见下**），kill 后 `rm -rf` 误拉的目录

**🚨 过滤条件必须按「作品名」收窄，绝不能用集号通配。** `--include "*S02E0[1-9]*"` 这类写法会把**云端同一目录下所有剧集的同集号文件**一起匹进来——实测因此把一整季无关的 4K 剧集（6 个文件、每个 3.5G）拖进了下载队列，跑了两分钟才发现。作品名要写进每一个 `--include`：

```bash
rclone copy pikpak:/Movie /tmp/dest \
  --include "MINDHUNTER.S02E*" --include "Mindhunter.S02E*" \
  --transfers 9 --buffer-size 32M
```

同一部剧集常同时存在**大小写两种前缀**（不同压制组命名习惯不同），两个 `--include` 都要写，否则会少下一半集数。

**🚨 起跑前先 `--dry-run` 数一遍命中**，这是唯一能在开跑前发现「过滤写太宽」的手段：

```bash
rclone copy pikpak:/Movie /tmp/dest \
  --include "A.S02E*" --include "B.S02E*" --dry-run -v 2>&1 \
  | grep -c "Skipped copy as --dry-run"
```

数字必须等于预期文件数，且输出里不能出现别的作品名。**这一步只花几秒，能省掉整轮白下。**

**🚨 中断 rclone 会连 `.partial` 一起删掉，没有断点续传。** 终止信号一到，rclone 逐个打印 `<file>.partial: Removing failed copy` 再删文件——所以「先跑着、发现过滤错了再停」等于从头再来。**先 dry-run 再开跑**才是省时间的顺序，不要指望续传。真要断点续传时走 WebDAV 直连 curl（`-C -` / `-r` 分块，见上文「第 4 层」与 `scripts/pikpak_webdav_chunks.py`）。

**🚨 更不要写「速度低了就杀 rclone 重启」的自适应守护脚本。** 看着很聪明，实际是负面效果：每次重启都把在途分片清零，而限速是**配额问题、重启解决不了**，于是脚本自己在「爬一点 → 清零 → 又从零爬」之间循环。实测这种守护脚本空转 40 轮、一个文件都没多下。低速只有两条路：换通道（代理/换节点）或换可续传的 curl 分块；**绝不能靠重启 rclone 翻身**。

### 🚨 `pgrep -f` 在 for 循环里也会自杀（2026-09-27 再次踩到）

已知 `pkill -f '<模式>'` 会匹配到**自己的命令行**而自杀。
**同样的问题也发生在 `for p in $(pgrep -f 'rclone'); do kill $p; done`** —— 你自己的
`bash -c` 命令行里包含 `rclone` 字样，于是 `pgrep` 把当前 shell 也匹进去了，
结果最后一条命令自己被 SIGTERM（表现为 `exit_code: -15`，后续命令未执行）。

**安全写法**：
```bash
# ✅ 用 ps + [x] 技巧排除自身
for pid in $(ps -eo pid,cmd | awk '/[r]clone copy/ {print $1}'); do kill "$pid"; done
# ✅ 或先看再杀
ps -eo pid,cmd | awk '/[r]clone copy/ {print}'
```

## 踩坑记录

- **🚫 PikPak 的 WebDAV 是只读的，本地文件写不上去**：`rclone copy <本地文件> pikpak:...` 会拿到
  `413 Request Entity Too Large`（大文件）或 `unchunked simple update failed` + HTML 错误页（小文件，
  100KB 也一样），偶发的 `DirMove MOVE call failed: 500` 是同一回事。pikpakapi 也没有 upload 方法
  （只有 `offline_download` / `file_list` / `file_batch_move` 这一类）。
  **所以本地成品（重封装、烧字幕、网页直下的片子）进不了云盘，云端内容只能靠离线下载产生。**
  交付时就放本地，不要承诺「传回网盘」。这条会随 PikPak 改版变化——**下次要做上传前先用 100KB 小文件
  试一次 PUT**，通了就说明它开了、照当时接口写；不通再按上面这条走。
- **🔑 PikPak token 失效（`invalidate refresh token token index 3 not found`）→ 重新登录刷新（2026-09-15 黑钱胜地）**：`.pikpak_token.json` 里存有 `username`/`password`/`device_id`，直接重新 login 即可，不要以为账号被封：
  ```python
  old = json.load(open('/opt/data/.pikpak_token.json'))
  client = PikPakApi(username=old['username'], password=old['password'], device_id=old['device_id'])
  await client.login()   # 登录后把新的 access/refresh/encoded_token + device_id 写回同一 JSON
  ```
  **device_id 必须沿用旧的**（换新 device_id 可能触发风控）。
- **🧹 删云端源：文件夹用 `purge`，散文件用 `delete`**：`delete` + `rmdir` 两步法在文件夹含**子目录**时 rmdir 会报 `directory not empty`（黑钱胜地案例：残留「封面以及截图」子目录），文件夹一律 `rclone purge "pikpak:/Movie/<文件夹>"` 递归一步干净。但 **`purge` 对单个文件不生效**——对 `.mkv`/`.mp4` 散文件用 `rclone purge` 会静默失败（批量清理时表现为「⚠️ 失败」，容易误以为云端没删干净），散文件必须用 `rclone delete "pikpak:/Movie/<文件名>"`。清理完用 `rclone lsf` 回验列表里确实消失。
- **🔠 pikpakapi `path_to_id` 大小写敏感（2026-09-16）**：`await client.path_to_id('/inbox-jav')` 返回**空列表** → `r[0]['id']` 抛 `IndexError`；必须写 `/Inbox-JAV`（与云端目录名完全一致）。取不到 folder id 时先核对大小写，别怀疑账号或目录被删。
- **🔧 pikpakapi `file_list()` 的参数是 `size=` 不是 `limit=`**：`file_list(parent_id=x, limit=100)` 直接抛 `TypeError: got an unexpected keyword argument 'limit'`。签名是 `file_list(self, size: int = 100, parent_id=None, next_page_token=None, additional_filters=None)`。写脚本前 `inspect.signature(PikPakApi.file_list)` 看一眼，别按常见 SDK 习惯猜。
- **✏️ 云端改名不要指望 pikpakapi（无 `rename` 方法）**：调 `client.rename(...)` 直接 `AttributeError`。
  正确做法：`file_batch_move([file_id], 目标folder_id)` 把视频**移到 `/Movie` 根**（保留原英文名），
  **改名放在本地入库那一步做**（`中文片名.英文片名.年份.ext`）——效果一样，少一次 API 往返。
  移出后原文件夹用 `delete_to_trash([folder_id])` 删；trash 是异步的，列表里可能还看得到一会儿。
- **📊 离线进度别用 `offline_list()` 判断**：PikPak 任务**完成后即从 `offline_list()` 列表移除**，常返回 `tasks: []`（看起来像“任务没建成功”）。**可靠判定**：轮询云端目标文件夹，统计**内部真实文件的体积**，接近预期（≥99.5%）或连续数轮不增长即算完成。
  - 🚨 **必须递归进文件夹统计**：离线结果常是文件夹，顶层 `file_list` 看到的是 `kind=folder, size=0`，**顶层体积恒为 0.00GB 且「连续两轮不变」会被误判成「已完成」**（本 skill 旧版就按顶层判，直接报了个假的「离线完成」）。正确做法是拿到 folder id 后再 `file_list(parent_id=folder_id)` 累加内部文件（子目录可能还有一层，递归两层足够），并数**>100MB 的视频文件个数**作为第二判据。
  - 顶部导航栏的「在线文件夹刚创建时大小显示 0.00GB 属正常」，与本条是同一现象。
- **🔁 离线提交报错后重试会产生重复文件，交付前必须数条目数**：`offline_download` 偶发抛错（`HTTP Error on attempt 1/3`）时重试，PikPak 可能已经把第一次也建成了任务，结果同一集出现两份——文件名带 `(1)` 后缀，如 `Mindhunter.S02E04...eng(1).mp4`。**提交完先数「云端条目数 == 预期集数」**，多出来的用 `rclone delete "pikpak:/Movie/<带(1)的文件名>"` 删掉（散文件用 `delete` 不用 `purge`），再开始拉回。若不删，它会算进体积判定，让「实际字节比预期多」这条判据失灵，也多下一份。
- **🧩 shell cwd 陷阱**：若在 `/tmp/xxx` 里执行过命令又 `rmdir` 了该目录，后续 terminal 调用的 shell cwd 仍是已删目录 → 报 `cd: No such file or directory` / `Exit 126`，或 python 报 `getcwd: cannot access parent directories`。**修法**：下一个 terminal 调用显式传 `workdir=/opt/data`。
- **🐍 跑 `/opt/data/.venv/bin/python3` 的 heredoc 要加 `env -u PYTHONPATH`**：`browser_exec` 会把浏览器的 3.14 venv 写进 `PYTHONPATH` 并遗留给后续 shell，于是明明指定了 .venv 解释器，`import PIL` 仍抓到浏览器那份，报 `ImportError: cannot import name '_imaging' from 'PIL'`——看着像 PIL 装坏了。**判据：报错路径里出现 `installs/.../venv/lib/python3.14/site-packages`**，就说明是 PYTHONPATH 顶掉的，不是环境损坏。占位图拼图、抽帧、torrent 解析这类脚本一律 `env -u PYTHONPATH /opt/data/.venv/bin/python3`。
- **🚫 `pkill -f '<模式>'` 会杀掉自己（2026-09-15 停黑钱胜地 S02 时）**：`pkill -f` 匹配**整条命令行**，而你的 terminal 命令行里恰好包含那个模式字符串 → 把自己所在的 bash 连同后续命令一起 SIGTERM 掉（表现为 `exit_code: -15`、后半段命令没执行、状态不可信）。**正确做法**：先 `pgrep -af '<模式>'` 看命中哪些 PID 并确认没有自己，再 `kill <精确PID>`；停后台任务优先用 **process 工具的 session_id**（`process(action='kill', session_id='proc_xxx')`），不要用 pkill -f 匹配长模式。
- **⏱ 后台下载的“完成通知”可能只代表包装 shell 退出（2026-09-15 黑钱胜地）**：`terminal(background=True)` 里写 `nohup rclone copy ... &` 时，**包装 shell 退出就发完成通知**（几十秒后），而 rclone 还在跑——别把那条通知当“下载完成”。**两种安全写法**：① 前台跑 rclone（通知与下载同寿）；② 另起一个等待脚本 `while ls <目录>/*.partial >/dev/null 2>&1; do sleep 30; done` + `notify=true`，那才是真正的完成信号。判断完成也要看**两个条件**：`.partial` 数量归零 **且** rclone 进程（`pgrep -af 'bin/rclone'`）已退出。
- **🚨 网络命令必须带 timeout（2026-08-16 驭风男孩 gateway 卡死事故）**：`rclone lsf pikpak:Movie/` 在 PikPak 瞬时连接故障时会**无限挂起** → agent 的 terminal 调用不返回 → gateway 线程死循环烧 CPU（实测单线程 97%）→ 整个微信网关无响应（用户感知"死机"，且恰好发生在启动 skill 之后，容易误判成 skill 问题——**skill 本身是好的，是网络调用挂起拖死了 agent**）。预防：**所有 rclone/PikPak/curl 网络命令一律加 `timeout <秒>` 前缀**（如 `timeout 60 /tmp/rclone lsf "pikpak:Movie/"`），长下载用 background=true + notify_on_complete，不要前台长阻塞。gateway 卡死诊断与恢复见 `weixin-gateway-troubleshooting` skill。
- **🚨 时长校验禁用 bc 命令（2026-08-04 三剧连环误删事故）**：批量脚本写 `echo "$dur > 100" | bc` 判断时长，但**服务器没装 bc** → 判断恒为空 → **已下载成功的完整文件全部当失败删除**（护宝寻踪 8 集 45 分钟正常时长全被 rm）。症状隐蔽：日志显示 `校验失败 (dur=2734)`，时长明明是正常的。**必须用 python 判断**：`[ "$(python3 -c "print('1' if float('$dur') > 100 else '0')" 2>/dev/null)" = "1" ]`。所有批量校验脚本统一走 python，不要假设系统装了 bc。附带影响：**改完校验逻辑后，旧进程仍在跑旧逻辑**——重启脚本才生效，已启动的后台任务要 kill 掉用修好的版本重跑（配合 `--continue=true` 断点续传不浪费已下载部分）。
- **Cloudflare 站不要死磕**：yts/1337x/bt4g 全部 CF 拦截，直接换 Discuz 论坛或 web_search 挖 hash
- **电视剧批量下载（多集，2026-08-04 护宝寻踪实战）**：电影天堂（dytt8899.com）剧集页**每集一个独立磁链**（`dn=剧名XX.mp4`），页面 **GBK 编码**。流程：① curl 抓页 → python `raw.decode('gbk')`（UTF-8 解码会失败/乱码）② 按 `<tr>` 行解析 `re.findall(r'<tr[^>]*>(.*?)</tr>', html, re.S)`，行内含 `magnet:?xt=urn:btih:<hash>&dn=剧名XX.mp4`（36 集 = 36 个唯一磁链，页面每个磁链出现两次需去重；第一行 `<tr>` 是剧集简介不含磁链，注意跳过）③ 批量 `offline_download(url, parent_id=inbox_id)` 加 PikPak（每集间隔 ~1.5s 避免限频，36 个全成功）④ 等 ~60s 后批量 `get_download_url` 取 CDN 直链存 JSON ⑤ aria2 批量下载：**并发槽位控制 `pgrep -fc aria2c` 计数 ≤3**，下载到 /tmp → ffprobe 时长校验（>100s 才算完整，防假种子）→ cp 到 Movie/ → rm /tmp ⑥ 每集独立校验+入库，**已完成文件跳过**（幂等，重启安全）。**电视剧入库目标 = Movie/**（与番号分开，用户 2026-08-04 确认）。
- **🚨 站点 `.torrent` 直链里带 `[` `]` 空格等字符时，curl 会报 `option : blank argument where content is expected`**（它把方括号当成了 URL 的结束）。不是链接失效、不是被墙——**整段路径逐段 `urllib.parse.quote` 再请求**即可。判据：`grep -oE 'href="[^"]+\.torrent"' 页面` 拿得到完整链接，直接喂给 curl 就报错。
- **🚨 同名不同片：搜中文译名会撞上同名的外国片。** 实测搜「伴我同行」返回一半是 **1986 年美国片《Stand by Me》**（人家也有 4K UHD 蓝光），与动画电影同名。挑版本前先核标题里的**年份 + 原名 + 压制组**（动画片常见 `Stand.by.Me.Doraemon.<年份>`），`dn=` 里没有原作名前缀的一律当无关片排除。
- **中文压制版链接常失效**（如 nbwin 的"简繁字幕版"）——优先找"高清原版+内封中字"的压制组版（CATCHPLAY WEB-DL / CMCT / CHD 等），而不是去下外挂字幕
- **用户规则冲突时以最新为准**：JAV 流程允许 subtitlecat 外挂（jav-auto-download），但**电影/剧集明确禁止外挂**——两个 skill 各自独立，不要串
- **PikPak 限速要看是「单文件」还是「节点配额」**（2026-08-01 NMSL-011 单文件被限到 20-250KB/s、同期其他文件 6-19MB/s；2026-11-08 则相反，全批都慢、换版本无效、**换代理节点立刻恢复 25MB/s**）。判据就在「同期别的文件快不快」：快 → 单文件限速，换版本或挂后台慢慢爬；不快 → 节点出口配额打光，换节点。见上文「三层判定」。
- **PikPak CDN 全节点 503（间歇性故障）**：同一批新取的 URL 可能全部 503（errorCode=29）。不要逐个重试——杀掉所有失败的 aria2，**等 10-30 分钟**（用 `sleep 600 && 重取URL && 重启下载` 的后台脚本），CDN 恢复后重新 `get_download_url` 换新 URL 即可，旧 URL 过期没用
- **种子文件夹常混入广告文件**（BBQDDQ.com 压制组种子尤甚：`.png`/`.doc`/`.pdf`/`.mkv` 名义的 0 字节广告）：离线结果是文件夹时 `file_list` 列内部文件，**只挑 size > 100MB 的真视频取 URL**，广告文件跳过
- **PikPak 离线结果可能是文件夹**（kind=drive#folder，size=0）：电影种子常把视频包在子目录里。取 URL 前必须 `file_list(parent_id=<folder_id>)` 找到内部视频文件，再用其 id 调 `get_download_url`。参考 jav-auto-download 同款坑。
- **PikPak API 删除方法**：没有 `offline_delete`，删离线任务用 `delete_tasks([task_id])`；删网盘文件用 `delete([file_id])`。可用 `dir(client)` 先确认方法名再调用。
- **rclone 删云端源必须 delete + rmdir 两步（2026-08-16 驭风男孩）**：`timeout 120 rclone delete "pikpak:Movie/<目录>/"` 只删文件，**空目录壳仍留在 `lsf` 列表**；补 `timeout 120 rclone rmdir "pikpak:Movie/<目录>/"` 才彻底移除。验证：删除后 `timeout 60 rclone lsf` 目录名应从列表消失。下载到本地验证完整后必须删 PikPak 源（用户规则）。
- **aria2 显示 0KB/s 但文件已是满大小 ≠ 卡死**：aria2 预分配文件，`stat` 看到完整大小但速度 0 可能是下载已完成、只是 `.aria2` 控制文件残留（进程被杀/异常退出时常见）。**验证法**：杀进程 → `rm .aria2` → 用 `--continue=true` 重启同一 URL，若立即报 `Download has already completed` 说明文件其实完整，直接 ffprobe 校验后入库（2026-08-01 池畔谋杀案案例）。
- **并发上限 3**：用户明确要求最多同时下 3 个文件（2026-08-02）。批量下载用并发计数循环（`pgrep -fc aria2c` 计数 + 等待槽位）或 `xargs -P3`，不要一次全开。NMSL-011 等大文件挂后台慢慢爬即可。
- **🗣 国语原声片无字幕轨 ≠ 缺中字**：中文电影/动画（如《罗小黑战记》）的原声就是国语，
  `ffprobe -select_streams s` 为空**不是缺陷**。判定顺序：先看音轨语言
  `ffprobe -v error -select_streams a -show_entries stream=index:stream_tags=language,title -of csv=p=0 file`
  —— 全是 `chi`/`国语` 就把“无字幕轨”如实说成“国语原声，无需字幕”，别再去搜“中字版”白费力，
  也别因此把片子判为不合格。只有**外语片**才适用“必须有内嵌中字”硬规则。
- **"中文字幕"磁链标注不可靠**：NMSL-011 磁链名标"中文字幕"但 ffprobe 无字幕流、抽帧也无硬字幕（只有水印）。电影下载后同样要验证内嵌字幕：`ffprobe -select_streams s` 查字幕流；无流时**抽帧查硬字幕**。
  - **抽帧后优先用 `vision_analyze` 直接读图**判定有没有中文、原文是什么——比本地 OCR 链条短，也不受 OCR 运行时缺系统库影响。问题是**画面上的字**，视觉模型本来就擅长。
  - **多集/多帧一次判：每集抽 3 帧、裁底部条带、竖着拼成一张对照图再交给 `vision_analyze`**——比逐帧调用
    省十几倍往返，还能横向看出「哪几集有字、哪几集是空镜」。拼图时用 PIL `ImageDraw.text` 在每条左上角
    写 `E01_900` 这类**集号+秒数**标签，vision 会按标签逐条回答。**每张图别超过 12 条**（4 集 × 3 帧），
    再多它开始漏看。台词稀疏的剧（长镜头多）按 3 帧抽会有整集全空的假象，换时间点（如 420/1200/2100/3300s）
    补抽一轮再判。
  - 🚨 **必须抽 ≥3 个不同时间点再判「无字幕」**：无对白的空镜（群像、街景、静物）抽出来就是没字，单帧误判率很高。实测同一部片 2400s 和 1500s 两帧都是空镜「无字幕」，3000s 才抽出「向他的母星报告」——**差点把一部有内嵌中字的片子判成无字幕版**。抽帧位置选对白密集处（人物说话、正反打），或隔 10-15 分钟各抽一帧，至少一帧出字即可判合格。
  - 🚨 **同一集里也可能一部分帧只出英文、另一部分帧出中英双语**。实测一集三个时间点里有一帧只有英文字幕，另两帧清楚是「中文在上、英文在下」——**单帧只见英文同样不能判「无中字」**，多帧里至少一帧出中文即合格。
  - 🚨 **抽帧文件名要用「集号」做标识，不要用片名前缀**：`f.split('.S02')[0][:2]` 这种取法会让 `Mindhunter.S02E04` 和 `MINDHUNTER.S02E08` 都得到 `MI`，第二集直接覆盖第一集的帧，等下去 vision 时看到的是同一集的图。用 `S02E04` 这样含集号的串，或加一个 index。
  - HDR 片源抽帧前必须先色调映射（见下条），否则发灰、什么都看不出来。
- **🚨 无字幕流但有"烧录硬字幕" = 也算中字版合格（2026-09-07 知无涯者案例）**：WEB-DL 中字版常是**烧录硬字幕**（中文字幕烧进画面，无音轨字幕流）。`ffprobe -select_streams s` 返回空 ≠ 没中字。必须抽帧 OCR 分辨两态：抽帧出中文对白 = 硬字幕**合格**，可正常入库；抽帧无字/只有水印 = 真无中字，如实告知。知无涯者 PARKHD 版即无字幕流但 OCR 在 1800s/3000s 抽出"起来国王要来了"等中文对白 → 中字确认入库。
- **假种子/截断种子（2026-08-02 野兽女孩事故）**：磁链标注 720P 完整版，下载后 ffprobe 发现时长只有 **4分45秒**（6840帧）——种子本身是截断/假货，PikPak 离线 + aria2 拉回全程无异常，只有 ffprobe 时长能识破。**每部电影下完必须核对时长是否符合预期**（野兽女孩 108 分钟 vs 实际 4分45秒 → 换另一个磁链 `6115DA56` 拿到 1.31GB 完整版）。不要只看文件大小/有无字幕流就入库。同类坑：小文件（<500MB 的"完整电影"）尤其要怀疑。
- **🚨 核时长要取「正片」的官方数字，流媒体页面的时长多数是预告**：腾讯视频等页面上挂的
  `时长 01:41` 往往指那一条预告/花絮，不是正片。照它比对会把一部 118 分钟的正片误判成「时长不符」。
  **交叉核三个来源**：豆瓣条目页「片长」、1905/百科类条目、导演访谈或官方通稿原话
  （导演发文写「全片时长 118 分钟」是最硬的证据）。三者一致才拿来做判据。
- **🚨 文件名里的年份不可信，别据此判断是不是同一部**：压制组会把 2026 年的片子写成 `.2024.`。
  判定同一部看**剧情、语言/音轨、时长**三项（如豆瓣标「潮汕话/普通话」对上文件的双音轨国语+潮汕话），
  对上了就按**正确年份**改名入库，并在交付时告诉用户原文件名是错的。
- **🚨 WebDAV 对新移出文件同步延迟（2026-08-27 知无涯者实战）**：pikpakapi `file_batch_move` 把视频移出到 `Movie/` 根后，**rclone/WebDAV 可能数分钟看不到该文件**——`rclone lsf` 返回空、`--dir-cache-time 0s` 仍不可见，但 pikpakapi `file_list` 已确认文件在根目录。这是 **PikPak WebDAV 服务的索引同步延迟**（非 rclone bug）。**对策**：移出后不要立即下载，用后台脚本每 30-60s 探测 `timeout 50 /tmp/rclone lsf pikpak:/Movie | grep 文件名` 直到可见再启动 WebDAV 拉回（上限 ~30 分钟轮询）。

> 🚨 **写完这条后自己踩的坑（2026-09-25 史前星球 S3）**：不要给 `rclone lsf` / `lsl` 加 `--dir-cache-time 0s`！那是 **VFS 专用 flag**，`lsf`/`lsl` 会直接报 `Error: unknown flag: --dir-cache-time` 并**输出 0 条**。轮询脚本里 `grep -c` 永远得 0 → 看起来像“同步一直不到位”，实际文件早就在了（白等 6 分钟）。
> **判据**：轮询计数恒为 0 **且** `rclone lsf` 的 stderr 里有 `unknown flag`。**验证命令能否用**：先手动跑一次 `timeout 60 rclone lsf pikpak:/Movie`，确认能列出内容再写进循环。真延迟与命令写错都会表现为“看不到”，先排除后者。批量移出多文件后通常等几分钟即可见（5 部电影场景），**单文件移出后立即探测常遇延迟**——别以为移出失败，继续等。
- **🎨 HDR 片源抽帧 OCR 必须先色调映射（2026-09-27 变形金刚实战）**：4K UHD 片源（`color_transfer=smpte2084`、primaries `bt2020`）直接抽帧会得到**发灰的低对比画面**，OCR 识别率极差甚至完全识别不到字幕，容易误判成"无中字"。**先查 `color_transfer` 再决定要不要 tonemap**：为 `smpte2084` / `arib-std-b67` 才是 HDR，必须 tonemap 再 OCR；返回 `unknown` 或空 = SDR 片源，**此时套 tonemap 会报 `code 3074: no path between colorspaces` 并抽帧全部失败**，直接用 `-vf scale=1280:-1` 抽即可（别把 tonemap 当固定动作，先探一次再拼滤镜）。HDR 片源的 tonemap 写法：
  ```bash
  ffmpeg -ss 3600 -i in.mkv -frames:v 1 -vf "zscale=t=linear:npl=100,format=gbrpf32le,zscale=p=bt709,tonemap=tonemap=hable:desat=0,zscale=t=bt709:m=bt709:r=tv,format=yuv420p,scale=1280:-1" -y /tmp/f.jpg
  ```
  实测色调映射后中英双语硬字幕正常识别（900s → `别担心 / No,no,no. No worries.`；3600s → `比《世界末日》劲爆一百倍我对天发誓 / This is easily a hundred times cooler than Armageddon...`）。① ffmpeg 按内容探测格式，**扩展名异常也不用先改名**；② HDR 片还要注意水印——UUMp4 组画面顶部固定有 `悠悠MP4 www.uump4.me`。
- **⛔ 别把 python 脚本输出接 `| head -N`（2026-09-27 静默丢产物）**：`python3 x.py | head -80` 在 head 读满 80 行后关闭管道 → python 收到 **SIGPIPE 被杀**，**脚本末尾的 `json.dump(...)` 等副作用根本没执行**。症状极具误导性：**stdout 看着完全正常**，但产物文件不存在或是旧版本（本次白跑一轮抓取，报 `FileNotFoundError` 才发现）。**正确做法**：
  ```bash
  python3 x.py > /tmp/out.log 2>&1; echo "exit=$?"; tail -40 /tmp/out.log
  ```
  长输出脚本一律重定向到文件再读，不要用 head/tail 截管道。
- **批量离线/拉回性能基准（2026-09-27 变形金刚 7 部 236GB）**：7 个磁链**同时** `offline_download`（间隔 2s）→ **60 秒全部离线完成**；`rclone copy` **7 文件并行 + `--buffer-size 32M`**（7×32M≈224MB，本机 15.7G 内存扛得住）实测 **85-91 MiB/s**，236GB ETA 约 40 分钟。**注意 rclone 会预分配**，`du -sh` 立刻显示满体积、`df` 立刻扣减 —— 别把预分配当"已下完"，判据是 `.partial` 归零 + 进程退出。
- **🚨 `.partial` 自己的体积也被预分配，用它判断进度一定错**：多线程模式下 rclone 一开跑就把
  `.partial` 撑到目标大小——目标 963.998 MiB 的集数，`ls -la` 立刻显示 0.941 GB，**实际可能才传了 0**。
  拿 `ls -la *.partial` 估进度会得出「已爬满」或「已停滞」的假结论，我就据此误报过一次。
  **唯一可信的进度源是 rclone 自己的 `--stats`**：后台跑时用 `process_manage poll` 读
  `xx MiB / yy MiB, NN%, X MiB/s, ETA`。判完成仍只能是 `.partial` 归零 + 进程退出，
  **永远不要用体积比对代替**。
- **无字幕版入库标注**：用户允许"入库但标注清楚无字幕"（2026-08-02 野兽女孩：韩语无字版按用户要求入库，文件名加"韩语无字幕"标注，用户自己想办法补字幕）——入库前问用户或按用户要求标注，不要擅自拒绝入库。
- **avgood.com 站点结构（2026-08-04 水管工/野兽女孩）**：avgood 是中文成人影视资源站，分两种页面：`/c/` = **在线区**（仅播放，无磁链）、`/t/` 或下载二区 = **下载区**（有 `magnet:?xt=urn:btih:` 明文，`web_extract` 可提取）。同片可能有多个条目（不同大小/时长/清晰度），逐个检查。搜不到时用 `web_search site:avgood.com 片名`。菲律宾/韩国三级等资源该站覆盖面好，是 BT 之家之外的重要补充源。
- **flash2u 神魂颠倒论坛（2026-08-04）**：帖子会标注 `Subtitles Internal: Chinese`（内嵌中字），但下载链接常是第三方网盘（xunniufxp 等），**这些网盘链接容易失效/无法直接磁链**。处理：把网盘链接当作"存在中字版"的线索，去 avgood 或 BT 之家搜同片磁链版。
- **找片顺序（2026-08-04 验证）**：`web_search 片名 年份 中字 magnet` → BT之家(1lou.me) 种子附件 → avgood 下载区磁链 → flash2u（网盘链接仅作线索）。三个来源互补，全都没有再告知用户。
- **中字版搜索核心技巧（2026-08-27 五部经典实战）**：磁力熊/电影天堂只有无字原版时，**用 BTDigg 搜压制组种子名**——`MiniHD`/`BTBTT`/`高清影视之家`（BBQDDQ.com、HDBTHD.com、BBEDDE.com 等转发站），典型命名「片名[国语音轨+中文字幕/简繁字幕].1080p/2160p...」。优选「国语配音+中文字幕」WEB-DL 2160p 60帧版（爱奇艺/优酷源）和 REMUX 版（无损最大最清晰）。种子文件夹名带压制站前缀（【高清影视之家...】），处理同 jav：移出视频→删 3 个 www.HD 开头广告→file_list 验证后才删文件夹。
- **经典老片中字版寻找路径（2026-08-27 验证，5 部豆瓣高分片实战）**：① **磁力熊站内搜索**（EmpireCMS POST，见上表）——压制组中字版（CMCT/CHD）常直接命中；② **BTDigg 代理搜索**（限流友好间隔）——能搜到大量版本但中字标注少；③ 网盘站（bzswh.com / yhzyw.cc / wpxz.pro 等）——有"国语音轨/中文字幕"版但**只有网盘链接无磁链**，仅作"存在中字版"的线索，别死磕；④ hdchd.cc 等高清论坛有国英多音轨简繁字版但被 Cloudflare 拦（需浏览器过 CF）；⑤ 电影天堂（dytt8899）搜经典老片常无结果（GBK 搜索 + `--data-urlencode`）。**找不到内嵌中字版就如实告知用户，不直接用无字版**（用户硬规则）。
- **PikPak CDN URL 过期（2026-08-04 心灵猎人事故）**：批量取完 URL 后隔较久才启动 aria2，CDN URL 可能已过期——aria2 显示 INPR（下载中）但实际只拉到 **61-150 字节的空文件**，ffprobe `dur=` 为空，校验全挂。**症状不是报错而是静默空文件**。对策：① 取 URL 后尽快下载（别隔太久）② 校验失败时先看文件大小，<1KB 基本是 URL 过期 ③ 重新 `get_download_url` 换新 URL 再下（旧 URL 作废，重试同一 URL 没用）。
- **电影天堂剧集可能缺集（2026-08-04 心灵猎人）**：电影天堂版 8 集磁链缺 09/10 两集（那两集磁链在 PikPak 始终无种源），磁力熊整季种子 10 集齐全。**剧集优先用磁力熊整季种子**，单集散磁链有缺集风险。换源后记得清理旧版临时文件（`rm -rf /tmp/<旧目录>`）+ 停掉旧下载进程，避免占带宽。
- **磁力熊 cilixiong.org 剧集磁链源（2026-08-04 怪奇物语实战）**：`/drama/<id>.html` 页面列出整季多个压制版本（RARBG x265 小体积 / SHORTBREHD BluRay x264 高清大体积），`web_extract` 直接提取 `magnet:?xt=urn:btih:` 明文。**用户偏好选最大的高清版**（见上文版本偏好）。dytt8899 站内搜不到的美剧（如怪奇物语）优先查磁力熊。BT蚂蚁 btmayi.cc 是导航站（列其他磁力搜索器），搜索结果需 JS 渲染，不如磁力熊直接。
- **压制组自带字幕检查（2026-08-04 怪奇物语 SHORTBREHD）**：种子文件夹常含 `Subs/` 子目录（VobSub 格式 `.sub`+`.idx` 对，16 文件 = 8 集 × 2）。**先检查种子文件夹内部结构再决定要不要找外挂字幕**——`file_list` 列出文件夹，若含 Subs 子目录则自带字幕（.idx 头部有 `# VobSub index file` + `size: 1920x1080` 确认清晰度），无需再去字幕站。
- **字幕站验证码（2026-08-04 实测）**：subhd.tv / zimuku.org 都有**云锁验证码**（curl 返回"网站防火墙"页面，subhd 里埋伪内容诱饵"YYeTs字幕组..."实为验证码页）；yyets.com 直连超时。**不要死磕字幕站**——优先找压制组自带字幕（Subs 文件夹 / mkv 内封字幕流），或直接告知用户。用户提供字幕站：yyets.com、subhd.tv、zimuku.org（需代理，遇验证码需浏览器过滑块）。

## 参考

- 写会议发言稿 / 汇报讲演稿 / 大屏解说词（按屏或按时长控字数）用 `plan-writer` skill——与下载无关，但手法可复用：用户发来的方案 PDF / 配置表 / 现场照片是"一手素材源"，检索结果只配当背景
- `scripts/pikpak_webdav_chunks.py` — **WebDAV 分块并行拉回器**：列文件 → 比对本地 → HTTP Range 分段并行 → 逐段重试 → 拼装 → 字节校验。被账号级限流、rclone 反复中断且无续传时用它，杀掉重跑不重下已完成文件
- `references/colombiana-20260801.md` — 《致命黑兰》完整实战：磁链搜索路径、种子→btih 提取、站点可用性实测
- `references/madame-claude-20260801.md` — 《应召女王》第二次实战：多译名搜索、种子附件 id 定位、版本筛选
- `references/batch-4-movies-20260801.md` — 批量下载 4 部电影：多译名识别、CDN 全节点 503 恢复模式（等 10 分钟重取 URL）、广告文件过滤、批量 aria2 脚本
- `references/nysm3-nmsl-20260802.md` — 惊天魔盗团3 下载 + NMSL-011 换 2.6G 中字版：限速死局换版、jav_manager 处理番号、"中文字幕"标注不可靠、抽帧 OCR 字幕验证标准流程
- `references/beastie-girls-20260802.md` — 野兽女孩下载：假种子识别（时长验证）、换源、无字幕入库标注决策
- `scripts/btih_from_torrent.py` — 从 .torrent 提取 btih hash 的脚本
- `references/streaming-exclusive-bilibili.md` — 流媒体独家纪录片（DAZN 案例）无 BT 源时走 B站 + yt-dlp 的完整实战：无源判定、BV 探测、下载参数、画质现实、字幕模式
- `references/zh-movie-sites-direct-20260916.md` — 国内影视站**直连 vs 代理**探测结果、悠悠MP4→.torrent→磁链工作流、DreamHD 命名解读、碟中谍8 版本挑选与 PikPak 判定细节
- `scripts/torrent_to_magnet.py` — .torrent → btih → magnet（含 tracker 拼装 + 文件清单 + 外挂字幕文件检测），比 `btih_from_torrent.py` 多输出文件结构和字幕明细
- `scripts/seedhub_fetch.py` — **SeedHub 抓取器（内嵌中字首选源）**：搜索 / 列版本 / 解析 base64 磁链 / 自动挑 4K 国英多音轨+简繁中字最优版。`search` `versions` `magnet` `best` 四个子命令
- `scripts/pikpak_offline.py` — **PikPak 离线 + 递归完成判定 + 条目清单**：`<magnet> --expect 25.84` 提交并盯进度，`--peek <关键词>` 只看已有条目和内部文件（含广告文件标记）。递归两层统计真实字节，避开「顶层 size=0 恒判已完成」的坑。
- `references/seedhub-scraping.md` — SeedHub 站点结构详解、版本命名解读、`seed_id` vs `pan_id` 判据、变形金刚全系列实战数据（含各片 movie_id 与已解析磁链）
- `references/web-hls-site-download.md` — 只有网页播放、无磁链无 yt-dlp 的站：找 m3u8、判会员墙（402）、curl 取片 + openssl 解密 + 拼接转封装的完整流程
- `scripts/hls_aes_download.py` — HLS(m3u8) 取片下载器：自动处理 AES-128 / 明片、相对地址、分片校验、转 mp4 + ffprobe 校验
- `scripts/mikan_episode_map.py` — **番剧集号覆盖分析器**：`mikan_episode_map.py <关键词>` 走代理抓蜜柑站内搜索，输出每集最佳画质、连续段、缺口、按百集分段的画质分布。回答「能不能从第一集开始」「能连续看的起点」用它，别用命中数下结论
