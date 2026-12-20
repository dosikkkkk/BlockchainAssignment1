"""Blocks, header hash and Proof of Work."""
import time
from mysha256 import sha256_hex
from .merkle import merkle_root

DIFFICULTY_PREFIX = "00"      # two hex zeros, same for everyone
ZERO_HASH = "0" * 64
REWARD = 50


def header_string(b):
    """Header = number, time, previous hash, Merkle root, miner, mining number."""
    return "|".join([str(b["index"]), str(b["timestamp"]), b["prev_hash"],
                     b["merkle_root"], b["miner"], str(b["nonce"])])


def block_hash(b):
    return sha256_hex(header_string(b))


def make_genesis(message="Genesis: Blockchain Technologies 1"):
    b = {"index": 0, "timestamp": int(time.time()), "prev_hash": ZERO_HASH,
         "merkle_root": merkle_root([message]), "miner": "genesis", "nonce": 0,
         "records": [message]}
    b["hash"] = block_hash(b)
    return b


def mine_block(prev_block, pending, miner):
    """Reward record goes first, then waiting records. Nonce 0,1,2,... until hash starts with 00."""
    records = ["reward -> %s: %d" % (miner, REWARD)] + list(pending)
    b = {"index": prev_block["index"] + 1, "timestamp": int(time.time()),
         "prev_hash": prev_block["hash"], "merkle_root": merkle_root(records),
         "miner": miner, "nonce": 0, "records": records}
    while True:
        h = block_hash(b)
        if h.startswith(DIFFICULTY_PREFIX):
            b["hash"] = h
            return b
        b["nonce"] += 1
