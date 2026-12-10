---
name: skill-dependency-audit
description: Use when 审计 skill 依赖漂移，或合并/归档重复 skill 前查断链。
version: 1.1.0
author: Emma
created_by: agent
license: MIT
tags: [依赖审计, 版本漂移, 外部仓库, 升级, skill维护, 二进制, PyPI, 合并, 去重]
trigger: 用户说「检查一下有没有没升级的」「这些 skill 是不是都最新」「依赖是不是过期了」「都检查一遍」「帮我看看其他 skill 有没有同样情况」；或用户问「我现在都有哪些 skill」「哪些 skill 我不常用 / 从没用过」「帮我把 skill 都检查一遍」要按使用频率盘点时；或某个 skill 的命令突然报参数错误、报 command not found；或用户要求把几个重叠的 skill 合并成一个、或归档掉某个 skill 时加载
metadata:
  hermes:
    tags: [依赖审计, 版本漂移, 外部仓库, 升级, skill维护, 二进制, PyPI]
    category: software-development
---

# Skill 外部依赖审计

skill 里的命令会调用**三类外部物**：克隆下来的仓库（引擎/脚本库）、系统二进制、PyPI 包。
它们都不在 `skills/` 目录里、不受 skill 的版本约束，**上游动了这里毫无感知**。

典型症状：skill 文档写的命令参数，在当前装的版本上根本不存在。装没装全绿，命令照样报错。

## When to Use

- 用户问「其他 skill 是不是也有这种情况」「有没有一直没升级的」「都检查一遍」
- 用户要把一整套 skill 交出去 / 换机器 / 做备份前，先摸清外部依赖是否齐备
- 某个 skill 的命令报 `invalid choice` / `unrecognized arguments` / `command not found`
  ——先查依赖版本，而不是改代码
- 引擎或工具升级完，要确认还有哪些 skill 的命令跟着失效了

不适用：单个库的 API 用法问题（直接查它自己的 skill 或文档），
以及“这个包该不该用”的选型判断（走对应的开发/选型 skill）。

---

## 一、什么算「该升没升」

判据是**「被 skill 引用」× 「上游已动」**，两条都成立才算。

| 依赖类型 | 漂移的表现 |
|---|---|
| 克隆仓库 | 本地 commit 停在很久以前，上游已跨版本；或 skill 里写的参数/布局名/脚本名已被删改 |
| 系统二进制 | skill 大量引用但**本机根本没装**；或版本落后若干个小版本 |
| PyPI 包 | 本地版本低于最新，且该包是某条主流程的关键环 |

**只落后但能跑，优先级低；文档参数已经不成立的，优先级最高**——后者是「静默坏掉」，
比报错更危险，因为报错至少会被发现。

---

## 二、枚举：先把外部依赖摸全

```bash
cd /opt/data

# ① 克隆仓库（排除 skills 自身的 git）
find /opt/data -maxdepth 3 -name ".git" -type d 2>/dev/null | while read g; do
  d=$(dirname "$g"); case "$d" in */skills) continue;; esac
  printf "  %-40s %s\n" "${d#/opt/data/}" "$(git -C "$d" remote get-url origin 2>/dev/null || echo 无远端)"
done

# ② skill 里引用的外部绝对路径（干掉已知的项目目录噪音）
grep -rhoE '/opt/data/[a-zA-Z0-9_.-]+(/[a-zA-Z0-9_.-]+)*' \
  skills/*/*/SKILL.md skills/*/*/references/*.md 2>/dev/null \
  | grep -vE '^/opt/data/(skills|OutPut Box|cache|\.tmp_tests|backups)' \
  | sort | uniq -c | sort -rn | head -30

# ③ skill 里调用的外部命令（词表按本机实际情况补）
grep -rhoE '\b(rclone|ffmpeg|ffprobe|yt-dlp|aria2c|sing-box|curl|git|pandoc|soffice|tesseract|whisper|marker)\b' \
  skills/*/*/SKILL.md skills/*/*/references/*.md 2>/dev/null | sort | uniq -c | sort -rn
```

---

## 三、判定「真引用」还是「死克隆」

