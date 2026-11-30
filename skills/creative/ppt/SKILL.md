---
name: ppt
description: Use when 做/改中文PPT：选模板→路由场景→出原生可编辑 .pptx。
version: 1.1.0
author: Emma
created_by: agent
license: MIT
tags: [PPT, 幻灯片, 演示文稿, pptx, 美化, 重绘, 排版, 模板]
trigger: 当用户说“做PPT”“改PPT”“美化PPT”“重新排版”“用这个模板生成PPT”“单页设计”“出几页PPT”“把文档做成PPT”“做个演示文稿”时加载
metadata:
  hermes:
    tags: [PPT, 幻灯片, 演示文稿, pptx, 美化, 重绘, 排版, 模板]
    category: creative
---

# PPT（唯一入口）

做、改、美化中文 PPT 全部走本 skill。引擎是 **ppt-master**，仓库在
`/opt/data/ppt-master-repo/ppt-master-main/`（引擎完整工作流：`skills/ppt-master/SKILL.md`，719 行，需要细节时再读）。

> 🚨 **动手前先看这里的迭代纪律**：SVG 是单项最大开销。**先出文字版式稿**（分区/色块/配色/层级三五行）让用户点头再写 SVG；换设计方向前先确认，不要直接开工整份重写。预览图渲 1280–1400px 即可，别用 1600/1920；**不要每版都跑 vision**，小改动先用几何断言自验（越界/字宽折算/色板正则），只在交付前看一次图。改坐标、字号、颜色一律**字符串替换**，不整份重写。

## When to Use

- 「做PPT／出几页PPT／把这份文档做成PPT」——从材料生成
- 发来 `.pptx` 模板 ＋ 材料，说「用这个模板生成／填回去」——套模板生成
- 发来 `.pptx` 说「美化／重新排版／内容不动／不够好看」——beautify
- 成品要加备注、配音、自动播放、切换——native-enhance
- 只有主题没材料——先 topic-research

不适用：纯网页/HTML 的「幻灯片风格」页面（走 `baoyu-design` / `ui-prototype`）。

---

## 一、先选模板（不要默认用某个）

**先读模板库清单：`/opt/data/ppt-templates/` 目录下的 `REGISTRY.md`，把可选模板列给用户挑。**

- **自有模板**：`数智公司`（联通红＋微软雅黑，公司汇报默认候选）——规范见 `数智公司/TEMPLATE.md`
- **ppt-master 自带布局**：`government_blue`／`government_red`（政务）、`ai_ops`、`academic_defense`、`medical_university`、`psychology_attachment`、`pixel_retro`
- **品牌预设**：`中国电建`、`中汽研`、`anthropic`、`google`
- 用户没指定且是内部汇报 → 推荐 `数智公司`，但要问一句确认

新增自有模板：.pptx 放进 `/opt/data/ppt-templates/<ID>/` → 跑 `pptx_intake.py` → 写 `TEMPLATE.md` → REGISTRY 加一行。

---

## 二、按场景路由（确定性规则，不要问用户选哪个）

| 用户给了什么 | 管线 | 契约 |
|---|---|---|
| 源材料（PDF/DOCX/MD/URL）＋ 要 pptx | **A 主流程** | 逐页手写 SVG → 导出原生 DrawingML |
| raw `.pptx` 模板 ＋ 新材料 | **B 套模板** | 基于母版生成，或 `template-fill` 克隆源页改字；**不走 SVG** |
| 已有 `.pptx` ＋「美化／重排／内容别动」 | **C beautify** | 严格 1:1：页数、页序、**逐字冻结**，只重做版式 |
| 成品加备注/配音/自动播放/切换 | **D native-enhance** | 不动内容与版式 |
| 只有主题无材料 | `topic-research` → 再进 A | |
| 要改页数/合并/拆分/换故事线 | **A 主流程** | 动了页数就绝不是 beautify |

**唯一该反问的情形**：用户只说「把这份 PPT 做得专业点」。问一句：「保留原页数页序和每页文字，还是当素材重新组织成新故事？」保留→C，重构→A。

---

## 三、管线 A：从材料生成（主流程）

**A1 取内容** — 非 Markdown 先转：
```bash
S=/opt/data/ppt-master-repo/ppt-master-main/skills/ppt-master/scripts
python3 $S/source_to_md/pdf_to_md.py  <file>    # PDF
python3 $S/source_to_md/doc_to_md.py  <file>    # DOCX/EPUB/HTML/RST
python3 $S/source_to_md/excel_to_md.py <file>   # XLSX
python3 $S/source_to_md/ppt_to_md.py  <file>    # PPTX
python3 $S/source_to_md/web_to_md.py  <URL>     # 网页（需 curl_cffi）
```
只有主题没材料 → 先跑 `workflows/topic-research.md`。

**A2 大纲（用户审核点，不可跳）** —
```bash
cd /opt/data/humanize-ppt && python3 humanize_ppt_v2.py \
  --source <source.md> --out <outdir> --title "<标题>" \
  --renderer ppt-master --lang zh --preview-outline
```
把每页标题和要点完整呈现给用户，**等确认**后再渲染。用户提意见就改 source.md 重跑。

**A3 建工程 + 导源** —
```bash
python3 $S/project_manager.py init <name> --format ppt169
python3 $S/project_manager.py import-sources <proj> <files> --move
```

