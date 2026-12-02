# Source preview v0.1.0-preview.1

Requires Python 3.11+. Download the source ZIP or the skill ZIP plus SHA256SUMS
from this repository's v0.1.0-preview.1 prerelease. These are source distributions;
no package manager installation is required. Keep the complete extracted folder.
The skill ZIP includes its own SKILL.md, references, helper and license.

## Verify and extract (PowerShell)

Run `Get-FileHash -Algorithm SHA256 ./skill-pack-check-source.zip` (or skill-pack-check-skill.zip) and
compare the result with the corresponding SHA256SUMS entry before extraction.
Use `Expand-Archive ./skill-pack-check-source.zip ./source-preview` or
`Expand-Archive ./skill-pack-check-skill.zip ./skill-preview`, choosing a fresh destination.
Source files are under `source-preview/skill-pack-check/`; the standalone skill is under
`skill-preview/skill-pack-check/`. Do not install globally to try the helpers.

## Build the same distributions

From a Git checkout, use an output directory outside the repository:

```console
git archive --format=zip --prefix=skill-pack-check/ --output=../skill-pack-check-source.zip v0.1.0-preview.1
git archive --format=zip --prefix=skill-pack-check/ --output=../skill-pack-check-skill.zip v0.1.0-preview.1:skills/skill-pack-check
```

The release manifest records the full commit, both archive hashes, file names and
per-file SHA-256 values. Checksums identify bytes; they do not establish origin.
Existing worktree changes, ignored files and local evidence are excluded because
archives are made from the committed Git objects.

## Scope

Only documented commands and assertions are covered. Real-device acceptance is
not part of this preview. Review commands before executing trusted code.

## Check a portable folder

From the extracted source root:

```console
python skills/skill-pack-check/scripts/check.py skills/skill-pack-check
python skills/skill-pack-check/scripts/check.py tests/fixtures/shared/skill
```

The first command returns 0 with no findings within supported syntax. The
second returns 1 because its reference escapes the selected package. Inspect
`not_checked` as well as findings. For the standalone skill run
`python scripts/check.py .` from its extracted folder. This requires no sibling
repository. Four actual workflow skill folders were checked on 2026-12-02;
all were clear within scope, while fenced/code/remote references remained
explicitly unchecked. Exit 0 is not complete dependency or security validation.

## Recorded real-project trial

On 2026-12-02, the target was EdgeEval-Bench commit
`f0f06f701925ddde666ca02483791f985c3851d3` (v0.1.0-preview.3).
Its documented synthetic baseline/candidate were used; no model/device ran.
The validate, compare and gate commands exited 0. A separate test run at the Git
checkout passed 54 tests. The source trial and test run are distinct evidence.
Local and previously public-downloaded source ZIPs matched SHA-256
`e3edc4a72cd7050dc85b94fdb1e21e3b528bafdc4e382c6d1840edd20f33fe2d`.
These historical results do not automatically validate your next run.