**对每个候选逐个 grep 引用数**，0 引用不等于可删（见陷阱 1）：

```bash
for r in <候选目录名...>; do
  n=$(grep -rl "$r" skills/*/*/SKILL.md skills/*/*/references/*.md skills/*/*/scripts/* 2>/dev/null | wc -l)
  echo "$r → 被 $n 个 skill 文件引用"
done
```

同一个候选名但 skill 里从没出现 + 也不是别的依赖的运行时组件 → 死克隆，不进升级清单，
单独列给用户决定删还是留。

---

## 四、查漂移：三套命令

### 克隆仓库

```bash
D=/opt/data/<repo>
git -C $D describe --tags 2>/dev/null; git -C $D log -1 --format=%ci
# 上游最新 release（GitHub API 必须直连，走代理会 403 / rate limit）
curl -s --noproxy '*' -m 30 -A "Mozilla/5.0" \
  https://api.github.com/repos/<owner>/<repo>/releases/latest | grep -oE '"tag_name": *"[^"]+"'
```

要对比**文件集合**（判断某个脚本/目录还在不在），用 tree API 而不是下 release ZIP：

```bash
curl -s --noproxy '*' -m 60 -A "Mozilla/5.0" \
  'https://api.github.com/repos/<owner>/<repo>/git/trees/<tag>?recursive=1'
# 取 tree[].path 与本地做差集
```

需要拿到上游代码本体时用 `git clone --depth 1 --branch <tag>`，不要指望 release 资产
（几十 MB 的 ZIP 在这类网络环境下经常中途截断且续不上）。

### 系统二进制

```bash
for c in rclone ffmpeg ffprobe yt-dlp aria2c pandoc soffice tesseract; do
  p=$(command -v $c 2>/dev/null \
      || find /opt/data/bin /opt/data/.venv/bin /opt/data/.local/bin -maxdepth 1 -name $c 2>/dev/null | head -1)
  printf "  %-10s %s\n" "$c" "${p:-❌ 不存在}"
done
```

**「装了但不在 PATH 上」和「没装」是两回事，别混报。** 只查 `command -v` 会给假阴性：
`/opt/data/.venv/bin` 不在 PATH 里，pip 装的 CLI 全落在那儿，裸调 skill 里的命令照样
`command not found`。所以 find 必须把 `.venv/bin`、`.local/bin` 一起扫。

三种状态要分清，处理方式完全不同：

| 状态 | 现象 | 处理 |
|---|---|---|
| 真没装 | 哪都找不到 | 装（优先 venv + 软链/包装器进 PATH）|
| 装了但不在 PATH | `command -v` 空，find 能在 `.venv/bin` 找到 | 加包装器或软链到已在 PATH 的目录 |
| 在 PATH 但 import 就崩 | 报 `ImportError: cannot import name ...` | 见陷阱 7，PYTHONPATH 污染 |

**「被 skill 引用但本机不存在」是最高优先级**：一用到就挂。要么补装（推荐，风险为零），
要么把 skill 里那条路线标成“需先安装”，不要留着不说。

### PyPI 包

```bash
for p in <包名...>; do
  latest=$(curl -s --noproxy '*' -m 20 "https://pypi.org/pypi/$p/json" \
    | python3 -c "import sys,json;print(json.load(sys.stdin)['info']['version'])" 2>/dev/null)
  cur=$(python3 -c "import importlib.metadata as m;print(m.version('$p'))" 2>/dev/null)
  printf "  %-14s 本地 %-10s 最新 %s\n" "$p" "$cur" "$latest"
done
```

只查**主流程关键环**的包，不要全量比一遍——大部分库落后几个小版本完全无害。

---

## 五、参数级核验（本 skill 的核心，别跳）

版本落后只是指标，**真正会伤人的是「文档写的参数在装的版本上不存在」**。
把 skill 里写的关键命令**原样跑一遍**（给不存在或最小的输入即可，看 argparse 层报什么）：

```bash
python3 <脚本> --help | grep -A2 '\-\-<关键参数>'
```

三个必查点：

