import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from mysha256 import sha256_hex
from bc.merkle import merkle_root, merkle_proof, verify_proof
from bc.block import make_genesis, mine_block
from bc.verify import verify_chain
from bc import storage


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


def build_chain(n=3):
    chain = [make_genesis()]
    for i in range(n):
        chain.append(mine_block(chain[-1], ["Alice -> Bob: %d" % i], "Miner1"))
    return chain


class TestChain(unittest.TestCase):
    def test_mining_prefix(self):
        for b in build_chain()[1:]:
            self.assertTrue(b["hash"].startswith("00"))
            self.assertEqual(b["records"][0], "reward -> Miner1: 50")

    def test_valid(self):
        self.assertEqual(verify_chain(build_chain()), (True, "Blockchain is valid"))

    def test_changed_record(self):
        c = build_chain()
        c[2]["records"][1] = "Alice -> Bob: 9999"
        self.assertEqual(verify_chain(c), (False, "Block 2: wrong Merkle root"))

    def test_changed_header(self):
        c = build_chain()
        c[1]["miner"] = "Evil"
        self.assertEqual(verify_chain(c), (False, "Block 1: wrong block hash"))

    def test_broken_link(self):
        c = build_chain()
        c[2]["prev_hash"] = "f" * 64
        self.assertEqual(verify_chain(c)[0], False)

    def test_storage(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "chain.json")
            data = storage.load(p)
            data["pending"].append("A -> B: 1")
            storage.save(p, data)
            self.assertEqual(storage.load(p)["pending"], ["A -> B: 1"])
            self.assertEqual(len(storage.load(p)["blocks"]), 1)


if __name__ == "__main__":
    unittest.main()
