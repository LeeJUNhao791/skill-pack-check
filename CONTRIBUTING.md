# Contributing

Use Python 3.11 or newer. No dependency installation is required.

1. Describe the portability problem with a minimal, non-sensitive sample skill.
2. Add a regression test in tests/test_check.py and show it failing before the fix.
3. Keep the extraction grammar explicit; update the scope reference if it changes.
4. Run `python -m unittest discover -s tests -v` and the bundled skill self-check.
5. Submit a focused pull request with the test results and any untested platform.

Do not add execution, installation, downloading, telemetry, or broad safety claims.
Do not submit real private skills, credentials, local-machine paths or private logs.
Symlink tests skip when creation is unavailable; report skips honestly.

欢迎中文 issue 和 PR。请用最小公开样例说明问题，附测试结果，不要上传私有技能、
密钥或私人日志。新增规则必须说明支持的语法和未覆盖部分。
