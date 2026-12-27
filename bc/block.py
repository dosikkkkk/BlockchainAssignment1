"""Block header, hash and signature (Proof of Stake, no mining)."""
import time

from mysha256 import sha256_hex
from mysignature import sign

from .merkle import merkle_root
from .tx import canonical

ZERO_HASH = "0" * 64


def records(transactions):
    """Merkle leaves: every transaction as text, including signatures."""
    return [canonical(t) for t in transactions]


def header_string(b):
    """Header without the signature."""
    return "|".join([str(b["index"]), str(b["timestamp"]), b["prev_hash"],
                     b["merkle_root"], b["validator"]])


def block_hash(b):
    return sha256_hex(header_string(b))


def make_block(index, prev_hash, validator, transactions, private_key=None):
    b = {"index": index, "timestamp": int(time.time()), "prev_hash": prev_hash,
         "merkle_root": merkle_root(records(transactions)), "validator": validator,
         "transactions": transactions, "signature": ""}
    b["hash"] = block_hash(b)
    if private_key is not None:
        b["signature"] = "%x" % sign(b["hash"], private_key)
    return b