| 查什么 | 为什么会错 |
|---|---|
| `choices` 列表里有没有文档写的那个取值 | 取值是后来版本才加的，旧版直接 `invalid choice` |
| 位置参数 vs `-o/--out` | 文档抄了别的工具的写法，实际吃位置参数 |
| 输出的真实格式 | 标着 `--json` 的未必输出 JSON，可能是人读格式，管道喂给 `json.load` 当场炸 |

命令真跑通之前，不要把它写进 skill；已经写进去的，发现不成立就**当场改那一条**，
不要在下文追加一条「更正」。

---

## 六、报告格式

按**能不能跑**分档，不要按版本号大小排：

1. **P0 已坏**：文档命令与装版不符 / 命令引用的东西不存在。写明现象（贴报错原文）、
   根因（哪个版本才加的、哪个版本删的）、修法。
2. **P1 落后但能跑**：表格列 `组件 / 本地 / 上游最新 / 谁在用 / 风险`，按被引用次数排序。
3. **P2 死克隆与缺件**：0 引用的克隆仓库（标“可能是别人的运行时依赖，别急着删”）、
   被引用但没装的二进制。

结尾给**可选的行动项**让用户挑（只修 P0 / P0+补缺件 / 全做），并说明推荐哪个及理由。
单一选项不算选项。

---

## 七、合并或归档重复 skill 前的三项核查

用户说「这几个 skill 合并成一个」「把 XX 归档」时，**先跑完这三项再动文件**。
三项目的是同一件事：确保合并不丢能力、归档不断下游。

### ① 同名脚本 hash 对比——决定以谁为底座

两个重叠的 skill 常带着**同名但不同内容**的脚本：

```bash
cd /opt/data/skills/<分类>
ALL=$(ls A/scripts/*.py B/scripts/*.py C/scripts/*.py 2>/dev/null | xargs -n1 basename | sort -u)
for f in $ALL; do
  u=$(md5sum {A,B,C}/scripts/$f 2>/dev/null | cut -d' ' -f1 | sort -u | wc -l)
  [ "$u" -gt 1 ] && echo "⚠️ $f 内容不同（需要 diff 定去留）"
done
```

内容不同的，`diff` 看差在哪，以**能力更强、修得更晚的那份**为底座——不要按目录名、
也不要想当然按版本号猜。实测两个同名 docx 读取器，一份能处理单元格嵌套表格与去重页眉、
另一份不能，差十几个新增函数；选错就是**静默降级**，跑起来不报错但结果变差。

### ② 下游引用扫描——决定归档会断什么

```bash
cd /opt/data/skills
grep -rln --include=SKILL.md \
  -E "<分类>/<要归档的skill>|skill_view\(name='<skill>'|scripts/<脚本名前缀>" . \
  2>/dev/null | grep -v "^./<要归档的路径>" | grep -v '^\.archive'
```

命中项就是**归档后必断的下游**。按名字引用和按脚本绝对路径引用的**都要改**，
两种写法的路径不一样（`productivity/docx/scripts/x.py` vs `scripts/x.py`）。
先改引用、再归档，顺序反了会得到一个中间态：下游全部指向不存在的路径。

### ③ 独有能力清单——决定要搬什么

对比两个 skill 的 `references/` 与 `scripts/` 目录清单，**逐项问“这一项在对方那里有没有对应物”**：

| 情形 | 处理 |
|---|---|
| 独有脚本 / 独有参考文件 | **必须搬**，否则合并即丢能力 |
| 同名但对方更弱 | 保留强的那份，不要把弱的也搬过去 |
| 正文内容（SKILL.md 的说明段） | 先查对方的 `references/<format>.md` 是否已经覆盖；已覆盖就不必搬正文 |

**最容易被漏掉的不是脚本，是参考文件。** 中文公文、行业业务规则这类“能力”常常一整块
只存在于某个 `references/*.md` 里，脚本目录看起来一样，合并完发现这类能力没了。

### 三个不能省的收尾

- 归档不是删除：移进 `.archive/`，路径可查、日后可恢复。
- 合并后把新的 SKILL.md 跑一遍端到端，**不只看“能加载”**。
- 向用户说清**代价**：合并成单一入口后，往往不能只取其中一块能力直用而不带入入口里的规矩。

