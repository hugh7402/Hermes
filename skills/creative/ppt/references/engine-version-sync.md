# ppt-master 引擎：版本核查与迁移

本 skill 的生成能力全部来自外挂仓库 `ppt-master`，它**不在 `skills/` 目录下**、不受 git 跟踪、
不随 skill 备份或迁移。仓库一旦被清理、换机器或手贱升级，路由表里写死的布局名和脚本名就会静默失效。

## 1. 开工前先看本地装的是哪一版

当前生效的是 `v6.10.1`。要确认 / 换版，看这两处：

```bash
# 当前生效（skill 里 S= 指向的那个）
cd /opt/data/ppt-master-repo/v6.10.1 && git describe --tags && git rev-parse --short HEAD
ls skills/ppt-master/scripts/*.py | wc -l
ls skills/ppt-master/templates/local/layouts/     # 自有 7 个布局
ls skills/ppt-master/templates/layouts/           # v6 自带 7 个
# 回退用的旧版（原封保留）
head -6 /opt/data/ppt-master-repo/ppt-master-main/README.md | grep -o 'version-v[0-9.]*'
```

要记的是 **scripts 个数 / 布局目录名 / local 库内容**。版本号只是标签，
真正被 skill 引用的是这三样。`skill` 里所有 `S=` 必须指向同一个版本，改版时**一起改**：
`SKILL.md` 命令速查、`pipeline-details.md` 两处、`scripts/svgicon.py` 的 `_TP`。

## 2. 查上游有没有更新

```bash
# GitHub API 必须直连：走本机代理会吃 403 / rate limit
curl -s --noproxy '*' -m 30 -A "Mozilla/5.0" \
  https://api.github.com/repos/hugohe3/ppt-master/releases/latest \
  | grep -oE '"tag_name": *"[^"]+"'
```

**不要试着下 release 的 skill-only ZIP**（21MB 左右）：本机直连反复断在 20-30%，
断点续传也续不上，白耗十几分钟。要对比内容就直接列文件树，一次几百 KB：

```bash
curl -s --noproxy '*' -m 60 -A "Mozilla/5.0" \
  'https://api.github.com/repos/hugohe3/ppt-master/git/trees/<tag>?recursive=1'
# 把 tree[].path 拉出来，按 '/scripts/' 和 '/templates/layouts/' 切出集合，和本地做差集
```

**判据是集合差，不是版本号差。** 大版本号跳动不代表会坏，但**任何布局目录或脚本被删**
都会让本 skill 对应管线直接断。

## 3. 已知的破坏性差异（本地 v2.11.0 → 上游 v6.x）

### 🚨 七个布局全被删除，一处不剩

本地 `templates/layouts/` 有 `government_blue`、`government_red`、`ai_ops`、`academic_defense`、
`medical_university`、`psychology_attachment`、`pixel_retro`；**上游全树搜这七个名字命中 0 条**。
换成按用途分的九项：`presentation_core`、`presentation_core_43`、`report_core`、`story_vertical`、
`editorial_bleed`、`moments_square`、`xiaohongshu_post`（＋README、`layouts_index.json`）。

本 skill「一、选模板」那一节就是按旧名路由的，**直接覆盖引擎会让那一节当场失效**。

### 🚨 三个脚本被删除，正好是本 skill 的 B / D 管线

| 被删脚本 | 本 skill 里对应 | v6 的替代 |
|---|---|---|
| `template_fill_pptx.py` | 管线 B（套模板填字） | **并入 `Edit Native PPTX`**：`pptx_to_svg.py --roundtrip` → 改 `authoring-svg-flat/` → `svg_to_pptx.py --roundtrip` |
| `native_enhance_pptx.py` | 管线 D（备注/自动播放/切换） | 同一工作区：`notes/<stem>.md` + 导出 `-t <effect>` / `--animation-config` |
| `native_narration_pptx.py` | 管线 D（配音） | `notes_to_audio.py --provider edge` → 导出 `--recorded-narration audio --use-narration-timings` |

v6 把这三件事收成一条路线（`workflows/routing.md` §4：**pptx 被叫做模板 + 要填新内容 → Edit Native**），
本 skill 的管线 B / D 已按此改写，详见 `references/pipeline-details.md` 第四、五节。

