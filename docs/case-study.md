[English](case-study.md) · [简体中文](case-study.zh-CN.md)

# Case study: check a skill before sharing its folder

Skill Pack Check catches missing files when their references use supported syntax.
A passing check does **not** prove that the skill can run. This walkthrough shows
both outcomes with disposable copies and retains the JSON reports.

## What the real trial established

On 2026-12-02, a Windows / Python 3.12.7 CLI trial used revision
`0982fc8322d04cc45b66349a43ac677c8caa632b`. Twelve input cases matched the
documented scope; an independent rerun reached the same results.

| Input or change | Actual exit | Observed result |
| --- | --- | --- |
| Complete bundled skill and a complete `readme-trial` skill | `0` | `clear_within_scope`, `issues: []`; some content remained unchecked |
| Delete bundled `scripts/check.py` or `references/scope.md` | `1` | `MISSING_FILE`, pointing to the missing file |
| Add broken Markdown links or supported inline paths | `1` | `MISSING_FILE`, pointing to each broken reference |
| Link to an existing file outside the package | `1` | `OUTSIDE_PACKAGE`; existence does not make it portable |
| Delete `SKILL.md` | `2` | `INPUT_INVALID`; this is an input error |
| Delete `readme-trial`'s script referenced only in fenced commands | `0` | `issues: []`; `FENCED_CODE` remained in `not_checked` |

The last result follows the declared scope: fenced code blocks are not parsed
for dependencies. The missing script cannot run, even though this static check
passes. The trial did not execute skill commands or validate host integration.
These are recorded observations, not a guarantee for later versions or inputs.

## Reproduce with new copies

Use Python 3.11+, Git and PowerShell. From an empty working directory, obtain
this fixed source commit. Network access is needed only for the clone; the checks
below run locally without installing third-party dependencies.

```powershell
git clone https://github.com/LeeJUNhao791/skill-pack-check.git skill-pack-check-case-source
if ($LASTEXITCODE -ne 0) { throw "Clone failed" }
Set-Location skill-pack-check-case-source
git checkout --detach 0982fc8322d04cc45b66349a43ac677c8caa632b
if ($LASTEXITCODE -ne 0) { throw "Checkout failed" }
```

Stay in this pinned source root for both steps below. The current case pages may
be newer than this commit; use the commands on this page. For other distributions,
see the [preview instructions](public-preview.md).

### 1. Prepare independent cases

This creates a new sibling folder, `../skill-pack-case-study`. It refuses to reuse
an existing folder. For another run, use a fresh source location or rename that
previous output folder first. Only disposable copies are changed.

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

The two `fenced-*` folders are minimal constructed examples of the observed
`readme-trial` limitation. They do not require a separately installed skill.

### 2. Run the checker and inspect each exit

Stay in the same source root. This runs the intact source checker against each
copy, including the copy whose own checker was deleted. It never runs `demo.py`.
Reports are saved beside the input folders, outside the checked packages.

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

| Case | Expected checker exit | Diagnostic in its JSON report |
| --- | --- | --- |
| `intact` | `0` | `clear_within_scope`, empty `issues` |
| `missing-script` | `1` | `MISSING_FILE`, target `scripts/check.py` |
| `broken-reference` | `1` | `MISSING_FILE`, target `references/absent-guide.md` |
| `missing-entry` | `2` | `INPUT_INVALID`, source `SKILL.md` |
| `fenced-intact` | `0` | Empty `issues`; `FENCED_CODE` in `not_checked` |
| `fenced-missing` | `0` | Same result, although `scripts/demo.py` no longer exists |

The outer Python snippet exits `0` if all six expectations match. The individual
checker exits are printed and asserted; the intentionally failing cases are
successful reproductions. On a mismatch, inspect the saved JSON and stderr files.

## Use the result when reviewing your own package

Read both `issues` and `not_checked`. For required files, add a supported Markdown
link or a path-only inline reference such as `scripts/demo.py` outside a code
block. Keep command examples too, but do not treat them as a checked file list.
See the [exact scope](../skills/skill-pack-check/references/scope.md).

This example verifies selected static file checks. It does not prove execution,
complete dependencies, host compatibility, or safety. The copied inputs and
reports remain available for inspection; no skill is installed or published.
