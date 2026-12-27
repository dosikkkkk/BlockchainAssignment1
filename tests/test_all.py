import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from mysha256 import sha256_hex
from bc.merkle import merkle_root, merkle_proof, verify_proof


class TestHash(unittest.TestCase):
    def test_empty(self):
        self.assertEqual(sha256_hex(""), "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855")

    def test_abc(self):
        self.assertEqual(sha256_hex("abc"), "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad")

    def test_two_blocks(self):
        self.assertEqual(sha256_hex("abcdbcdecdefdefgefghfghighijhijkijkljklmklmnlmnomnopnopq"),
                         "248d6a61d20638b8e5c026930c3e6039a33ce45964ff2167f6ecedd419db06c1")

    def test_deterministic(self):
        self.assertEqual(sha256_hex("x" * 1000), sha256_hex("x" * 1000))


class TestMerkle(unittest.TestCase):
    def test_two(self):
        self.assertEqual(merkle_root(["a", "b"]), "62af5c3cb8da3e4f25061e829ebeea5c7513c54949115b1acc225930a90154da")

    def test_single(self):
        self.assertEqual(merkle_root(["a"]), sha256_hex("a"))

    def test_odd(self):
        h = sha256_hex
        expected = h(h(h("a") + h("b")) + h(h("c") + h("c")))
        self.assertEqual(merkle_root(["a", "b", "c"]), expected)

    def test_proof(self):
        recs = ["r1", "r2", "r3", "r4", "r5"]
        root = merkle_root(recs)
        for i, r in enumerate(recs):
            self.assertTrue(verify_proof(r, merkle_proof(recs, i), root))
        self.assertFalse(verify_proof("fake", merkle_proof(recs, 0), root))


if __name__ == "__main__":
    unittest.main()
