"""Four attacks, each on a copy of the chain file.

Usage: python attacks.py [chain.json] [wallet.json]
The chain needs at least one confirmed transfer and two accounts.
"""
import copy
import sys

from mysignature import sign

from bc import storage
from bc.block import make_block, block_hash, records
from bc.merkle import merkle_root
from bc.node import Node
from bc.pos import choose_validator
from bc.tx import make_tx, output, tx_id, signing_text, REWARD_AMOUNT
from bc.verify import replay, verify_chain


def reseal(block):
    """A clever attacker also recomputes the Merkle root and the block hash."""
    block["merkle_root"] = merkle_root(records(block["transactions"]))
    block["hash"] = block_hash(block)


def find_transfer(data):
    for b in data["blocks"]:
        for k, tx in enumerate(b["transactions"]):
            if tx["type"] == "transfer":
                return b["index"], k
    raise SystemExit("First make a transfer and create a block.")


def changed_amount(data, node):
    number, k = find_transfer(data)
    tx = data["blocks"][number]["transactions"][k]
    if len(tx["outputs"]) > 1 and tx["outputs"][1]["amount"] > 1:
        tx["outputs"][0]["amount"] += 1          # the sum stays equal
        tx["outputs"][1]["amount"] -= 1
    else:
        tx["outputs"][0]["amount"] += 1
    tx["id"] = tx_id(tx)
    reseal(data["blocks"][number])


def double_spend(data, node):
    number, k = find_transfer(data)
    old = data["blocks"][number]["transactions"][k]
    last = data["blocks"][-1]
    last["transactions"].append(copy.deepcopy(old))
    reseal(last)


def forged_signature(data, node):
    number, k = find_transfer(data)
    tx = data["blocks"][number]["transactions"][k]
    other = next(a for a in node.wallet() if a != tx["sender"] and a in data["names"])
    fake = "%x" % sign(signing_text(tx), node.private_key(other))
    for item in tx["inputs"]:
        item["signature"] = fake
    reseal(data["blocks"][number])


def wrong_validator(data, node):
    ledger = replay(data["blocks"])
    number, prev_hash = len(data["blocks"]), data["blocks"][-1]["hash"]
    right = choose_validator(prev_hash, number, ledger.stakes())
    wrong = next(a for a in node.wallet() if a != right and a in ledger.accounts)
    reward = make_tx("reward", [output(wrong, REWARD_AMOUNT)], note="reward for block %d" % number)
    data["blocks"].append(make_block(number, prev_hash, wrong, [reward], node.private_key(wrong)))


ATTACKS = [("changed amount", changed_amount), ("double spend", double_spend),
           ("forged signature", forged_signature), ("wrong validator", wrong_validator)]


def main():
    chain = sys.argv[1] if len(sys.argv) > 1 else "chain.json"
    wallet = sys.argv[2] if len(sys.argv) > 2 else "wallet.json"
    node = Node(chain, wallet)
    original = node.load()
    if original is None:
        raise SystemExit("No chain file: " + chain)
    print("Original:", verify_chain(original["blocks"])[1])
    for title, attack in ATTACKS:
        data = copy.deepcopy(original)
        attack(data, node)
        path = "attack_%s.json" % title.replace(" ", "_")
        storage.write(path, data)
        print("%-17s -> %s   (copy: %s)" % (title, verify_chain(data["blocks"])[1], path))


if __name__ == "__main__":
    main()