## 八、升级纪律

- **先备份再动**：仓库 tar 包 + 清单哈希 + 一份写清恢复命令的快照，三者一起留。
- **把回退清单写进 git 跟踪的目录。** 写在 `backups/` 里没用——那目录被 `.gitignore` 忽略，
  机器一换就没了，而回退清单的价值恰恰是“东西已经坏了”的时候还能查到。
  放 `skills/<...>/references/<日期>-dep-upgrade-rollback.md`，并把**连带依赖**一起记下
  （升级主包往往同时升降好几个依赖，只回滚主包会处于不一致状态）。
  已有一份样例：`references/2026-12-04-dep-upgrade-rollback.md`。
- **双版本并存**：新版解到新目录，旧目录原封不动，随时能退回去。
- **基础设施单独升**：代理、网络栈这类是所有 skill 的公共底座，升级后配置可能不兼容，
  不要和业务 skill 的升级混在一次里做；升完立刻验证连通并留回退包。
- **升完必须真跑一遍回归**，用真实交付物而不是 toy 样例；跑通了再改文档里的版本号。
- **下载通道选错会白等半天。** 同一台机器上 GitHub release 直连可能只有 ~300KB/s，
  走本地代理快 4 倍（实测 1.2MB/s）。几十 MB 的包一律先测速再选通道，别默认直连：
  ```bash
  curl -sL --noproxy '*' -m 10 -o /dev/null -w '直连 %{speed_download}\n' <URL>
  curl -sL -x http://127.0.0.1:10808 -m 10 -o /dev/null -w '代理 %{speed_download}\n' <URL>
  ```
  pip/uv 也吃 `HTTPS_PROXY` 环境变量：挂上代理后同一个卡了 16 分钟的包 3 分钟就装完。
- **断点下载完成后用 `gzip -t` 校验，不要用 `tar tzf`**——截断的包 tar 也能列出前几项，
  真解包才报 `unexpected end of file`。
- **凡是用 `timeout` 包 pip/uv 的命令，被砍掉后可能留下僵住的状态**（后续同命令卡在 0% CPU、
  无 socket、无写盘）。遇到这种就先 `pgrep` 清进程再重试，别干等。
- **参数按新版本重校**：升级会同时带来「新增能力」和「删掉的参数」，两边都要看。

---

## 九、陷阱

1. **「0 引用」不等于可删。** 它可能是另一个依赖的**运行时**依赖（比如某工具脚本头部写死了
   支持的可选 renderer，而那个 renderer 正是另一个克隆目录）。删之前查一层间接引用。
2. **GitHub API 走代理会 403**（出口 IP 被 rate limit），一律 `--noproxy '*'` 直连。
3. **不要下 release 的 skill-only ZIP 做对比**，几十 MB 常在中途截断，续传也续不上；
   用 tree API 比集合，要本体就 `git clone --depth 1`。
4. **「缺件」不要写成「该功能不可用」**。缺二进制是补装就能解决的，写成负面结论会让以后的
   session 直接放弃这条路。要写清安装方式。
5. **别把整库升级当默认解**。只落后的（尤其 ffmpeg、系统级二进制）保持现状，
   只升「文档已经不成立」和「主流程关键环」的那些。
6. **审计结论要能自证**。报告里每条现象都带可复现的判定命令，不写“感觉旧了”。
7. **`PYTHONPATH` 污染会让「已装且已进 PATH」的工具照样崩。** 本机环境常带着浏览器
   harness 的 python3.14 site-packages（`/opt/data/installs/<hash>/.../venv/lib/python3.14/site-packages`），
   它被注入子进程后，会盖掉 `/opt/data/.venv`（3.13）里同名的二进制依赖包，典型报错
   `ImportError: cannot import name 'X' from 'Y'`（实测：yt-dlp 的 pycryptodome、PIL 的 `_imaging`）。
   复验方法：`env -u PYTHONPATH <命令>` 能跑 = 就是这个坑。
   修法是**包装器而不是软链**——软链只是换个路径，环境变量照样传进去：
   ```sh
   #!/bin/sh
   unset PYTHONPATH
   exec /opt/data/.venv/bin/python3 -m <module> "$@"
   ```
   教训：命令报 import 错时不要急着 `pip install` 补包，先怀疑 PYTHONPATH。

