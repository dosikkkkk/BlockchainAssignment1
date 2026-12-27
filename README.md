# Blockchain Technologies 1 — Assignment 2

Accounts, RSA signatures, UTXO and Proof of Stake, built on top of Assignment 1.

> ⚠️ **WARNING: learning project only.** Textbook RSA, unencrypted wallet, code not audited.
> Never use it for real data or real money.

**Author:** Dossymzhan Rashadinov · **Branch:** `assignment-2` (the mining version stays in `assignment-1`) · Python 3.8+
AI assistance is described in `PROMPTS.md`.

## How to run
```
python main.py chain.json wallet.json      # window 1 (creates the chain)
python main.py chain.json wallet.json      # window 2 (same files)
python -m unittest discover -s tests -v
python demo_crypto.py                      # encryption and the three signature cases
python experiment.py 100                   # Proof of Stake, stakes 50/30/20
python attacks.py chain.json wallet.json   # four attacks on copies of the chain
```
Do not use a chain file from Assignment 1: the new version starts a new chain.

## Structure
```
mysha256/       SHA-256 (Assignment 1, unchanged)
bc/merkle.py    Merkle tree and proof (Assignment 1, unchanged)
myrsa/          Task 1: modular power, Euclid, Miller-Rabin, RSA
mysignature/    Task 2: sign / verify, imports mysha256 and myrsa
bc/             address, tx, ledger (UTXO rules), pos, block, verify, storage, node
main.py         console client and explorer
```

## Asymmetric algorithm
RSA, 1024-bit modulus, e = 65537, own Miller-Rabin test (40 rounds).
The address is the full public key `e:n` in hex. Built-in `pow(a, b, m)`, `gcd` and crypto modules are not used.
`random.SystemRandom` supplies the random numbers.

The signature is `hash^d mod n`. The 256-bit hash is smaller than n, so nothing is cut off.
With a small n (64-bit version) `hash mod n` would be needed, which is weaker: very many messages
would share one value, and a second message with the same value could be found quickly.

## Rules
- Transaction id = SHA-256 of all fields except id and signatures. The sender signs the same fields.
- A `sender` field is stored in the transaction, so ownership of every input can be checked.
- Money can be sent only to accounts whose faucet is already in a block.
- Only confirmed outputs can be spent, so change becomes usable after the next block.
- Block header: number | time | previous hash | Merkle root | validator. The signature is not hashed.
- Validator: `hash(previous hash + number) mod total stake`, addresses sorted, running sum.

## Problem from Assignment 1
Two clients acting at the same moment could write the same block number.
The client now takes a lock file (`chain.json.lock`) while it reads and writes.
If a client was killed and the message "file is locked" appears, delete that file.

## Known limits
- RSA has no random padding: equal messages give equal ciphertexts. Not constant-time.
- The wallet file is not encrypted.
- The genesis block is trusted: a completely different chain with its own genesis would also verify.
- A validator can change which transactions go into a block and so influence later choices (grinding).
- No punishment (slashing) for a dishonest validator; no network, forks or consensus between copies.
- The faucet is unlimited: anyone with access to the file can create new accounts.
- If the chosen validator's key is not available, the chain waits.
- Every action replays the whole chain, which is slow for long chains.
