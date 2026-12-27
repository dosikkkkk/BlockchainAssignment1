"""Transactions: id, signature and building."""
import json
import time

from mysha256 import sha256_hex
from mysignature import sign

FAUCET_AMOUNT = 100
REWARD_AMOUNT = 10
GENESIS_STAKE = 50


def canonical(obj):
    """Always the same text for the same data."""
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def signing_text(tx):
    """All fields except the id and the signatures."""
    return canonical({
        "type": tx["type"],
        "sender": tx["sender"],
        "inputs": [[i["txid"], i["index"]] for i in tx["inputs"]],
        "outputs": tx["outputs"],
        "note": tx["note"],
        "timestamp": tx["timestamp"],
    })


def tx_id(tx):
    return sha256_hex(signing_text(tx))


def output(address, amount, locked=False):
    return {"address": address, "amount": amount, "locked": locked}


def make_tx(kind, outputs, sender="", refs=(), note="", private_key=None):
    """Build a transaction; sign every input if a private key is given."""
    tx = {"type": kind, "sender": sender,
          "inputs": [{"txid": t, "index": i, "signature": ""} for t, i in refs],
          "outputs": outputs, "note": note, "timestamp": int(time.time())}
    tx["id"] = tx_id(tx)
    if private_key is not None:
        signature = "%x" % sign(signing_text(tx), private_key)
        for item in tx["inputs"]:
            item["signature"] = signature
    return tx