---

## 十、使用频率审计：哪些 skill 从没被用过

用户问「我都有哪些 skill」「哪些我不常用」时，**不要凭目录名或印象回答**，去会话库数真实加载次数，
再用磁盘清单做差集。一条命令跑完：

```bash
env -u PYTHONPATH /opt/data/.venv/bin/python3 \
  /opt/data/skills/software-development/skill-dependency-audit/scripts/skill_usage_audit.py \
  --active /tmp/active_skills.txt --json /tmp/skill_usage.json
```

`--active` 是当前真正生效的 skill 名（每行一个），取自 `skills_list` 的返回，不是磁盘目录。

**数据源与判据**：`/opt/data/state.db` 的 `messages` 表里，`skill_view` 的返回是
`role='tool'` 且内容形如 `{"success": true, "name": "<skill>", ...}`——正则抓 `name` 就是一次真实加载；
`timestamp` 是 **float epoch**（不是字符串），直接和字符串比会 `TypeError`。

**必须报三组数字，缺一不可**：

| 组 | 判据 | 处置建议 |
|---|---|---|
| 从未加载 | loads == 0 | 逐个看它是否被别的 skill 覆盖；被覆盖的删，独有能力留下 |
| 极少用 | 1–3 次，**按最近使用日期排序** | 半年没碰的优先候选；有个别的留着当备用 |
| 高频 | >15 次 | 不用管，但要确认它没变成单点（所有活都压在一两个 skill 上） |

**「0 次」要区分是「没用」还是「该用没用」**：用户天天做这类事却 0 加载，说明流程没走 skill
（例：天天整理云盘却从没加载云盘整理 skill），这种要**留下并修触达**，不是删。

**磁盘目录数永远大于生效数**，差额是历史遗留（带时间戳的备份目录、插件技能、别的机器带来的）。
这一份也要单独报，用户往往不知道它存在；它不占运行内存，但会让 library 变形。

**先分辨差额落在哪儿，再谈删。** 差额通常不是散落在正常分类目录里，而是已经躺在
`/opt/data/skills/.archive/` 与 `.archive/stale-builtins/` 下（加载器忽略点开头目录）。
在报「N 个僵尸目录」之前先 `find /opt/data/skills -name SKILL.md` 看路径：路径里带 `.archive` 的属于
**已归档残留**，处置只是删残留；落在 `skills/<分类>/<name>/` 的才是真档案要归档。
把两者混为一谈会让报告失真，也会让「历史加载次数很高」的名字（如某些曾常用、后被并入别处的内容）
看起来像要误删，实际上它早就不生效了。

### 批量清理的执行纪律

1. **数量以脚本输出为准，不用自然语言里的手写数字。** 报告里写的「A 类 14 个」很可能和清单
   实际条数不符；先让脚本打印最终清单与计数，再照抄进回复。
2. **双保险后再动文件**：`tar czf` 整包备份 + 移入回收目录（`/opt/data/.trash_skills_<日期>/`，
   保留原相对路径），**不要 `rm -rf`**。用户改主意时能按原路径放回。
3. **清理后必须复核**：`skills_list` 的 count 应等于「原生效数 − 删除数」，并对用户常用的
   关键 skill（下载、代理、文档、PPT 等）逐个 `find` 确认目录还在。只报「删完了」不算验证。
4. **顺带查一遍归档里有没有同名残留**（例如现行 skill 在用、`.archive/` 里还躺着一个旧副本），
   这种不主动删，单独告诉用户。

**已知漏计**：只有显式 `skill_view` 才留记录。若有按 `trigger`/关键词隐式注入内容的机制，
那些加载不会出现在 `messages` 里，所以「0 次」可能是低估——报告里要写明这个口径，
并顺手确认自动加载到底有没有实现（查加载器代码，不要假设）。

**输出要能落地**：每个候选给一句「删 / 留 + 为什么」，再给一个分档的行动项（删 A 类 / 只删僵尸目录 /
全清），删之前把清单给用户确认。不要只丢一张表。
