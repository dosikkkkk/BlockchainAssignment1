"""Proof of Stake: who creates the next block."""
from mysha256 import sha256_hex


def choose_validator(prev_hash, number, stakes):
    """stakes = {address: locked coins} BEFORE the new block."""
    total = sum(stakes.values())
    if total <= 0:
        raise ValueError("no stake in the system")
    seed = int(sha256_hex(prev_hash + str(number)), 16)
    ticket = seed % total
    running = 0
    for address in sorted(stakes):
        running += stakes[address]
        if running > ticket:
            return address
