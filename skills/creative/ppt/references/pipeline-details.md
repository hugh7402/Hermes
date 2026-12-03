# 四条管线的完整细节

> SKILL.md 只留路由表，具体步骤、脚本命令、单页拆分手法都在这里。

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

**用户拿回去改过的大纲，回收后先做编号自洽审计再动手。** 手改结构几乎一定留下旧编号：
实测一版里出现「两个『三』、缺『四』、章节标题还写着上一版的页码区间、首页写共 14 页而末页是 P13」。
审计四项：**章节序号连续无重号 / 章节下标注的页码区间与实际页序一致 / 总页数与末页号一致 /
目录条目顺序与新章节顺序一致**。四处对齐后，用一张「页–内容–章」对照表回给用户确认，
不要默默改完就开做。

**用户说「给我一个方便修改和增加内容的文件，我在上面直接改」时，交 Word 而不是 Markdown/pptx**
（`microsoft-office` 的 python-docx 路线）。结构定死五条：

- 每页一个一级标题，带 `【P1】` 这类**可回收编号**，并明确告诉用户「编号别删，我按编号定位页序」
- 每页固定三段：`核心论点`（一句话）→ `页面内容`（条目与表格）→ `补充：`（**留白**给用户加）
- 拿不准的逐处打 `★待定：`（橙色）就地标注，**文末再汇总成一张「需拍板事项 ＋ 我的建议」表**
- 文末附一块**空白页模板**（同结构、编号写 P9），并写明「加页就复制这块改编号」
- A4、微软雅黑、带页码；开头放「怎么用这份文件」清单 ＋「页面概览」表（页/标题/章节/状态）

用户改完回传后按编号逐页对齐，不会出现「他改了第 5 页而你不知道是哪页」。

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

### 生成脚本按页拆模块，单页交付与母版同步就是同一个动作

**每页一个独立可调用模块**（`build_p3_plat.py` / `build_p4_dr.py` …，各自 `if __name__` 里只出一页），
母版脚本 `import` 它们拼成整份：单独跑模块 → 出单页 pptx ＋ PNG 发用户；跑母版 → 出整份归档。
好处是改一页只动一个文件，「只交那页」与「母版不滞后」自然成立。
🚨 **不要在母版脚本里复制一份函数体**：复制完两处就各自漂移，下次用户对比会发现整份里的那页还是旧的。
母版换页就改一行 import（`lambda s: D2.p4(s, lines)` → `p4_dr`）。

**源表已不可得、母版跑不起来时的同步法**（单页脚本与母版脚本不是同一套时尤其有用）：把单页 pptx 的形状
整批搬进母版的目标页——先 `cp` 一份母版备份，清空目标页（逐个 `sh._element.getparent().remove(sh._element)`），
再逐形状 `tgt.shapes._spTree.append(copy.deepcopy(sh._element))`。搬完重新数一遍母版页数、每页形状数、
越界数，确认没有把别页带坏。

**单页模块要同时暴露两个入口**，否则接母版时还得二次改造：

```python
def _draw(sl):        # 全部画页逻辑在这；不 save、不 return
    ...

def pN(sl):           # 母版挂接用：往给定 slide 上画
    _draw(sl)

def build(out):       # 单独出单页用：自建 prs → _draw → save
    prs = Presentation(); sl = prs.slides.add_slide(prs.slide_layouts[6])
    _draw(sl); prs.save(out); return 统计元组
```

🚨 **拆 `_draw` 时把 `prs.save()` 和 `return` 留在 `build()` 里**。整段搬运的典型事故：
`return tot_h, ph, y2, heights` 被一起搬进 `_draw`，于是 `build()` 无返回值、日志统计全打 0——
文件其实是对的，但你会以为生成失败，回头去查根本不存在的 bug。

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

用户发一张同页参考设计图说「按图片样式重做这页」时，三句话定死做法，细节全在
`references/reference-image-redraw.md`：

1. **只取样式**（层级标签形态、圆角与边框粗细、栅格、红色位置与面积、徽标形状底色、logo 位置尺寸），
   文字一律回到原始 pptx / 原页图核对。
2. **双向核对**：参考图会掉字（实测把「地灾各类场景支撑」写成「各类场景支撑」），但原图也会错
   （原图「三环交付」、参考图「三环境交付」才是对的）。差异列成清单交用户裁决，不要静默采用任何一边。
3. **先判这页靠「线」还是靠「块」承重**——同一次给的两页可能不是一套手法。判据看大块面积是填充色还是留白、
   分区标题是红底白字还是白底红字。逐页判一次，**不要抽一个风格套全部**。
🚨 **没有源 pptx、只有一张页面截图时，图的角色就变成「内容依据」**——整页内容只能从图上抄，
而整图一次转写必串段（把 A 块的小字填进 B 块的位置）。分区放大逐块照抄的做法、同页内重复检测、
以及「裁切掉目标块要重裁不要凑」的处置，见 `references/reference-image-redraw.md` 第 8 节。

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
