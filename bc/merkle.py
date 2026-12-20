"""Merkle tree. Uses our own hash function (mysha256)."""
from mysha256 import sha256_hex


def _next_level(level):
    if len(level) % 2 == 1:           # odd number -> repeat the last hash (like Bitcoin)
        level = level + [level[-1]]
    return [sha256_hex(level[i] + level[i + 1]) for i in range(0, len(level), 2)]


def merkle_root(records):
    """Leaves = hashes of records. Returns the root (hex)."""
    if not records:
        raise ValueError("no records")
    level = [sha256_hex(r) for r in records]
    while len(level) > 1:
        level = _next_level(level)
    return level[0]


def merkle_proof(records, index):
    """List of (neighbour_hash, side) from the leaf up to the root.
    side is 'L' if the neighbour is on the left, 'R' if on the right."""
    level = [sha256_hex(r) for r in records]
    proof = []
    while len(level) > 1:
        if len(level) % 2 == 1:
            level = level + [level[-1]]
        if index % 2 == 0:
            proof.append((level[index + 1], "R"))
        else:
            proof.append((level[index - 1], "L"))
        level = [sha256_hex(level[i] + level[i + 1]) for i in range(0, len(level), 2)]
        index //= 2
    return proof


def verify_proof(record, proof, root):
    """Check a record against the root without reading other records."""
    cur = sha256_hex(record)
    for neighbour, side in proof:
        if side == "L":
            cur = sha256_hex(neighbour + cur)
        else:
            cur = sha256_hex(cur + neighbour)
    return cur == root
