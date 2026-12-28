import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from fightcheck.files import inventory, fingerprint
from fightcheck.verify import verify

try:
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
except ImportError:
    Ed25519PrivateKey = None


@unittest.skipUnless(Ed25519PrivateKey, "optional verification extra")
class VerifyTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.kit = Path(tmp.name)
        self.fighter = self.kit / "demo"
        self.fighter.mkdir()
        (self.fighter / "demo.def").write_text("Example")
        self.evidence = self.kit / "evidence"
        self.evidence.mkdir()
        (self.evidence / "test.log").write_text("Testing")
        files = inventory(self.fighter)
        cert = json.dumps(dict(format="fightcheck/1", fighterFiles=files,
                               buildSha256=fingerprint(files), evidence=inventory(self.evidence))).encode()
        private = Ed25519PrivateKey.generate()
        pub = private.public_key()
        form = PublicFormat.SubjectPublicKeyInfo
        self.pin = hashlib.sha256(pub.public_bytes(Encoding.DER, form)).hexdigest()
        (self.kit / "issuer.pem").write_bytes(pub.public_bytes(Encoding.PEM, form))
        (self.kit / "certificate.json").write_bytes(cert)
        (self.kit / "certificate.sig").write_bytes(private.sign(cert))

    def test_signed_build(self):
        self.assertTrue(verify(self.fighter, self.kit, self.pin)["evidenceChecked"])

    def test_wrong_pin(self):
        with self.assertRaisesRegex(ValueError, "fingerprint"):
            verify(self.fighter, self.kit, "0" * 64)

    def test_tampering(self):
        (self.kit / "certificate.json").write_bytes(b"{}")
        with self.assertRaisesRegex(ValueError, "signature"):
            verify(self.fighter, self.kit, self.pin)

    def test_added_file(self):
        (self.fighter / "extra").touch()
        with self.assertRaisesRegex(ValueError, "Fighter"):
            verify(self.fighter, self.kit, self.pin)

    def test_changed_evidence(self):
        (self.evidence / "test.log").write_text("Changed")
        with self.assertRaisesRegex(ValueError, "Evidence"):
            verify(self.fighter, self.kit, self.pin)
