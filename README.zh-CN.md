[English](README.md) · [简体中文](README.zh-CN.md)

# Skill Pack Check

[![CI](https://img.shields.io/github/actions/workflow/status/LeeJUNhao791/skill-pack-check/test.yml?branch=main&label=CI)](https://github.com/LeeJUNhao791/skill-pack-check/actions/workflows/test.yml)
[![Release](https://img.shields.io/github/v/release/LeeJUNhao791/skill-pack-check?include_prereleases&label=Release)](https://github.com/LeeJUNhao791/skill-pack-check/releases)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

**把这个 skill 单独复制出去，引用的文件还在吗？**

这是一个只读的技能包可移植性检查工具，使用 **Python 3.11+** 标准库，无任何第三方依赖。它对照选定的技能包边界检查基础元数据与明确支持的文件引用，帮助你在单独复制或分享技能前发现仓库兄弟目录依赖、缺失脚本和越界链接。

> [!IMPORTANT]
> **仅做静态包边界检查，不是安全认证。**
> Skill Pack Check 不会执行技能里的命令或脚本，不会解析脚本导入，不会请求或下载远程链接，也不会安装依赖或修改文件。退出码 `0` 仅表示在已声明的 Markdown 与 frontmatter 子集范围内未发现错误，报告的 `not_checked` 中仍可能存在未检查内容。

![Skill Pack Check 通过与失败对比演示](docs/assets/skill-pack-check-demo.svg)

![skill-pack-check 15 秒离线 CLI 演示：检出 OUTSIDE_PACKAGE 与 MISSING_FILE（退出码 1）、自检通过并在 not_checked 列出 FENCED_CODE（退出码 0）及拒绝无效输入目录（退出码 2）](docs/assets/skill-pack-check-demo.gif)

*编辑后的 15 秒终端回放，渲染自内置夹具（`tests/fixtures/shared/skill`、`tests/fixtures/missing`、`skills/skill-pack-check`、`tests/fixtures/nonexistent`）上的真实离线 CLI 输出（仅静态包边界检查）。详见[脱敏完整输出](docs/assets/skill-pack-check-demo-transcript.txt)与[渲染脚本](docs/assets/render_demo.py)。*

## 快速开始

在仓库根目录运行：

```sh
python skills/skill-pack-check/scripts/check.py skills/skill-pack-check
python skills/skill-pack-check/scripts/check.py tests/fixtures/shared/skill --format markdown
python -m unittest discover -s tests -v
```

- **预期通过（`exit 0`）**：第一条命令检查自带的 `skills/skill-pack-check` 目录，输出 JSON（`"status": "clear_within_scope"`，`"issues": []`），同时将围栏代码块诚实列在 `"not_checked"` 中。
- **预期失败（`exit 1`）**：第二条命令是故意失败的示例，在 `SKILL.md` 第 6 行报出 `OUTSIDE_PACKAGE`：该夹具引用了 `../references/guide.md`。虽然该文件存在于原仓库中，但它位于技能包目录之外，单独复制后将丢失。
- **检查你自己的技能包**：替换最后一个目录参数；路径包含空格时请加引号。默认输出 JSON（`--format json`），传入 `--format markdown` 可输出 Markdown 表格。报告输出到标准输出，如需保存请重定向到被检查目录之外的位置。

## 检查范围

| 检查项 | 行为说明 |
| --- | --- |
| `SKILL.md` 入口 | 必须是普通文件、非符号链接且文件名大小写精确为 `SKILL.md`；要求非空 `name` 与 `description`，支持有限的扁平单行字符串 frontmatter |
| 普通 `.md` 文件 | 扫描 `skill_root` 内全部普通 Markdown 文件；遇到特殊文件（如 POSIX FIFO）时直接作为 `NOT_FILE` 拒绝，不会读取内容 |
| 本地链接、图片与引用定义 | 检查行内 Markdown 链接/图片及 `[label]: dest` 引用定义的文件存在性，以及解析后是否仍在 `skill_root` 内 |
| 行内路径 | 检查单反引号内无空白符且以 `./`、`../`、`scripts/`、`references/`、`assets/` 开头的路径，相对于 `skill_root` 解析 |
| 复制边界与链接 | 拒绝绝对路径（在所有操作系统上均检查 Windows 盘符路径）、兄弟目录/上级越界、符号链接越界与 Windows 目录联接越界；不遍历符号链接和重解析点（`SYMLINK_NOT_FOLLOWED`） |
| 明确不检查的项 | `REMOTE_LINK`、`ANCHOR_ONLY`、`DYNAMIC_PATH`（`$`, `%`, `{{`, `}}`, `~`, `*`, `?`）、`FENCED_CODE`、非路径 `INLINE_CODE`、`MARKDOWN_SYNTAX`、`SYMLINK_NOT_FOLLOWED` |

### 路径解析与输出契约

- **相对基准**：Markdown 链接和引用定义相对于所在 Markdown 文件解析；受支持的行内代码路径相对于技能包根目录 `skill_root` 解析。
- **空格、转义与片段**：支持用尖括号 `<...>` 包住含空格目标及百分号转义；检查文件存在性时会去除 `#fragment` 与 `?query` 后缀，不校验标题锚点。
- **确定性输出**：报告对 `issues` 与 `not_checked` 稳定排序，不输出时间戳或绝对包根目录。完整提取语法、错误码与字段说明见 [skills/skill-pack-check/references/scope.md](skills/skill-pack-check/references/scope.md)。

| 退出码 | 状态 | 含义 |
| --- | --- | --- |
| `0` | `clear_within_scope` | 支持范围内未发现错误，但仍可能包含未检查项（`not_checked`） |
| `1` | `findings` | 存在元数据或可移植性问题（`METADATA_*`、`ABSOLUTE_PATH`、`OUTSIDE_PACKAGE`、`MISSING_FILE`、`NOT_FILE`） |
| `2` | `input_error` | 输入目录或 `SKILL.md` 无效/不可读（`INPUT_INVALID`、`READ_ERROR`），或命令行参数错误 |

## 作为可独立复制的技能使用

整个 [`skills/skill-pack-check`](skills/skill-pack-check) 目录即为自包含分发包，内置 `SKILL.md`、`scripts/check.py`、`references/scope.md` 与 `LICENSE`。请按宿主环境的技能配置说明复制整个目录；本工具不会自动安装，也不会修改宿主设置。

## 限制与非声明边界

- **不是安全认证或运行证明**：不能证明技能内容可安全执行，也不保证任何宿主能成功加载和运行该技能。
- **受限的 frontmatter 与 Markdown 语法子集**：完整 YAML 的某些合法写法（多行块标量、缩进嵌套、集合、标签、锚点、转义、隐式标量等）会被有限语法拒绝；完整 CommonMark、HTML 链接、普通正文里的路径、缺少定义的引用链接以及脚本内部 import 均不在检查范围内。
- **不执行代码也不访问远程链接**：不会执行、导入或解析脚本与 shell 命令，也不会联网下载远程链接。文件读取仍使用你提供的底层文件系统（若其本身为网络挂载盘，底层文件系统访问仍可能涉及网络）。

## 开发、CI 与社区规范

```sh
python -m unittest discover -s tests -v
python skills/skill-pack-check/scripts/check.py skills/skill-pack-check
```

单元测试覆盖独立复制、兄弟目录越界依赖、缺失脚本、空格与片段、受限元数据、输出确定性、特殊 Markdown 文件拒绝、符号链接与 Windows 目录联接（当系统不支持创建 FIFO 或目录联接/符号链接时对应测试会如实跳过）。[CI 工作流](.github/workflows/test.yml) 已配置在 `ubuntu-latest` 与 `windows-latest` 上运行 Python 3.11 和 3.13；**工作流配置存在不代表远程 CI 已经执行或通过**。

- 规范与计划：[docs/spec.md](docs/spec.md) · [docs/plan.md](docs/plan.md)
- 变更记录：[CHANGELOG.md](CHANGELOG.md)
- 社区与安全：[CONTRIBUTING.md](CONTRIBUTING.md) · [SECURITY.md](SECURITY.md) · [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) · [LICENSE](LICENSE)

## 下载预发布版

[源码包、独立技能包下载说明与 EdgeEval 试用案例](docs/public-preview.md)。

[可复现技能包案例：缺失文件与代码块未检查边界](docs/case-study.zh-CN.md)。
