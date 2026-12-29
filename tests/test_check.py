import json
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch


REPO = Path(__file__).resolve().parents[1]
CLI = REPO / 'skills/skill-pack-check/scripts/check.py'
FIXTURES = Path(__file__).parent / 'fixtures'


class CheckTests(unittest.TestCase):
    def run_check(self, root, *args):
        result = subprocess.run([sys.executable, str(CLI), str(root), *args],
                                text=True, capture_output=True)
        self.assertTrue(result.stdout, result.stderr)
        return result.returncode, json.loads(result.stdout)

    def codes(self, report):
        return {item['code'] for item in report['issues']}

    def test_version_flag(self):
        result = subprocess.run([sys.executable, str(CLI), '--version'],
                                text=True, capture_output=True)
        self.assertEqual((result.returncode, result.stdout.strip(), result.stderr),
                         (0, 'skill-pack-check 0.1.0', ''))

    def test_contained_copy(self):
        with tempfile.TemporaryDirectory() as folder:
            copied = Path(folder) / 'skill'
            shutil.copytree(FIXTURES / 'contained', copied)
            code, report = self.run_check(copied)
            self.assertEqual(code, 0)
            self.assertEqual(report['status'], 'clear_within_scope')
            self.assertEqual(report['checked_references'], 4)
            self.assertEqual(report['issues'], [])

    def test_repo_reference_fails_even_if_original_exists(self):
        code, report = self.run_check(FIXTURES / 'shared/skill')
        self.assertEqual(code, 1)
        self.assertIn('OUTSIDE_PACKAGE', self.codes(report))
        with tempfile.TemporaryDirectory() as folder:
            copied = Path(folder) / 'skill'
            shutil.copytree(FIXTURES / 'shared/skill', copied)
            copied_code, copied_report = self.run_check(copied)
            self.assertEqual(copied_code, 1)
            self.assertEqual(self.codes(copied_report), self.codes(report))

    def test_missing_script(self):
        code, report = self.run_check(FIXTURES / 'missing')
        self.assertEqual(code, 1)
        self.assertIn('MISSING_FILE', self.codes(report))

    def make_skill(self, root, body='', metadata='name: demo\ndescription: Demo skill'):
        (root / 'SKILL.md').write_text(f'---\n{metadata}\n---\n{body}\n', encoding='utf-8')

    def test_metadata_subset(self):
        cases = [('', 'METADATA_REQUIRED'),
                 ('name: x\ndescription: |\n  multiline', 'METADATA_UNSUPPORTED'),
                 ('name: x\nname: y\ndescription: z', 'METADATA_INVALID'),
                 ('name: x\ndescription: [a, b]', 'METADATA_UNSUPPORTED')]
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for metadata, expected in cases:
                with self.subTest(metadata=metadata):
                    self.make_skill(root, metadata=metadata)
                    code, report = self.run_check(root)
                    self.assertEqual(code, 1)
                    self.assertIn(expected, self.codes(report))

    def test_remote_dynamic_anchor_and_fence_not_checked(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            self.make_skill(root, '[web](https://example.com/x)\n[anchor](#intro)\n'
                            '`scripts/$NAME.py`\n```sh\npython scripts/no.py\n```')
            code, report = self.run_check(root)
            self.assertEqual(code, 0)
            self.assertEqual(report['checked_references'], 0)
            self.assertEqual({x['code'] for x in report['not_checked']},
                             {'REMOTE_LINK', 'ANCHOR_ONLY', 'DYNAMIC_PATH', 'FENCED_CODE'})

    def test_absolute_windows_path_rejected_on_every_os(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            self.make_skill(root, '[host](C:/Users/example/file.txt)')
            code, report = self.run_check(root)
            self.assertEqual(code, 1)
            self.assertIn('ABSOLUTE_PATH', self.codes(report))

    def test_symlink_escape(self):
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder)
            root = base / 'skill'
            root.mkdir()
            outside = base / 'outside.md'
            outside.write_text('outside', encoding='utf-8')
            try:
                (root / 'escape.md').symlink_to(outside)
            except OSError as error:
                self.skipTest(f'Symlink creation unavailable: {error}')
            self.make_skill(root, '[escape](escape.md)')
            code, report = self.run_check(root)
            self.assertEqual(code, 1)
            self.assertIn('OUTSIDE_PACKAGE', self.codes(report))

    def test_invalid_input_and_bad_utf8_are_exit_two(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for candidate in [root / 'absent', root]:
                code, report = self.run_check(candidate)
                self.assertEqual(code, 2)
                self.assertEqual(report['status'], 'input_error')
            (root / 'SKILL.md').write_bytes(b'\xff')
            code, report = self.run_check(root)
            self.assertEqual(code, 2)
            self.assertIn('READ_ERROR', self.codes(report))

    def test_entrypoint_filename_case_is_exact(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / 'skill.md').write_text('---\nname: x\ndescription: x\n---', encoding='utf-8')
            code, report = self.run_check(root)
            self.assertEqual(code, 2)
            self.assertIn('INPUT_INVALID', self.codes(report))

    def test_non_regular_markdown_is_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            self.make_skill(root)
            (root / 'notes.md').write_text('Not a regular file in this test.', encoding='utf-8')
            original_is_file = Path.is_file
            checker = runpy.run_path(str(CLI))['check']
            with patch.object(Path, 'is_file', lambda path: path.name != 'notes.md'
                              and original_is_file(path)):
                report, code = checker(root)
            self.assertEqual(code, 1)
            self.assertIn('NOT_FILE', self.codes(report))

    @unittest.skipUnless(hasattr(os, 'mkfifo'), 'POSIX FIFO creation is unavailable on Windows')
    def test_fifo_markdown_is_rejected_without_reading(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            self.make_skill(root)
            os.mkfifo(root / 'notes.md')
            result = subprocess.run([sys.executable, str(CLI), str(root)],
                                    text=True, capture_output=True, timeout=5)
            self.assertEqual(result.returncode, 1, result.stderr)
            report = json.loads(result.stdout)
            self.assertIn('NOT_FILE', self.codes(report))
            self.assertEqual(report['issues'][0]['source'], 'notes.md')

    @unittest.skipUnless(hasattr(os, 'mkfifo'), 'POSIX FIFO creation is unavailable on Windows')
    def test_fifo_entrypoint_is_rejected_without_reading(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            os.mkfifo(root / 'SKILL.md')
            result = subprocess.run([sys.executable, str(CLI), str(root)],
                                    text=True, capture_output=True, timeout=5)
            self.assertEqual(result.returncode, 2, result.stderr)
            self.assertIn('INPUT_INVALID', self.codes(json.loads(result.stdout)))

    def test_skill_entrypoint_must_not_be_a_symlink(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / 'actual.md').write_text('---\nname: x\ndescription: x\n---', encoding='utf-8')
            try:
                (root / 'SKILL.md').symlink_to(root / 'actual.md')
            except OSError as error:
                self.skipTest(f'Symlink creation unavailable: {error}')
            code, report = self.run_check(root)
            self.assertEqual(code, 2)
            self.assertIn('INPUT_INVALID', self.codes(report))

    @unittest.skipUnless(os.name == 'nt', 'Windows junction test')
    def test_windows_junction_escape_is_not_traversed(self):
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder)
            root = base / 'skill'
            outside = base / 'outside'
            root.mkdir()
            outside.mkdir()
            self.make_skill(root)
            (outside / 'private.md').write_bytes(b'\xff')
            result = subprocess.run(['cmd', '/c', 'mklink', '/J',
                                     str(root / 'junction'), str(outside)], capture_output=True)
            if result.returncode:
                self.skipTest('Junction creation unavailable')
            code, report = self.run_check(root)
            self.assertEqual(code, 1)
            self.assertEqual(self.codes(report), {'OUTSIDE_PACKAGE'})

    def test_inline_command_is_not_a_path(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            self.make_skill(root, '`scripts/run.py --dry-run`')
            code, report = self.run_check(root)
            self.assertEqual(code, 0)
            self.assertEqual(report['checked_references'], 0)
            self.assertEqual(report['not_checked'][0]['code'], 'INLINE_CODE')

    @unittest.skipUnless(os.name == 'nt', 'Windows junction test')
    def test_internal_junction_is_not_traversed(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            self.make_skill(root)
            docs = root / 'docs'
            docs.mkdir()
            (docs / 'guide.md').write_text('[file](file.txt)', encoding='utf-8')
            (docs / 'file.txt').write_text('fixture', encoding='utf-8')
            result = subprocess.run(['cmd', '/c', 'mklink', '/J',
                                     str(root / 'alias'), str(docs)], capture_output=True)
            if result.returncode:
                self.skipTest('Junction creation unavailable')
            code, report = self.run_check(root)
            self.assertEqual(code, 0)
            self.assertEqual(report['checked_references'], 1)
            self.assertIn('SYMLINK_NOT_FOLLOWED',
                          {item['code'] for item in report['not_checked']})

    def test_determinism_and_markdown(self):
        first = subprocess.run([sys.executable, str(CLI), str(FIXTURES / 'missing')],
                               capture_output=True, text=True)
        second = subprocess.run([sys.executable, str(CLI), str(FIXTURES / 'missing')],
                                capture_output=True, text=True)
        self.assertEqual(first.stdout, second.stdout)
        markdown = subprocess.run([sys.executable, str(CLI), str(FIXTURES / 'missing'),
                                   '--format', 'markdown'], capture_output=True, text=True)
        self.assertEqual(markdown.returncode, 1)
        self.assertIn('MISSING_FILE', markdown.stdout)
        self.assertIn('not a security', markdown.stdout)

    def test_shipped_skill_and_copied_helper(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder) / 'skill'
            shutil.copytree(REPO / 'skills/skill-pack-check', root)
            result = subprocess.run([sys.executable, str(root / 'scripts/check.py'), str(root)],
                                    capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertEqual(json.loads(result.stdout)['issues'], [])


if __name__ == '__main__':
    unittest.main()
