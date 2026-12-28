# Contributing

Report a reproducible problem with the [compatibility template](.github/ISSUE_TEMPLATE/compatibility.md). Use the [upstream guide](https://github.com/ikemen-engine/Ikemen-GO/blob/develop/CONTRIBUTING.md) for engine issues. Check existing discussions before opening a duplicate.

Run the suite with Python 3.10 or newer.

    python3 -m unittest discover -s tests -v

With Node.js 18 or newer installed, the Python suite also compares browser-worker results to CLI reports using synthetic folders. Keep the two scanners in sync. For changes to the visual decoder, also run the synthetic pixel tests.

    node tests/sprites.cjs

The optional verification tests run when cryptography is installed. Use synthetic fixtures and include a passing case, a failing case and an explanation of any possible false positives. Keep the default scan local and read-only. Signing must remain optional. Do not contribute game binaries, private keys or third-party fighters.

## Publish the browser scanner

The protected GitHub Pages environment accepts deployments from `main`. After publishing a release, run **Publish FightCheck scanner** from **Actions** on `main`, or use `gh workflow run pages.yml --ref main`. The workflow tests the scanner, fetches the matching release’s video and HTML, checks the video hash and requires the rebuilt HTML to match the release byte for byte. A preloaded review containing fighter archives must never be deployed.

To reproduce the scanner before release, run `python3 -m tools.build_pages Genpaku-Before-After.mp4` with the approved comparison recording. Attach the resulting `public/index.html` as `FightCheck.html`. Verify the public scanner, both tutorial routes and offline folder imports after deployment.
