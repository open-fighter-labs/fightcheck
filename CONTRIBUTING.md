# Contributing

Report a reproducible problem with the [compatibility template](.github/ISSUE_TEMPLATE/compatibility.md). Use the [upstream guide](https://github.com/ikemen-engine/Ikemen-GO/blob/develop/CONTRIBUTING.md) for engine issues. Check existing discussions before opening a duplicate.

Run the suite with Python 3.10 or newer.

    python3 -m unittest discover -s tests -v

The optional verification tests run when cryptography is installed. Use synthetic fixtures and include a passing case, a failing case and an explanation of any possible false positives. Keep the default scan local and read-only. Signing must remain optional. Do not contribute game binaries, private keys or third-party fighters.