**A4 设计规范（八项确认，等用户点头）** — 画幅／页数／受众／风格／配色／图标／字体／图片方案。

**A5 逐页手写 SVG** → `<proj>/svg_output/slide_NN.svg`
> 🚨 SVG 必须主智能体手写，**禁止脚本批量生成**（会丢跨页一致性）。每页前重读 `spec_lock.md`。图片信息只从 `analyze_images.py` 输出取，不直接 open 图片。

**A6 质检 → 后处理 → 导出** —
```bash
python3 $S/svg_quality_checker.py <proj>
python3 $S/total_md_split.py     <proj>     # 演讲备注（有的话）
python3 $S/finalize_svg.py       <proj>     # 图标内嵌/圆角转路径
python3 $S/svg_to_pptx.py        <proj>     # 输出 exports/<name>_<ts>.pptx
```

**A7 导出后处理与校验（必做，不能省）** — `svg_to_pptx` 的产物有两处必须修，直接交付会踩：

```bash
python3 /opt/data/skills/creative/ppt/scripts/pptx_postfix.py \
    "<导出.pptx>" --font "Microsoft YaHei" --logo <品牌logo.png> \
    --palette E60012 A0000C F04A55 FBD5D8 FDF3F4 1A1A1A 595959 FFFFFF
```

它一次做完三件事，也可以 `--verify-only` 只校验：

| 要做 | 为什么 |
|---|---|
| **统一 latin/ea/cs 字体** | `svg_to_pptx` 把每个 run 的 latin 写成 **`Segoe UI`**。中文有 eastAsia 兑着看不出来，但数字/英文/页码会挂到 Segoe UI 上，**macOS 无此字体 → 掉字回退** |
| **补回品牌 logo** | SVG 管线不走母版，logo/装饰线/页码不在成品里，须 `add_picture` 补并提到 `spTree` 顶层 |
| **递归校验文本** | 导出会把相关形状压成 **GROUP**，只迭代 `slide.shapes` 顶层查不到组内文字，会误判成“文字丢了” |

交付前把全文打印出来逐一比对源文档，内容完整性用计数断言，不要凭印象说“都在”。

最省事的计数断言：递归遍历（含 GROUP）统计**汉字总数**，改前改后必须完全相等；再对段落做差集看有没有整段消失。

```python
import re
from pptx import Presentation

def han_count(path):
    prs = Presentation(path)
    n = 0
    def walk(shapes):
        nonlocal n
        for sh in shapes:
            if sh.shape_type == 6:        # GROUP 必须递归，否则组内文字不算
                walk(sh.shapes); continue
            try:
                n += len(re.findall(r'[\u4e00-\u9fff]', sh.text or ''))
            except Exception:
                pass
    for s in prs.slides:
        walk(s.shapes)
    return n

assert han_count(src) == han_count(out), '内容有出入'
```

汉字数相等但段落差集非空，通常只是把一段拆成了多段（标题拆层级、单元格按「标签：」拆成两个 run），
**不是丢内容**；以字数为准放行，不要为此把改好的版式推翻。

---

## 四、管线 B：套模板生成

| 情况 | 做法 |
|---|---|
| 模板**有正文占位符** | `workflows/template-fill-pptx.md`：克隆选中源页，OOXML 里直接改文字/表/图 |
| 模板**只有标题槽**（如数智公司） | 用 python-pptx 基于母版 `add_slide(layout)` 拿到品牌元素（红线条/logo/页码），正文自行排布形状 |
| 想要 SVG 自由设计 | `workflows/create-template.md` 先生成可复用模板包，再进 A |

先跑 intake 看清槽位再决定，**不要凭感觉**：
```bash
python3 $S/pptx_intake.py <tpl.pptx> -o <proj>/analysis
# → <stem>.identity.json（配色/字体/字号/实测用量）
# → <stem>.slide_library.json（每页 slots + 坐标）
# → source_profile.json
```

---

## 五、管线 C：美化现有 PPT（beautify）

### 🚨 「美化」的验收标准：配色字号是底层，版式才是主体

**调配色、统一字号是「修 bug」，不是「美化」。** 只交这一层会被直接打回——
用户的原话是「不光是调整配色和字号，还要对现在所有内容的**样式和内容**进行美化」。

三层，缺一不可：

| 层 | 做什么 | 证据从哪来 |
|---|---|---|
| ① 一致性 | 统一近似色阶、字号下限、字体 | 颜色普查 / 字号统计 |
| ② **版式结构** | **换布局**：等权分栏→主次行、窄栏→横向行、文字墙→分层 | 几何导出（框宽/框高/字号） |
| ③ 内容表达 | 引号里的提法加粗标红、长句拆小标签、关键数字提为锚点 | 正文文本自身 |

**②层才是用户想要的「美化」**。①③只做，交付必被否；②做了没做③，读起来仍费劲。

### 样张纪律：先 1–2 页，不要一上来全量

方向错了改十几页就是白干。**默认先做 1–2 页样张确认，再铺开**；
用户主动划定范围（「先改某两页，其他先不动」）时，严格只动那两页。

- **未点名的页逐字冻结**，并用**逐页汉字数**比对证明（`han_count` 按页返回列表，逐页 diff），
  不要只说「其他没动」。
