# Skill Pack Check implementation plan

Goal: independently usable read-only package-boundary checker with explicit limits.

1. Write contract tests and static fixtures in tests/; verify initial failure before
   adding the helper. Fixtures assert outcome codes, reference source, and the
   difference between copied-contained and repository-shared resources.
2. Implement skills/skill-pack-check/scripts/check.py with bounded frontmatter,
   explicit Markdown extraction, containment checks and JSON/Markdown reporting;
   run `python -m unittest discover -s tests -v` until all contracts pass.
3. Add the self-contained SKILL.md, scope reference, bilingual README, MIT license,
   community documents and Windows/Linux Python 3.11 CI. Check the shipped skill,
   copy it to a temporary directory and rerun the copied helper there.
4. Record exact local commands/results in ignored _validation evidence. Run the
   full tests, compile check, diff whitespace check and stage only project files;
   create a local main commit. Remote creation/push/release waits for independent
   root review. No authentication changes.
