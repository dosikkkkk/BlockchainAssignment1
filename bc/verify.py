"""Verification of the whole chain from the genesis block."""
from .block import block_hash, ZERO_HASH, DIFFICULTY_PREFIX
from .merkle import merkle_root


def verify_chain(blocks):
    """Return (True, 'Blockchain is valid') or (False, 'Block N: reason')."""
    if not blocks:
        return False, "Chain is empty"
    for i, b in enumerate(blocks):
        try:
            if b["index"] != i:
                return False, "Block %d: wrong block number" % i
            expected_prev = ZERO_HASH if i == 0 else blocks[i - 1]["hash"]
            if b["prev_hash"] != expected_prev:
                return False, "Block %d: wrong previous hash" % i
            if not b["records"] or merkle_root(b["records"]) != b["merkle_root"]:
                return False, "Block %d: wrong Merkle root" % i
            if block_hash(b) != b["hash"]:
                return False, "Block %d: wrong block hash" % i
            if i > 0 and not b["hash"].startswith(DIFFICULTY_PREFIX):
                return False, "Block %d: Proof of Work is not valid" % i
        except (KeyError, TypeError):
            return False, "Block %d: damaged block" % i
    return True, "Blockchain is valid"