- **样张被否就回退到原版**，不要辩解，也不要把半成品和原版混在一起交付。
- **换配色会牵连共用同一版式的其他页**（如多张章节过渡页）。样张只改一页时，
  必须主动告知用户「其余几张会显得不一致，方向定了要一起改」，不要等他翻页才发现。
  **目录页与章节过渡页默认不重做版式**——它们是全篇共用的导航结构，改一页就得拉齐四五页，
  收益远小于翻页不一致的代价。用户没点名就不要动。
- **铺开时每页手法必须不同，风格必须统一**。用户的验收口径是「按这个思路改，但不要所有页都改成一样的，
  要注意审美疲劳，风格要统一」。同一套设计语言（标题字号配色、浅色分区块、红色只做小面积强调）必须跨页一致，
  但**并列结构的版式不能套模板复制**：同样是「五个并列项」，一页做横向行列表，下一页就做 2+3 不等宽卡片；
  表格页走克制表式、时间页走甘特、收尾页极简。翻页时的节奏感比单页精致度更影响整体观感。
- **不等宽卡片布局要把字数最多的那块放进宽卡**。窄卡一行只有约 22 字（3.90in 宽 / 11pt），
  100 字就要 5–6 行，指标条一定会压住正文；宽卡一行 36 字，同样内容只要 3 行。
  先按字数分配卡片宽度，再算框高，不要先定版式再删内容。

### 交付：改好一页就发一页，文件用页名

逐页迭代时**不要每次回传整份 pptx**。用户的要求是「改好那页就发那页，以那页为命名」——
发 `建设范围总览-YYYYMMDD.pptx` 这样的单页文件，顺带一张同名 PNG 方便在微信里直接看；
整份成品等全部页确认后再合。文件名里不要带 v1/v2/最终版这类版本词。

抽单页两步都要做，漏一步就留悬挂引用：

```python
prs = Presentation(full)
lst = prs.slides._sldIdLst
for i, sid in enumerate(list(lst)):
    if i != KEEP:                      # KEEP 是 0 基页序
        prs.part.drop_rel(sid.rId)     # 先断关系
        lst.remove(sid)                # 再摘节点
prs.save(out)
```

🚨 **删 `PICTURE` 形状时也要 `drop_rel` 它的 blip 关系**，否则图片部件仍然可达、照样被打包。
实测清掉一张 4.17MB 的底图后单页文件仍有 6.51MB，补上这一步才降到 2.43MB：

```python
blip = sh._element.find('.//' + qn('a:blip'))
if blip is not None:
    slide.part.drop_rel(blip.get(qn('r:embed')))
sh._element.getparent().remove(sh._element)
```

### 用户给参考图重做：图是**样式**依据，不是**文字**依据

用户发一张同页的参考设计图，说「按图片样式把之前那页重新调整」时，把两件事分开：

1. **只取样式**：层级标签形态（横条还是整层竖向长条、图标与文字横排还是竖排）、卡片圆角半径与边框粗细、
   栅格列数、红色出现的位置和面积、有没有编号、**各层图标与组名前徽标的形状和底色、小标签是浅底还是白底带边、
   品牌 logo 的位置与尺寸**。逐项落成设计说明再动手，不要连文字一起照搬。
   用户说「连图标也照着改」时，这些细节层就是验收项，不能只对版式骨架。
2. **文字一律回到原始 pptx / 原页图核对**。参考图往往是别人重排过的版本，转写会掉字：
   同一页实测，参考图把「一人一档与一企一档**三**推进」写成「推进」、把「**地灾**各类场景支撑」
   写成「各类场景支撑」、把「**体例**编号评审发布」写成「体制」、把「标准先行卡口管理」写成「标准执行把关」。
3. **但原图也会错**。同一轮里原图写的是「三**环**交付」，参考图的「三**环境**交付」才是对的。
   这是**双向核对**，不是无条件以某一边为准。
4. 核对手段：把原页图按区域切成 2–4 块**放大后**再让它逐字照抄指定那几句。整图缩略时小字必读错，
   一次性整图转写不能当定论（图片页没有文字层，grep 也无从下手）。
5. 差异**列成清单交用户裁决**，不要静默采用任何一边。

严格 1:1 的部分：**文字逐字冻结**（不加/删/改/调序），只重做版式/层级/留白。
用户明确允许「适当缩减内容」时才可以删字，且意思不能变、字数变化要在交付时报数。
流程见 `workflows/beautify-pptx.md`（258 行）。要点：

```bash
python3 $S/beautify_identity.py <source.pptx>        # 读 canvas.aspect 定 format
python3 $S/project_manager.py init <name> --format ppt169
python3 $S/project_manager.py import-sources <proj> <source.pptx> --move
# 取冻结文本：sources/<stem>.md（import-sources 已跑 ppt_to_md，不要重复跑）
# 身份：analysis/<stem>.identity.json
# 图表数据：analysis/<stem>.slide_library.json
python3 $S/beautify_inventory.py <proj>/analysis/<stem>.slide_library.json \
    --images <proj>/images/image_manifest.json -o <proj>/analysis/beautify_inventory.json
# → 然后 A5~A6（手写 SVG → 导出）
```

图表/表格**按数据重画**，不要把原图原样搬进去；数据值冻结。

### 选实现方式：先数一遍形状，再决定走不走 SVG

管线 C 的标准路径是手写 SVG，但**原稿密度高时这条路不划算**：