### 提示词库整体重写

上游把生成侧的提示词语料从 v2.x 的十几万 token 一路涨到 v5.x 的 345K，又把 v6 压到 233K，
且全部改成「先契约后手艺」（contract-first）结构：每个文件先写模型必须写出的最小形态，
再写设计判断。**旧版记的命令行写法和段号引用在新版不一定还对得上**，升级后要逐条复核，
不能假设参数向后兼容。

### 白捡的能力（升级的真正理由）

| 新增 | 对本 skill 的价值 |
|---|---|
| `pptx_to_svg/`（二十多个模块：custgeom / chart / 效果 / 超链接 / 备注全量回读） | **补上管线 C「改现成 pptx」最缺的一块**——现在只能靠 python-pptx 硬改，遇 custGeom 和 GROUP 就抓瞎 |
| `pptx_ooxml/`（`edit_safety.py`、`clone.py`、`package.py`） | 原地改的安全层，改完能做包级校验 |
| `svg_to_pptx/native_objects/`（`--native-objects`） | 原生表格与图表（Excel 数据源真图表）、原生 OMML 公式 |
| `image_backends/`、`tts_backends/`、`image_sources/` | 十几个图像/语音后端，含国内厂商 |
| `templates/brands` 扩到 23 个 | 新增 mckinsey / bcg / deloitte / 华为 / 小米 / 中国电信 |
| `spec_review/`、`svg_editor/`、`confirm_ui/` | 三个本地服务，可做人工确认环节 |

## 4. 迁移步骤（双版本并存，随时可退）

> ✅ **2026-12-04 已完成。** 现状：引擎指向 `v6.10.1`，旧版 v2.11.0 原封留在
> `ppt-master-repo/ppt-master-main/`；备份包在 `/opt/data/backups/`（598M 引擎 + 562K skill，
> 含 SHA256 与恢复快照 `PPT-ENV-SNAPSHOT-20261204.md`）。

实际走的步骤（比原计划多了一步布局契约改造）：

1. 新版解到 `/opt/data/ppt-master-repo/v6.10.1/`，**旧目录原封不动**
   —— 用 `git clone --depth 1 --branch v6.10.1`，**不要下 release 的 skill-only ZIP**（见 §2）
2. 旧版七个布局迁进新版的 **`templates/local/layouts/`**（git-ignored，不是 `templates/layouts/`）
   —— v6 的 layout 是 workspace 契约，不能只拷目录，要按 `templates/layouts/README.md` 改造：
   SVG 进 `<id>/templates/` 子目录、spec 补 6 个 frontmatter 字段、SVG 根补四个
   `data-pptx-*` 标识和缺失的 width/height、根下元素补 `id`、每个根级 `<g>` 补
   `data-pptx-bounds`（用本 skill 自带的 `scripts/annotate_bounds.py` 算，见 §5）
   —— 然后 `register_template.py <id> --kind layout` 正式登记
3. 只改 `S=` 路径变量，确认 A 主流程的脚本签名没变（`project_manager init --format`、
   `image_gen --manifest` 都还在）
4. 按 v6 的 Edit Native 路线重写 B / D 两节，**每条命令都先真跑一遍再写进 skill**
5. 用自建门禁回测：`pptx_style_audit.py`、`pptx_preview.py` 在 v6 产物上照常通过

**顺序不能反**：先可跑、再增强。一上来就全面改写 skill 正文，会在引擎还没跑通时把
可用状态也一起丢掉。

### 迁移时踩过的坑（下次直接照做）

