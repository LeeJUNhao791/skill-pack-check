# Skill Pack Check

**Will this skill still have its files when copied on its own?**

A small, read-only Python 3.11+ checker for one skill directory. No third-party
dependencies. It checks required metadata and a documented subset of local file
references against the selected package boundary.

**把这个 skill 单独复制出去，引用的文件还在吗？**

这是一个只读的技能包可移植性检查工具，使用 Python 3.11+ 标准库。它检查基础
元数据和明确支持的文件引用，帮助发现依赖仓库外部文件、漏带脚本等问题。

## Quick start / 快速开始

From this repository / 在仓库目录执行：

```sh
python skills/skill-pack-check/scripts/check.py skills/skill-pack-check
python skills/skill-pack-check/scripts/check.py tests/fixtures/shared/skill --format markdown
python -m unittest discover -s tests -v
```

The first command checks the bundled skill itself and should exit 0. The second
intentionally exits 1: the fixture links to a sibling directory that would not be
copied with the skill. The sibling file exists in the repository; that does not
make the skill self-contained.

第一条命令检查自带的 skill，预期退出码为 0。第二条是故意失败的示例：引用文件
虽然在原仓库里，但不在这个 skill 的目录内，单独复制后就不再属于技能包。

For your own package, replace the final directory argument. Quote paths containing
spaces. JSON is the default; use the format option above for Markdown. Reports go
to stdout; shell redirection can save them to a file outside the checked directory.

检查其他技能包时替换目录参数；路径有空格时加引号。默认输出 JSON，也可输出
Markdown。报告输出到终端，需要保存时可重定向到被检查目录以外的位置。

## What it checks / 检查范围

| Check | Behavior / 行为 |
| --- | --- |
| SKILL.md | Required regular file, nonempty name/description; bounded flat string frontmatter / 必须是普通文件，要求名称和描述，支持有限的扁平字符串元数据 |
| Local links and images | Existence and resolved package containment / 本地链接与图片的文件存在性、解析后是否仍在技能包内 |
| Inline paths | Single-backtick, no whitespace, prefixes ./, ../, scripts/, references/, assets/ / 单反引号内无空格且带上述前缀的路径 |
| Copy boundary | Absolute paths, sibling dependencies, symlink/junction escapes / 绝对路径、兄弟目录依赖、符号链接及目录联接越界 |
| Not checked | Remote links, variables, fenced commands, unsupported syntax / 远程链接、变量、代码块命令及不支持的语法 |

Markdown links are relative to the containing Markdown file; inline paths are
relative to the skill root. Angle brackets support spaces in link destinations.
URL fragments and query suffixes are removed for file checks; anchors are not
validated. The full extraction grammar, issue codes and report fields are in the
[scope reference](skills/skill-pack-check/references/scope.md).

Markdown 链接相对于所在文档，行内路径相对于技能包根目录。链接目标可用尖括号
包住含空格路径；检查文件时忽略片段与查询部分，不检查标题锚点。完整规则和结果
字段见上方范围说明。

| Exit | Meaning / 含义 |
| --- | --- |
| 0 | No errors detected within supported scope; not-checked items may remain / 支持范围内未发现错误，仍可能有未检查项 |
| 1 | Metadata or portability findings / 元数据或可移植性问题 |
| 2 | Invalid/unreadable input or CLI usage error / 输入无效、不可读或参数错误 |

## Use as a skill / 作为 skill 使用

The entire [skills/skill-pack-check](skills/skill-pack-check) directory is the
self-contained distributable: SKILL.md, scripts/check.py, references/scope.md and LICENSE.
You can copy that directory to a host's skill location according to that host's
instructions. The helper does not install anything or modify host settings.

分发时复制整个上述目录，其中包含说明、检查脚本和范围文档。具体技能目录请遵循
使用端的说明。此工具不会自动安装，也不会修改宿主设置。

## Limits / 限制

This is **not a security certification**, a general YAML/CommonMark parser, a full
dependency inventory, or runtime proof. Valid broader YAML may be rejected by the
bounded metadata subset. Shell commands and scripts are never executed or parsed;
script imports, HTML links, plain-prose paths and some Markdown constructs are
outside scope. Remote destinations are not fetched. Filesystem access still uses
the supplied filesystem (which may itself be a mounted network share).

这**不是安全认证**，也不是通用 YAML/Markdown 解析器、完整依赖分析或运行验证。
完整 YAML 的某些合法写法会被有限语法拒绝；脚本导入、HTML 链接、普通正文路径等
不在范围内。不会执行技能里的命令或脚本，也不会下载远程链接。文件读取使用你
指定的文件系统；若它本身是网络挂载，底层文件系统仍可能联网。

Tests cover standalone-copy behavior, missing scripts, sibling dependencies,
spaces/fragments, bounded metadata, deterministic output, symlinks and Windows
junctions. [CI](.github/workflows/test.yml) is configured for Windows/Linux on
Python 3.11 and 3.13. A configured workflow is not evidence of a completed CI run.

测试覆盖独立复制、丢失脚本、兄弟目录依赖、空格与片段、元数据、输出确定性、
符号链接和 Windows 目录联接。CI 配置覆盖 Windows/Linux；配置存在不代表远程已执行。

See [contributing](CONTRIBUTING.md), [security reporting](SECURITY.md),
[code of conduct](CODE_OF_CONDUCT.md) and the [MIT license](LICENSE).

## Downloadable preview

See [source/skill ZIP instructions and the EdgeEval case study](docs/public-preview.md).
