"""UTXO set and transaction rules. The same code checks new and old transactions."""
from mysignature import verify

from . import address as addr
from .tx import tx_id, signing_text, FAUCET_AMOUNT, REWARD_AMOUNT, GENESIS_STAKE

USER_TYPES = ("transfer", "stake", "unstake")


class TxError(Exception):
    """The reason why a transaction is rejected."""


class Ledger:
    def __init__(self):
        self.utxo = {}          # (txid, output number) -> output
        self.accounts = set()   # addresses that got coins from genesis or a faucet
        self.faucets = 0
        self.seen_ids = set()

    # ---------- queries ----------
    def outputs_of(self, address, locked):
        return [(ref, o) for ref, o in self.utxo.items()
                if o["address"] == address and o["locked"] == locked]

    def balance(self, address):
        """(available, locked)"""
        return (sum(o["amount"] for _, o in self.outputs_of(address, False)),
                sum(o["amount"] for _, o in self.outputs_of(address, True)))

    def stakes(self):
        result = {}
        for o in self.utxo.values():
            if o["locked"]:
                result[o["address"]] = result.get(o["address"], 0) + o["amount"]
        return result

    def total_coins(self):
        return sum(o["amount"] for o in self.utxo.values())

    # ---------- rules ----------
    def check(self, tx, reserved=()):
        """Raise TxError if tx is not valid. reserved = outputs used by waiting transactions."""
        kind = tx["type"]
        if tx["id"] != tx_id(tx):
            raise TxError("wrong transaction id (the content was changed)")
        if tx["id"] in self.seen_ids:
            raise TxError("this transaction is already in the chain (double spend)")
        if not tx["outputs"]:
            raise TxError("no outputs")
        for o in tx["outputs"]:
            if type(o["amount"]) is not int or o["amount"] <= 0:
                raise TxError("amount must be a positive whole number")
            if type(o["locked"]) is not bool:
                raise TxError("wrong locked mark")
        if kind in ("genesis", "faucet", "reward"):
            self._check_system(tx)
        elif kind in USER_TYPES:
            self._check_user(tx, reserved)
        else:
            raise TxError("unknown transaction type")

    def _check_system(self, tx):
        kind = tx["type"]
        expected = {"genesis": GENESIS_STAKE, "faucet": FAUCET_AMOUNT, "reward": REWARD_AMOUNT}[kind]
        if tx["inputs"] or tx["sender"] or len(tx["outputs"]) != 1:
            raise TxError("%s must have no inputs and one output" % kind)
        o = tx["outputs"][0]
        if o["amount"] != expected or o["locked"] != (kind == "genesis"):
            raise TxError("wrong %s output" % kind)
        if kind == "faucet" and o["address"] in self.accounts:
            raise TxError("this account already has its coins (second faucet)")
        if kind == "reward" and o["address"] not in self.accounts:
            raise TxError("reward for an unknown account")

    def _check_user(self, tx, reserved):
        kind, sender = tx["type"], tx["sender"]
        if not tx["inputs"]:
            raise TxError("no inputs")
        used, total_in, spent_locked = set(), 0, 0
        for item in tx["inputs"]:
            ref = (item["txid"], item["index"])
            if ref in used:
                raise TxError("the same output is used twice (double spend)")
            if ref in reserved:
                raise TxError("output is already used by a waiting transaction (double spend)")
            if ref not in self.utxo:
                raise TxError("input does not exist or is already spent")
            used.add(ref)
            o = self.utxo[ref]
            if o["address"] != sender:
                raise TxError("input does not belong to the sender")
            if o["locked"] and kind != "unstake":
                raise TxError("locked output cannot be spent by a %s" % kind)
            if not o["locked"] and kind == "unstake":
                raise TxError("unstake must spend a locked output")
            total_in += o["amount"]
            if o["locked"]:
                spent_locked += o["amount"]

        message, key = signing_text(tx), addr.to_public_key(sender)
        for item in tx["inputs"]:
            if not item["signature"] or not verify(message, int(item["signature"], 16), key):
                raise TxError("wrong signature")

        if total_in != sum(o["amount"] for o in tx["outputs"]):
            raise TxError("sum of inputs is not equal to sum of outputs")
        for o in tx["outputs"]:
            if o["address"] not in self.accounts:
                raise TxError("receiver is not a confirmed account")
        locked_out = [o for o in tx["outputs"] if o["locked"]]
        if kind == "stake":
            if not locked_out or any(o["address"] != sender for o in tx["outputs"]):
                raise TxError("stake must lock coins of the sender")
        elif locked_out:
            raise TxError("only a stake can create locked outputs")
        if kind == "unstake":
            if any(o["address"] != sender for o in tx["outputs"]):
                raise TxError("unstake must return coins to the sender")
            # count what is left, also without the waiting unstakes
            left = sum(o["amount"] for ref, o in self.utxo.items()
                       if o["locked"] and ref not in reserved and ref not in used)
            if spent_locked and left <= 0:
                raise TxError("no locked coins would remain, nobody could create a block")

    # ---------- changes ----------
    def apply(self, tx):
        """Check tx and update the UTXO set."""
        self.check(tx)
        for item in tx["inputs"]:
            del self.utxo[(item["txid"], item["index"])]
        for number, o in enumerate(tx["outputs"]):
            self.utxo[(tx["id"], number)] = o
        if tx["type"] in ("genesis", "faucet"):
            self.accounts.add(tx["outputs"][0]["address"])
        if tx["type"] == "faucet":
            self.faucets += 1
        self.seen_ids.add(tx["id"])