| 坑 | 现象 | 处理 |
|---|---|---|
| release ZIP 下载截断 | 21.4MB 传到 6MB（26%）就停，断点续传续不上 | 改 `git clone --depth 1`，167M 一次成功 |
| GitHub API 走代理 403 | 代理出口 IP 被 rate limit | `--noproxy '*'` 直连 |
| 旧 SVG 缺 width/height | 校验报 `canvas is (None, None, ...)` | 根节点补 `width="1280" height="720"` |
| 满画布纯色 rect 无 id | `direct <rect> with Layout metadata requires an id` | 根下所有直接子元素补 id（七个布局共 835 个）|
| 根级 `<g>` 无 bounds | `Detected N visible root-level <g> module(s) without explicit data-pptx-bounds` | 跑 `annotate_bounds.py` |
| 占位符文本估算虚胖 | `{{CHAPTER_NUM}}` 按字数算成 3822px 宽，超画布 | 占位符按 1.2em 估，且 bounds 夹到画布内 |
| 根级模块区重叠 | `data-pptx-bounds overlaps ... keep ordinary direct-root module zones disjoint` | 装饰性分组标 `data-pptx-role="decoration"` 即豁免 |
| font-size 不继承 | 挂在父 `<g>` 上，文本宽度全按 16px 算 | 标注器要按继承链取 font-size |

## 5. 与本 skill 自有资产的关系

`scripts/` 下的脚本（`pptx_style_audit.py`、`pptx_render_group.py`、`pptx_audit.py`、
`pptx_measure_design.py`、`svgicon.py`、`pptx_preview.py`、`pptx_postfix.py`、`annotate_bounds.py`）
是**本 skill 自建的**，不来自 ppt-master，升级引擎不影响它们。两个例外要注意：

- `svgicon.py` 硬编码了上游的图标目录（`_TP`），升级后要顺手核一遍 `templates/icons/` 下的库名还在不在
- `annotate_bounds.py` 的输出跟着 v6 的 `data-pptx-bounds` 契约走，引擎再改校验规则时要同步

### `scripts/annotate_bounds.py` —— 布局迁移的配套工具

给旧版布局 SVG 补上 v6 要求的根级 `<g>` 子画布声明。**必须留在 skill 里而不是引擎仓库里**：
引擎目录不受 git 跟踪、不进备份，重 clone 一次工具就没了，而下次迁布局还要用它。

```bash
# 先干跑看数值，再写入
/opt/data/.venv/bin/python3 scripts/annotate_bounds.py <layouts-dir> --report
/opt/data/.venv/bin/python3 scripts/annotate_bounds.py <layouts-dir> --inplace
```

内部三个不显然的处理（改脚本前先看）：font-size 按继承链取（它挂在父 `<g>` 上，不算就全按 16px）；
占位符 `{{NAME}}` 按 `fs*1.2` 估宽（按字数估会虚胖到超画布）；包围盒夹到画布内。

---

## 6. 本 skill 的第二个外部依赖：humanize-ppt

A2「出大纲」环节用的是另一个外挂仓库 `/opt/data/humanize-ppt`，
**它不在 `skills/` 下、不受 git 跟踪，同样会静默落后**。截至 2026-12-04 已升到 **v1.1.2**。

```bash
git -C /opt/data/humanize-ppt describe --tags          # 应在 v1.1.2
git -C /opt/data/humanize-ppt tag --sort=-v:refname | head -3
# 回退点：本地标签 backup-v0.9.0-a4ee3c6
```

**判据是参数集，不是版本号**：`ppt-master` 作为 `--renderer` 的合法取值是 v1.1.2 才加的。

```bash
cd /opt/data/humanize-ppt && python3 humanize_ppt_v2.py --help | grep -A1 '\-\-renderer'
```

历史教训：**v0.9.0 装了很久，而 skill 里写的 `--renderer ppt-master --lang zh` 命令
从写进去那天起就跑不通**（renderer 值不存在、`--lang` 两版都没有），一直没人发现，
因为 PPT 实际产出绕过了这一步。所以：

> **凡是 skill 里写死的外部命令，至少真跑一次。参数对不对不会自己暴露。**

升级方法（上游是 git 仓库，回退靠 commit）：

```bash
cd /opt/data/humanize-ppt
git tag -f backup-$(git describe --tags) $(git rev-parse --short HEAD)  # 留回退点
git fetch --tags origin && git checkout v1.1.2
```

v1.1.2 新增的 ppt-master 集成参数（对我们最有用）：
`--ppt-master-repo` / `--ppt-master-python` / `--ppt-master-template` / `--ppt-master-format` /
`--ppt-master-native-objects` / `--ppt-master-transition` / `--ppt-master-visual-style` /
`--ppt-master-visual-review` / `--ppt-master-animation`。
