[English](case-study.md) · [简体中文](case-study.zh-CN.md)

# 案例：分享技能文件夹前，检查引用的文件是否齐全

Skill Pack Check 能发现受支持语法引用的文件缺失。但检查通过，**不代表技能能运行**。
下面用一次实际试用说明区别，再通过独立副本复现，并保留 JSON 报告。

## 实际试用确认了什么

2026-12-02，在 Windows、Python 3.12.7 上，对版本
`0982fc8322d04cc45b66349a43ac677c8caa632b` 进行了 CLI 实跑。
12 个输入案例均符合已声明的范围，独立复跑得到相同结果。

| 输入或变动 | 实际退出码 | 观察结果 |
| --- | --- | --- |
| 完整的自带技能包、完整的 `readme-trial` 技能包 | `0` | `clear_within_scope`、`issues: []`，仍有未检查内容 |
| 删除自带包的 `scripts/check.py` 或 `references/scope.md` | `1` | `MISSING_FILE`，指向缺失文件 |
| 增加失效 Markdown 链接或受支持的行内路径 | `1` | `MISSING_FILE`，指向各条失效引用 |
| 链接到包外实际存在的文件 | `1` | `OUTSIDE_PACKAGE`；文件存在不等于能随包带走 |
| 删除 `SKILL.md` | `2` | `INPUT_INVALID`，属于输入错误 |
| 删除 `readme-trial` 中仅在围栏命令里引用的脚本 | `0` | `issues: []`，`not_checked` 中仍有 `FENCED_CODE` |

最后一项符合工具的声明范围：它不从围栏代码块中解析依赖。
脚本已经缺失，无法运行对应命令，静态检查却仍可通过。
这次试用没有执行技能中的命令，也没有验证宿主加载。
这些是已记录的观察结果，不能自动证明后续版本或其他输入也正确。

## 在新副本中复现

准备 Python 3.11+、Git 和 PowerShell。在一个空工作目录中获取下面固定提交的源码。
仅克隆阶段需要网络；之后的检查在本地运行，不安装第三方依赖。

```powershell
git clone https://github.com/LeeJUNhao791/skill-pack-check.git skill-pack-check-case-source
if ($LASTEXITCODE -ne 0) { throw "Clone failed" }
Set-Location skill-pack-check-case-source
git checkout --detach 0982fc8322d04cc45b66349a43ac677c8caa632b
if ($LASTEXITCODE -ne 0) { throw "Checkout failed" }
```

后面两个步骤都在这个固定版本的源码根目录运行。当前案例页面可能晚于该提交，
请继续使用本页命令。其他发行包的获取方式见[预发布说明](public-preview.md)。

### 1. 准备独立案例

下面在仓库旁创建新目录 `../skill-pack-case-study`，不会复用已有同名目录。
如需重跑，请换一个新的源码位置，或先重命名上次的输出目录。
所有变动只作用于试验副本。

```powershell
@'
from pathlib import Path
import shutil

source = Path("skills/skill-pack-check")
assert (source / "scripts/check.py").is_file(), "Run from the source root"
work = Path("../skill-pack-case-study")
work.mkdir()
for name in ("intact", "missing-script", "broken-reference", "missing-entry"):
    shutil.copytree(source, work / name)
(work / "missing-script/scripts/check.py").unlink()
(work / "missing-entry/SKILL.md").unlink()
with (work / "broken-reference/SKILL.md").open("a", encoding="utf-8") as f:
    f.write("\n[Missing guide](references/absent-guide.md)\n")

fenced = work / "fenced-intact"
(fenced / "scripts").mkdir(parents=True)
(fenced / "SKILL.md").write_text(
    "---\nname: fenced-demo\ndescription: Demonstrate unchecked commands.\n---\n"
    "\n```sh\npython scripts/demo.py\n```\n", encoding="utf-8")
(fenced / "scripts/demo.py").write_text('print("ready")\n', encoding="utf-8")
shutil.copytree(fenced, work / "fenced-missing")
(work / "fenced-missing/scripts/demo.py").unlink()
print("Prepared six cases in ../skill-pack-case-study")
'@ | python -B -
```

两个 `fenced-*` 目录是最小构造示例，用来复现实际 `readme-trial` 试用中观察到的边界。
你无需另外安装该技能。

### 2. 运行检查，核对每个退出码

仍在同一个源码根目录运行。这里用原始源码中的完整检查器检查各个副本，
包括已经删除自身检查脚本的副本。不会执行 `demo.py`。
报告保存在输入文件夹旁边，不写入被检查的技能包。

```powershell
@'
from pathlib import Path
import json
import subprocess
import sys

work = Path("../skill-pack-case-study")
checker = "skills/skill-pack-check/scripts/check.py"
cases = [("intact", 0, []), ("missing-script", 1, ["MISSING_FILE"]),
         ("broken-reference", 1, ["MISSING_FILE"]),
         ("missing-entry", 2, ["INPUT_INVALID"]),
         ("fenced-intact", 0, []), ("fenced-missing", 0, [])]
for name, expected_exit, expected_codes in cases:
    result = subprocess.run([sys.executable, "-B", checker, str(work / name)],
                            cwd=Path.cwd(), capture_output=True)
    (work / (name + ".json")).write_bytes(result.stdout)
    (work / (name + ".stderr.txt")).write_bytes(result.stderr)
    report = json.loads(result.stdout)
    codes = [item["code"] for item in report["issues"]]
    unchecked = sorted({item["code"] for item in report["not_checked"]})
    print(name, "exit=" + str(result.returncode), report["status"],
          "issues=" + str(codes), "not_checked=" + str(unchecked))
    assert result.returncode == expected_exit and codes == expected_codes
    assert not result.stderr
    if name.startswith("fenced-"):
        assert "FENCED_CODE" in unchecked
assert not (work / "fenced-missing/scripts/demo.py").exists()
print("All six outcomes matched; the fenced-only missing script still passed.")
'@ | python -B -
```

| 案例 | 预期检查器退出码 | JSON 报告中的诊断 |
| --- | --- | --- |
| `intact` | `0` | `clear_within_scope`，`issues` 为空 |
| `missing-script` | `1` | `MISSING_FILE`，目标为 `scripts/check.py` |
| `broken-reference` | `1` | `MISSING_FILE`，目标为 `references/absent-guide.md` |
| `missing-entry` | `2` | `INPUT_INVALID`，来源为 `SKILL.md` |
| `fenced-intact` | `0` | `issues` 为空；`not_checked` 包含 `FENCED_CODE` |
| `fenced-missing` | `0` | 结果相同，尽管 `scripts/demo.py` 已不存在 |

当六项预期全部符合时，外层 Python 片段退出码为 `0`。
每次检查器自己的退出码均会打印并进行断言；故意制造的失败也是复现成功。
如果结果不符，请查看保留的 JSON 和 stderr 文件。

## 如何用于自己的技能包

同时阅读 `issues` 和 `not_checked`。对于必需文件，在代码块之外增加受支持的 Markdown 链接，
或像 `scripts/demo.py` 这样仅包含路径的行内引用。
命令示例可以保留，但不能把它们当成已经检查过的文件清单。
详见[精确检查范围](../skills/skill-pack-check/references/scope.md)。

这个案例验证了部分静态文件检查，不证明实际执行、依赖完整、宿主兼容或安全性。
输入副本与报告会保留供检查；不会安装或发布任何技能。