| 原稿特征 | 走法 |
|---|---|
| 页数少、以文字／简单图表为主 | C 标准流程：手写 SVG → 导出 |
| **含大量架构图**（单页 90–200 个形状）或若干整页截图 | **原地改（python-pptx）＋ 只重做文字重灾区页** |

阈值：**任一页形状数 > 80，或存在整页截图页，就不要全量重画**——
把 100+ 形状的架构图重画成 SVG 等于重做一遍，且极易丢要素；原地改只动配色/字号/个别页版式，内容零风险。

> 但注意这是**止血不是终局**：整页截图/位图页用户随时会要求「转成可编辑的PPT」。
> 那时就是整页重建（数据驱动建模 + 完整性断言），配方见 `references/pptx-tables-and-images.md` 第四节。
> 交重配色版时就该预告这一步，不要等他再提一轮。

原地改的三个手法：

1. **批量改色**——依据「六、勘察」的颜色普查结果，直接改 `sh.fill.fore_color.rgb` / `r.font.color.rgb`，
   比重新排一遍版省得多，且完全不会动内容。
2. **只重排文字重灾区**（长句风险表、等权卡片墙），其余页保持结构。
3. **新增的隔行底色/分隔线必须 `send_to_back`**：`slide.shapes.add_shape()` 一律追加到 `spTree` 末尾
   （即最顶层），不把底层元素插到 `spTree` 索引 2 就会把文字盖住。

交付时**明确告诉用户哪几页改了、哪些页没动**，不要让“美化了一整份”变成默认共识。

---

## 六、🚨 美化好不好看，先看问题在哪

“不够好看”的常见病根不在配色，而在**结构**：

| 病 | 改法 |
|---|---|
| 十个等权卡片排成两行 | 建立**视觉重心**：让一块区域塔当锚点（深色区/大字号） |
| 全文灰字堆叠 | 把关键数字抬成**红色/大字号锚点** |
| 全靠卡片方框分隔 | 改用**对齐、留白、发丝线**分隔，轻盈得多 |
| 上下两段版式雷同 | 差异化：一段横向列（无框）、一段纵向行（浅底条） |
| 各区块边缘参差 | 发丝线端点、区块右边线**全部对齐到同一基准** |
| 标题重复/语义叠床架屋 | 左栏主标题就别再写一次右栏小节名 |
| 用随文「｜」串起两段信息 | 分隔符会随字长左右漂移，竖向看是锯齿。改**固定两栏**：左栏宽固定、分隔线 x 统一、右栏起点 x 统一 |
| 侧栏内容上密下空 | 别把末块硬压到底：要么把末块上提让留白均分，要么放大装饰元素锚住底部 |
| 五行条里用随文「｜」串左右两段 | 分隔符随字长漂移成锯齿。改**固定两栏**：左栏宽固定、分隔线 x 统一、右栏起点 x 统一 |

### 色块与配色（用户硬偏好，每次都适用）

- **可以用大色块，但绝不能用大面积高饱和红。** 整栏铺满联通红 `#E60012` 会刺眼，会被明确要求拆掉。
- **深色竖栏不是通用解**。左侧深色锚柱（石墨黑灰那类）是互联网后台/App 的观感，国企与政务汇报里会被判「有点互联网风格，我们是国企，要以稳重传统为主」。分量靠**浅色分区块 ＋ 明确层级**撑，不靠把一整条竖栏刷深。
- **标题区不要色块**。白底黑字大标题（21–22px 粗体、左对齐）＋ 通栏细红线（1.5–2px）＋ 右上角品牌 logo，就是标准解。红色大色块标题带（红头式）同样会被要求拆掉。
- 分区色块用极浅红 `#FDF3F4` 打底，配 `#E60012` 顶部细条或左侧 3.5px 窄条；某一段的标签可以用一小块实心红（约 78×26px、白字居中）——**小块实心可以，大面积铺红不行**。
- **红色降级为强调**：只出现在编号、名称下短横、关键数字、发丝线、页码、极窄边条。
- 反过来，全白＋细线也别走极端——会被评价「太素雅」。但「太素雅」的解法是**加浅色分区块，不是加回深色锚柱或红头带**（这两条路都被明确否过）。正确做法：全白底 ＋ 3–5 处 `#FDF3F4` 浅色分区块（列底/行底/通栏带），红色只做细顶条与窄边条，靠**分区块的数量与节奏**撑分量，整页不出现大面积深色或高饱和红。
- 深色底上的辅助小字透明度**不低于 0.74**（标题/正文 0.85+）。低于这个值投影时会糊成一片，浅色底上看不出来。
- 交付前跑色板断言：正则扫 `srgbClr val=` 逐个比对允许色板，多一个冷色就说明某处漏改。

### 图标：用原生形状拼，不贴图，也不伪造品牌标识

- **图标一律用 auto shape 组合**，保持整页可编辑（`PICTURE` 数为 0 是可交付指标）：
  人形 = `OVAL`（头）+ `ROUND_2_SAME_RECTANGLE`（肩，宽度收到约 0.72 倍才像人，铺满整宽会变成「卡片加圆点」）；
  剪贴板 = `ROUNDED_RECTANGLE`（板）+ 顶部小块（夹扣）；齿轮 = `GEAR_6`；云 = `CLOUD`。
