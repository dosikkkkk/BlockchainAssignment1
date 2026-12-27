import copy
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from myrsa import generate_keys, encrypt, decrypt, apply_key
from myrsa.numbers import is_probable_prime, mod_inverse, mod_pow
from mysignature import sign, verify
from bc.ledger import TxError
from bc.node import Node
from bc.pos import choose_validator
from bc.tx import make_tx, output
from bc.verify import replay, verify_chain
from mysha256 import sha256_hex
import attacks


class TestRSA(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.public, cls.private = generate_keys(512)
        cls.public2, cls.private2 = generate_keys(512)

    def test_small_example(self):
        self.assertEqual(apply_key(65, (3233, 17)), 2790)
        self.assertEqual(apply_key(2790, (3233, 2753)), 65)

    def test_maths(self):
        self.assertEqual(mod_pow(4, 13, 497), 445)
        self.assertEqual(mod_inverse(17, 3120), 2753)
        self.assertTrue(is_probable_prime(2 ** 61 - 1))
        self.assertFalse(is_probable_prime(561))          # Carmichael number
        self.assertFalse(is_probable_prime(1000003 * 1000033))

    def test_keys(self):
        self.assertNotEqual(self.public, self.public2)
        self.assertEqual(self.public[0].bit_length(), 512)

    def test_long_text(self):
        text = "\x00 Сәлем, long message! " * 20
        self.assertEqual(decrypt(encrypt(text, self.public), self.private), text)

    def test_wrong_key(self):
        cipher = encrypt("secret", self.public)
        try:
            self.assertNotEqual(decrypt(cipher, self.private2), "secret")
        except ValueError:
            pass

    def test_signature_cases(self):
        s = sign("pay 30", self.private)
        self.assertTrue(verify("pay 30", s, self.public))
        self.assertFalse(verify("pay 31", s, self.public))
        self.assertFalse(verify("pay 30", s, self.public2))


class Base(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.node = Node(os.path.join(folder.name, "chain.json"),
                         os.path.join(folder.name, "wallet.json"), bits=512)
        self.node.create_chain("Victor")
        self.node.create_account("Alice")
        self.node.create_account("Bob")
        self.node.create_block()

    def address(self, name):
        return self.node.find(self.node.load(), name)

    def ledger(self):
        return replay(self.node.load()["blocks"])

    def balance(self, name):
        return self.ledger().balance(self.address(name))

    def tx(self, sender, outputs, refs, kind="transfer", signer=None):
        key = self.node.private_key(self.address(signer or sender))
        return make_tx(kind, outputs, self.address(sender), refs, "", key)

    def ref(self, name, locked=False):
        return self.ledger().outputs_of(self.address(name), locked)[0][0]

    def rejected(self, tx, reason, reserved=()):
        with self.assertRaisesRegex(TxError, reason):
            self.ledger().check(tx, reserved)


class TestTransactions(Base):
    def test_demo_balances(self):
        self.assertEqual(self.balance("Victor"), (10, 50))
        self.node.send("Alice", "Bob", 30)
        self.node.create_block()
        self.assertEqual(self.balance("Alice"), (70, 0))
        self.assertEqual(self.balance("Bob"), (130, 0))
        self.assertEqual(self.balance("Victor"), (20, 50))
        with self.assertRaisesRegex(TxError, "not enough"):
            self.node.send("Alice", "Bob", 500)
        self.node.stake("Bob", 50)
        self.node.create_block()
        with self.assertRaisesRegex(TxError, "not enough"):
            self.node.send("Bob", "Alice", 130)

    def test_waiting_double_spend(self):
        self.node.send("Alice", "Bob", 30)
        with self.assertRaises(TxError):
            self.node.send("Alice", "Bob", 30)

    def test_rules(self):
        bob, alice = self.address("Bob"), self.address("Alice")
        ref = self.ref("Alice")
        good = [output(bob, 100)]
        self.rejected(self.tx("Alice", good, [("00" * 32, 0)]), "does not exist")
        self.rejected(self.tx("Alice", [output(bob, 200)], [ref, ref]), "twice")
        self.rejected(self.tx("Alice", good, [ref]), "waiting", reserved={ref})
        self.rejected(self.tx("Bob", [output(alice, 100)], [ref]), "does not belong")
        self.rejected(self.tx("Alice", good, [ref], signer="Bob"), "wrong signature")
        for bad in (0, -5, 1.5, True):
            self.rejected(self.tx("Alice", [output(bob, bad)], [ref]), "positive whole")
        self.rejected(self.tx("Alice", [output(bob, 99)], [ref]), "not equal")
        self.rejected(self.tx("Victor", [output(bob, 50)], [self.ref("Victor", True)]), "locked")

    def test_last_unstake(self):
        with self.assertRaisesRegex(TxError, "no locked coins"):
            self.node.unstake("Victor", self.ref("Victor", True))

    def test_unstake(self):
        self.node.stake("Alice", 40)
        self.node.create_block()
        self.node.unstake("Alice", self.ref("Alice", True))
        with self.assertRaisesRegex(TxError, "no locked coins"):
            self.node.unstake("Victor", self.ref("Victor", True))
        self.node.create_block()
        self.assertEqual(self.balance("Alice")[1], 0)


class TestProofOfStake(Base):
    def test_choice(self):
        stakes = {"c": 20, "a": 50, "b": 30}
        for number in range(30):
            ticket = int(sha256_hex("prev" + str(number)), 16) % 100
            expected = "a" if ticket < 50 else "b" if ticket < 80 else "c"
            self.assertEqual(choose_validator("prev", number, stakes), expected)

    def test_both_chosen(self):
        self.node.stake("Bob", 50)
        self.node.create_block()
        seen = {self.node.create_block()[0]["validator"] for _ in range(20)}
        self.assertEqual(seen, {self.address("Victor"), self.address("Bob")})

    def test_no_key(self):
        other = Node(self.node.chain_path, self.node.wallet_path + ".other", bits=512)
        with self.assertRaisesRegex(TxError, "turn of Victor"):
            other.create_block()


class TestVerification(Base):
    def setUp(self):
        super().setUp()
        self.node.send("Alice", "Bob", 30)
        self.node.create_block()
        self.data = self.node.load()

    def test_valid(self):
        self.assertEqual(verify_chain(self.data["blocks"]), (True, "Blockchain is valid"))

    def test_attacks(self):
        reasons = {"changed amount": "wrong signature", "double spend": "double spend",
                   "forged signature": "wrong signature", "wrong validator": "wrong validator"}
        for title, attack in attacks.ATTACKS:
            data = copy.deepcopy(self.data)
            attack(data, self.node)
            ok, message = verify_chain(data["blocks"])
            self.assertFalse(ok, title)
            self.assertIn(reasons[title], message, title)

    def test_changed_block_signature(self):
        self.data["blocks"][2]["signature"] = "1234"
        self.assertEqual(verify_chain(self.data["blocks"]),
                         (False, "Block 2: wrong block signature"))

    def test_damaged(self):
        del self.data["blocks"][1]["transactions"][0]["outputs"]
        self.assertFalse(verify_chain(self.data["blocks"])[0])


if __name__ == "__main__":
    unittest.main()
