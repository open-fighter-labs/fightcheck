"""Optional detached Ed25519 verification. The caller supplies the trusted pin."""

import hashlib
import json

from .files import fingerprint, inventory


def verify(folder, kit, pin):
    try:
        from cryptography.exceptions import InvalidSignature
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
        from cryptography.hazmat.primitives.serialization import (
            Encoding, PublicFormat, load_pem_public_key,
        )
    except ImportError as exc:
        raise ValueError("Install the optional fightcheck[verify] dependency") from exc

    def read(name, limit):
        path = kit / name
        if path.is_symlink() or not path.is_file() or path.stat().st_size > limit:
            raise ValueError(f"Invalid certificate component {name}")
        return path.read_bytes()

    public = load_pem_public_key(read("issuer.pem", 8192))
    if not isinstance(public, Ed25519PublicKey):
        raise ValueError("Expected an Ed25519 public key")
    der = public.public_bytes(Encoding.DER, PublicFormat.SubjectPublicKeyInfo)
    if hashlib.sha256(der).hexdigest() != pin.lower():
        raise ValueError("Issuer fingerprint mismatch")
    data = read("certificate.json", 8 * 1024 * 1024)
    try:
        public.verify(read("certificate.sig", 64), data)
    except InvalidSignature as exc:
        raise ValueError("Invalid certificate signature") from exc
    cert = json.loads(data)
    if not isinstance(cert, dict) or cert.get("format") not in (
        "fightcheck/1", "arin-runtime-check/1"
    ):
        raise ValueError("Unsupported certificate format")
    files = inventory(folder)
    if not files or files != cert.get("fighterFiles") or fingerprint(files) != cert.get("buildSha256"):
        raise ValueError("Fighter files changed, added or missing")
    if "evidence" in cert or cert["format"] == "arin-runtime-check/1":
        if inventory(kit / "evidence") != cert.get("evidence"):
            raise ValueError("Evidence files changed, added or missing")
    return {"signature": "verified", "buildSha256": fingerprint(files),
            "issuerSha256": pin.lower(), "evidenceChecked": "evidence" in cert}