- 红底标签里的图标用**白色线描**：`fill.background()` ＋ `line.color.rgb = WHITE`、约 1pt。
- 组名前的小徽标用「极浅红圆底 ＋ 红色图形」，直径约 0.26in（≈ 参考图 40px/2048 宽）。
  **0.26in 里塞多个人形是数不出人数的**——三个头加三个肩必然糊成一片。靠中间人略大略低、两侧略小略高
  表达「一群人」即可；要数得出人数得放大到 0.35in 以上，那时会压住组名。不要为了让 vision 认可反复调它。
- 品牌 logo 不能拿几何形状伪造（见九.16），从参考图**按像素边界抠**：先按 y 上限切掉贯穿整页的装饰横线，
  再逐列统计非白像素密度，**两端密度归零处即边界**；抠出的 PNG 直接 `add_picture` 放右上角。
- 一处三层级的图标体系（层级标签白线描／组名红徽标／标签文字）比堆装饰更能立住专业感，
  但风格要统一：线描就全线描，实心就全实心，不要一半一半。

### 动手前勘察：三个统计定位真问题，别凭观感

拿到一份陌生 pptx（尤其客户发来的初版），**先跑统计再动任何东西**。观感会骗人，统计不会。

**① 颜色普查** —— 统计全文档 `srgbClr` 频次，暴露「同一套版式用了好几种色」这类真实不一致：

```python
import zipfile, re
from collections import Counter
z = zipfile.ZipFile(PPTX)
x = b''.join(z.read(n) for n in z.namelist()
             if n.startswith('ppt/slides/slide') and n.endswith('.xml')).decode('utf-8', 'ignore')
for c, n in Counter(re.findall(r'srgbClr val="([0-9A-Fa-f]{6})"', x)).most_common(15):
    print(f'#{c.upper()}  {n} 次')
```

判据：主色只应有一两档。出现 `B84A42 / A61C1C / C1443C / DB8A8C` 这种**同一色系的一串近似值**，
几乎一定是逐页手调出来的，不是设计意图——统一成一个值就是最省力的「美化」。
顺带看一眼 `ppt/theme/theme1.xml` 的 `accent1..6`，和实际用量对不上说明根本没人在按主题用色。
同一套版式在不同页用不同强调色（编号一页红一页金）也是这个路子，翻页看不出来，普查一跑就现原形。

**② 几何导出** —— 逐形状打印 左/上/宽/高（英寸）＋字号＋字色＋填充色。这是硬事实，
所有改动依据都从这张表来，不从渲染图来。

**③ 渲染预览** —— `scripts/pptx_preview.py`，看密度、文字墙、留白。

优先级：先修能算出证据的（配色不一致、字号过小、溢出）。**但这是诊断顺序，不是交付范围**——
只交这一层就是「没美化」，②层版式重做才是主体，见「五」开头的验收标准。

具体版式参数（画幅、栅格、四种版式的实测坐标与采纳结论）见 `references/cn-slide-layouts.md`。

---

## 七、🚨 先看到成品再交付

两条预览通道，按输入是 SVG 还是 pptx 选：

| 输入 | 通道 | 用什么 |
|---|---|---|
| 自己手写的 SVG | cairosvg | 下方代码 |
| **已有 `.pptx`（beautify / 套模板 / 审阅客户文件）** | `scripts/pptx_preview.py` | 见下 |

`scripts/pptx_preview.py` 用 PIL 按形状几何直接画近似预览，**不依赖 soffice/libreoffice**，
所以「拿到一份 pptx 但看不见它长什么样」不再是不能动手的理由：

```bash
/opt/data/.venv/bin/python3 <skill_dir>/scripts/pptx_preview.py in.pptx outdir \
    --width 1500 [--slides 1,3,19]
```

它刻意不做的事——**判断版式前必须知道，否则会把渲染器缺陷当成设计缺陷去改**：

- **不处理 `vertical_anchor`**：文字一律从框顶往下画，居中/底对齐的框看上去都像顶对齐。
  曾据此判「目录页编号与条目没对齐」，实测两列中心都在 1.90in，根本是齐的。
  因此**不要靠 `vertical_anchor=MIDDLE` 做居中**：要么顶对齐＋显式内边距，要么把容器高度收到刚好容下内容
  （按内容估高，再让整个容器相对邻接元素居中），两种渲染器结果才一致。
  容器比内容高出一截时，那截空白在预览里会看成「下半部空着」，去量像素就能分辨真假。
- 宽或高为 0 的连接线/发丝线不画（加了隔行底线也看不到）。
- **自动图形只做粗略近似**：`OVAL` 画成椭圆、`ROUND*_RECTANGLE` 画成小圆角矩形（圆角值不读 `adj`，
  圆角真实大小看不出来）；而 `GEAR_6`、`CLOUD` 之类一律画成椭圆。用原生图形拼出来的图标（齿轮、云、剪贴板）
  在预览里看不到真实形状，据此判「图标画错了」会白改——要确认就解压 `slideN.xml` 核 `prst=`，
  并在交付时明确请用户到 PowerPoint 里看一眼。
