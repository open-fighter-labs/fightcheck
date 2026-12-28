# Optional verification

Scan and play work without certification. There is no account, upload, registry, score requirement or automated trust decision.

Install the optional dependency from a checkout in a virtual environment and use a public-key fingerprint obtained from a trusted channel independently of the downloaded kit.

    python3 -m pip install '.[verify]'
    fightcheck verify ./chars/demo --kit ./signed-kit --issuer-sha256 "$TRUSTED_PIN"

Verification checks the supplied issuer key, the detached signature and the exact inventory. An added, changed or removed file fails verification. A valid signature binds the file inventory to the pinned key. It does not independently prove the tests were run, confirm the creator's identity, or establish safety or balance.

For a worked example, see [Tavi Rook's certification and verification steps](tutorials/tavi.md#6-certify-the-tested-release). The project issues the certificate after reviewing the evidence. A standalone scan never requires an issuer or a signature.

## Issuer format

- Place an Ed25519 public key in issuer.pem. The trusted pin is SHA-256 of its DER SubjectPublicKeyInfo encoding, as hexadecimal.
- A UTF-8 certificate.json contains format "fightcheck/1", fighterFiles and buildSha256. Copy the scan's files map to fighterFiles. It maps relative filenames with forward slashes to lowercase SHA-256 of file bytes. The build digest uses UTF-8 JSON of that map with sorted keys, no spaces and no ASCII escaping. See fightcheck/files.py.
- If evidence is present, it must match the complete kit/evidence directory using the same inventory format. Include the tested engine, opponent and exact scope in the signed material. Empty directories do not affect identity. Symlinks are refused.
- Sign the exact certificate.json bytes externally with Ed25519. Put the 64 raw signature bytes in certificate.sig. Keep private keys outside the kit. FightCheck does not issue credentials.
- The earlier arin-runtime-check/1 format is also accepted and requires the evidence inventory. Verification covers the fighter and evidence files. It never runs or vouches for a bundled verifier, executable, HTML page or README.
