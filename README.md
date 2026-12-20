# Blockchain Technologies 1 — Assignment 1

Bitcoin-style mining: own SHA-256, Merkle tree, Proof of Work, verification.

> ⚠️ **WARNING: learning project only.** The code is simplified and has not been audited.
> Never use it for real data or real money.

**Author:** Dossymzhan Rashadinov · **Branch:** `assignment-1` · **Language:** Python 3.8+

## Hash algorithm
SHA-256 (FIPS 180-4), written from scratch in `mysha256/sha256.py` (padding, rotations, 64 rounds).
No `hashlib` or other crypto modules are used.

## Structure
```
mysha256/      hash library (separate package)
  sha256.py    SHA-256 by hand
bc/            blockchain, imports `mysha256`
  merkle.py    Merkle tree + proof
  block.py     header, block hash, genesis, mining (Proof of Work)
  storage.py   shared JSON file (load/save)
  verify.py    verification of the whole chain
main.py        console client
demo_avalanche.py   avalanche effect demo
tests/test_all.py   unit tests (hash, Merkle, mining, verification, storage)
```

## How to run
```
python main.py Miner1 chain.json      # window 1
python main.py Miner2 chain.json      # window 2 (same file)
python -m unittest discover -s tests -v
python demo_avalanche.py
```
The client re-reads the file before every command, so blocks mined in another window are visible.

## Rules
- Header: number | time | previous hash | Merkle root | miner | nonce. Block hash = SHA-256(header).
- Leaves of the Merkle tree = hashes of records; pair = hash(left_hex + right_hex); odd level repeats the last hash.
- Proof of Work: nonce from 0 upward until the hash starts with `00`.
- Reward record `reward -> MinerName: 50` is always first in a block.

## Known limits
- No signatures, accounts or balances (Assignment 2); no network.
- Two clients must not press "Mine" at the same moment (no file locking).
- Difficulty is fixed (`00`); an attacker could re-mine all later blocks cheaply — real Bitcoin is protected by huge total work.
- Not constant-time, not optimised, not audited.