- **不认 `vert="eaVert"`**：竖排文字被画成横排折行，窄框里三个字折成三行，看上去也像竖排，容易误判成「竖排生效了」。
- 粗体要有系统级 Bold 字重文件才画得出；只有 Regular 时会显示「没加粗」，是假象。
- 不处理阴影、渐变、`normAutofit` 自动缩放、艺术字。
- **表格已支持**逐行行高、逐列列宽、单元格填充与边框。旧版按总高均分且只画文字，
  会把特意加高的拥挤行画成和邻行一样高、表头浅底和隔行底纹全看不见——据此判「表头没层级、行还是挤」
  会白改一轮。**任何「表格样式没生效」的结论，先解压 `slideN.xml` 核 `a:tcPr`／`a:tr h=`，再动设计。**
- **`PICTURE` 是 WMF/EMF 等矢量格式时渲不出来**，只画灰框。

### 矢量图（WMF/EMF）页：内部改不了，先读出它画了什么

`sh.image.ext` 为 `wmf`/`emf` 时**字体配色无法编辑，只能整张替换**。判断它到底画了什么不必装转换器——
直接扫 blob 里的文字标签（GBK 与 UTF-16LE 两路都扫，两路副本往往都有；按字节位置排序即绘制顺序）：

```python
import re
blob = pic.image.blob
strings = set()
for m in re.finditer(rb'(?:[\xb0-\xf7][\xa1-\xfe]){2,}', blob):      # GBK
    strings.add(m.group().decode('gbk', 'ignore'))
for m in re.finditer(rb'(?:[\x00-\xff][\x4e-\x9f]){2,}', blob):      # UTF-16LE
    strings.add(m.group().decode('utf-16-le', 'ignore'))
```

拿到全量标签就能判断这张图的信息层级，进而决定「原样保留」还是「按数据重画成原生形状」。
重画时**数据来源若比原图粗**（原图是 60 行任务级甘特，重画只有 11 个模块），
必须在交付时说明丢了什么，并给出保留细节的路子（请用户把该图另存为 PNG 发回来再照着做）。
**不要静默降级**，也不要拿一张内容更少的图冒充「美化」。
具体配方见 `references/pptx-tables-and-images.md`。

SVG 通道的渲染代码：

```python
import pathlib, cairosvg
src = pathlib.Path('svg_output/slide_01.svg').read_text(encoding='utf-8')
# Linux 上没有微软雅黑，预览时换成 Noto Sans SC（交付的 SVG 仍留微软雅黑）
prev = src.replace('font-family="微软雅黑"', 'font-family="Noto Sans SC"')
pathlib.Path('/tmp/_prev.svg').write_text(prev, encoding='utf-8')
cairosvg.svg2png(url='/tmp/_prev.svg', write_to='preview.png',
                 output_width=1600, output_height=900)
```
随后 `vision_analyze(preview.png)` 严格挑毛病（溢出/重叠/对齐/层级/拥挤），改完重渲。
**交付前至少看一遍图**，不要盲交。

🚨 **但 vision 只能信它看见的结构，不能信它读出的文字**。它会凭空“发现”错别字（把「一件事」读成「一事件」）。任何“某处文字有误／建议改写”的结论，**先在源文件里 grep 核实**再动；对不上就是它读错了，不要改。

🚨 **用自制渲染器时，vision 报的「没对齐／间距不均」更可疑**——它看的是有缺陷的图，不是你写的坐标。
每条对齐结论先用坐标算一遍：两个元素中心 y 相等就是对齐的，不要凭图改。同理它说「某处有个奇怪的逗号／字重叠」时，
先确认那是渲染器折行造成的，不要真的去动原文。

🚨 **定量结论一律自己从渲染 PNG 的像素量，不要问 vision。** 填充率、是否溢出、有没有「白字压浅底」这类问题，
vision 在同一份文件上先后报过「表格根本没渲染出来」「表头底色看不见」「文字只填了 50%」「下半截空着」，
实测依次是「渲染了、但旧预览器不画单元格填充」「填充在 `slideN.xml` 里完全正常」「74%」「底部空 18%」——
定性判断（拥挤、主次、是否刺眼）可信，定量判断不可信。量法：取元素在 pptx 里的真实 rect，
换算成像素后统计该区域内的深色行范围 / 特定色像素数，得到占比与上下留白。

---

## 八、中文硬规范

**中文字体必须写 eastAsia**，`run.font.name` 只写 latin，中文在 PowerPoint 里静默回退宋体：

```python
from pptx.oxml.ns import qn
def cnfont(run, name='微软雅黑'):
    run.font.name = name                 # a:latin
    rPr = run._r.get_or_add_rPr()         # ⚠️ 是 ._r，不是 ._element
    for tag in ('a:ea', 'a:cs'):          # 顺序 latin → ea → cs
        el = rPr.find(qn(tag))
        if el is None:
            el = rPr.makeelement(qn(tag), {}); rPr.append(el)
        el.set('typeface', name)
```
验：`len(re.findall(r'<a:r>', x)) == len(re.findall(r'<a:ea typeface=', x))`。
SVG 里用 `font-family="微软雅黑"`，导出后 PowerPoint 正确显示。

**无渲染器时的几何断言**（python-pptx 路线用）：
1. 越界：所有形状在画幅内
2. 文字容量：中文按「字宽 ≈ 字号」，`每行字数 = 框宽/(字号/72)`，行高 `字号×1.30`，累计高 ≤ 框高
3. 图片形状数：要可编辑时断言 `PICTURE` 数为 0，并查 `slide1.xml.rels` 无图片引用
4. 颜色断言：正则扫 `srgbClr val=` 比对允许色板

---

## 九、陷阱（都踩过）

1. **`sl.shapes.title` 可能返回 `None`**。占位符类型是 `BODY` 而非 `TITLE` 时静默拿不到，**标题会丢且不报错**。必须 `list(sl.placeholders)` 迭代取。`sl.placeholders[0]` 是按 `idx==0` 查，会 `KeyError`。
2. **删模板原有页要连 rel 一起删**：`prs.part.drop_rel(sid.rId)` 再 `lst.remove(sid)`；只删后者留悬挂引用。
3. **母版元素不在 `slide.shapes` 里**：红线条/logo/页码来自 layout/master，`slide` 上图片形状为 0 是正常的，别误判成丢了品牌元素。
4. **cairosvg 缺失会静默降级**：优先 cairosvg → 退 svglib → 都无则 `PNG_RENDERER=None`，带图页面渲染失败。装 `cairosvg` 后验 `pptx_media.PNG_RENDERER == 'cairosvg'`。
5. **SVG 文本不自动换行**，必须手写 `<tspan dy>` 分行，并按字宽算好每行长度。
6. **一页塞 800+ 字偏满**，宁可给余量或建议拆页，别硬挤。
7. **模型**：硅基流动已 402 欠费，**不要用 DeepSeek-V4-Pro**。用 DeepSeek 官方 `deepseek-chat`（备百炼 `qwen-plus`），大纲需 `max_tokens ≥ 8000` 且校验 content 非空、`finish_reason != length`。
8. **`svg_to_pptx` 产物字体是 `Segoe UI`**：不修的话中文看着正常、数字英文在 Mac 上掉字。见 A7。
9. **组内文字查不到**：导出的 GROUP 里的文本用 `slide.shapes` 顶层迭代拿不到，校验一律递归展开（`scripts/pptx_postfix.py` 的 `walk()`）。
10. **`cp`/`open` 到 `/opt/data/OutPut Box` 必须加引号**：目录名带空格，不加会报 `No such file or directory`，且报错点在 `cp` 而非后续 python，容易被当成路径不存在。
11. **`write_file` 拒绍覆盖已存在的 SVG**：迭代改稿时写新文件名再 `mv` 覆盖，不要试图原地重写。
12. **文本框标称高度 ≠ 文字实际占位；溢出文字下方的空间不是留白**。中文按「字宽≈字号」折算，
    14pt 在 2.09in 宽下每行仅 10 字，100 字就要 2.53in。见过卡片正文框只标 1.53in 而卡片高 4.00in——
    那 1.2in 「空档」不是留白，是文字已经流进去了。**把正文下移去「居中」会让底边顶出卡片**。
    正确做法：先算 `行数 = ceil(字数 / int(框宽/(字号/72)))`、`需要高 = 行数 × 字号 × 1.30 / 72`；
    超了就只调框高（视觉零变化），或对超容的那一块单独降半号字。
13. **多行标题同字号必溢出**。封面三行都是 38pt、最长一行 24 字时，按每字 38/72 in 需 12.7in，
    而文本框只有 11.23in。**拆层级前先算宽度**：主/副/说明按 46/30/18 这类单调递减字号拆开，
    既解决溢出又建立了层级。字号顺序要和阅读顺序一致——把小的括号说明夹在中间会让人读出错误的层级。
14. **`add_connector` 加的细线在自制渲染器里画不出来**（宽或高为 0），不要因为「预览里没看到」就以为没加上；
    要确认就解压 `slideN.xml` 数 `<p:cxnSp>`。
15. **渲染器里看到「只有第一个元素画出来了」，先怀疑循环内有异常被外层 `except` 吞掉**。
    实测症状：表格只出一个单元格——根因是边框色以裸十六进制串 `'C00000'` 传给 `PIL.ImageDraw.line(fill=)`，
    PIL 不认（它要 `#RRGGBB` 或 RGB 元组）直接抛错，而 `draw_shape` 外层 `try/except: pass` 把它吞了，
    循环第一轮后就静默中断。**写渲染器/批处理时，宽 `except` 里至少 `print` 一次异常**，否则会被
    「只画了一部分」的假象引去改根本不存在的设计问题。
16. **重建封面/章节页时不要用几何形状顶替品牌图形**。公司 logo（中国结、院徽、企业标识）是 `PICTURE`，
    用同心圆、方环之类的近似形状替代＝伪造品牌标识，交付必被否。
    正确做法：清页时 `if sh.shape_type == MSO_SHAPE_TYPE.PICTURE: continue`，**只重建文字层级**；
    满版底色（`AUTO_SHAPE` 且宽度≈画幅）也保留。
17. **原生表格的显式填充会被内置 table style 覆盖**。`cell.fill.solid()` 设了也看不出来，
    必须先关掉样式强调：`tblPr.set('firstRow','0'); tblPr.set('bandRow','0')`。
    单元格边框要写进 `a:tcPr` 的 `a:lnL/lnR/lnT/lnB`，**顺序在填充元素之前**；不画的边给 `a:noFill` 且 `w=0`。
18. **原文数据自相矛盾时不要擅自修正**。出现过「开始 2027.12.07 / 最晚完成 2027.3.31」这种结束早于开始的行。
    做法：**表格保持原文一字不动**，页脚加一行注说明疑点请用户确认；需要画图时图里用推断值，
    图注同样标明「原文如此，本图按 X 绘制，待确认」。改与不改都要用户点头，不能替他决定。
19. **竖排文字要用 `vert="eaVert"`，不要靠窄框折行冒充**。左侧竖向长条里的层级名，
    `tf._txBody.find(qn('a:bodyPr')).set('vert','eaVert')` ＋ `word_wrap=False` ＋ `vertical_anchor=MIDDLE`。
    窄框放三个字会折成三行，看着也像竖排，但字距行距都不对，投影一眼能看出是折行。
20. **多列卡片矩阵的「居中加宽」要相对栅格中心校验**。k 列栅格的真实跨度是
    `gx → gx + k×gw + (k−1)×gap`（不含容器内边距），末行不足 k 张时那两张卡的左右余量必须相对**这个中心**相等。
    按内容区或容器算都会差半个 gap，肉眼看不出来但居中就是歪的。
    验收方式：把左右余量算成一对数字打出来，相等才算过，不要问 vision（它会把正确居中报成「右侧留白偏大」）。
21. **卡片条目的悬挂缩进要显式写，不会自动生效**。折行后回到项目符号下面，读起来像另一条。
    `pPr.set('marL','109728')`（0.12in）＋ `pPr.set('indent','-109728')`，两值绝对值相等才是悬挂缩进。
    条目符号用实心 `•` 而不是间隔点 `·`，小字号下才显形。
22. **`vertical_anchor=MIDDLE` 别当成居中的唯一手段**。自制渲染器不读锚点，会把居中的文字画成顶对齐，
    于是「竖向长条里图标+文字偏上」这类问题会被反复报出来。做法：把文字的框**收到刚好一行高**
    （如 0.20in）再在容器里居中放置，顶对齐与居中在两种渲染器里结果就一致了。
23. **整页截图/位图「转成可编辑」是另一档工作量，不是美化。** 原地改（改色/改字号）只能止血，
    用户随时会追加「架构图是张图片，你要转化成可编辑的PPT」。接手时就该说清这一步的分界，
    并把「说明文字让位成顶部通栏带、图拿全宽」这类版式让位方案一并交底。
    重建流程、`MSO_SHAPE` 是 int 枚举导致的辅助函数踩坑、must 清单完整性断言见
    `references/pptx-tables-and-images.md` 第四节。

---

## 十、命令速查

```bash
S=/opt/data/ppt-master-repo/ppt-master-main/skills/ppt-master/scripts
SKILL_DIR=/opt/data/ppt-master-repo/ppt-master-main/skills/ppt-master

python3 $S/pptx_intake.py <tpl.pptx> -o <proj>/analysis
python3 $S/beautify_identity.py <src.pptx>
python3 $S/beautify_inventory.py <lib.json> --images <manifest.json> -o <out.json>
python3 $S/project_manager.py init <name> --format ppt169
python3 $S/project_manager.py import-sources <proj> <files> --move
python3 $S/svg_quality_checker.py <proj>
python3 $S/total_md_split.py <proj>
python3 $S/finalize_svg.py <proj>
python3 $S/svg_to_pptx.py <proj>
python3 $S/image_gen.py --manifest <proj>
python3 $S/image_search.py <query>

# 已有 pptx 的预览（beautify / 审阅，不依赖 soffice）
/opt/data/.venv/bin/python3 /opt/data/skills/creative/ppt/scripts/pptx_preview.py \
    in.pptx outdir --width 1500 [--slides 1,3,19]

# 导出后处理 + 校验（统一字体/补logo/递归校验，A7 必做）
python3 /opt/data/skills/creative/ppt/scripts/pptx_postfix.py <out.pptx> \
    --font "Microsoft YaHei" --logo <logo.png> --palette <色值...>
```

## 十一、依赖自检

```bash
/opt/data/.venv/bin/python3 -c "import pptx,PIL,fitz,lxml;print('ok')"
/opt/data/.venv/bin/python3 -c "import cairosvg;print('cairosvg',cairosvg.__version__)"
/opt/data/.venv/bin/python3 -c "import sys;sys.path.insert(0,'$SKILL_DIR/scripts');from svg_to_pptx import pptx_media;print(pptx_media.PNG_RENDERER)"
fc-list :lang=zh family | head    # 应有 Noto Sans SC
```

## 十二、改完回写

发现 ppt-master 工作流/命令与实际不符，patch 本 skill，别只在会话里记住。新建了模板就往 REGISTRY.md 里加。

## 附：支持文件

| 文件 | 用途 |
|---|---|
| `scripts/pptx_postfix.py` | 导出后处理与校验：统一 latin/ea/cs 字体、补品牌 logo、递归校验组内文本/越界/色板 |
| `scripts/pptx_preview.py` | **已有 .pptx 的预览器**：按形状几何用 PIL 渲成 PNG，不需要 soffice；用于 beautify/审阅前看清楚原稿，以及改完自验 |
| `references/cn-slide-layouts.md` | 单页版式库：画幅栅格、各版式的实测坐标、采纳与否决结论、一页容量上限 |
| `references/pptx-tables-and-images.md` | 原生表格原位重做（关内置样式/逐行行高/边框顺序）、WMF/EMF 矢量图文字抢救与重画降级告知、**整页位图架构图的像素级重配色**（色板映射＋大面积深红明度反转） |
