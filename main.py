"""Console client and explorer.

Usage: python main.py [chain.json] [wallet.json]
"""
import sys
import time

from bc import address as addr
from bc.ledger import TxError
from bc.merkle import merkle_proof, verify_proof
from bc.block import records
from bc.node import Node
from bc.verify import ChainError, replay, verify_chain

AUTHOR = "Dossymzhan Rashadinov"

MENU = """1. Create account          6. Create block
2. Accounts and balances   7. Verify
3. Send coins              8. Show blocks / block details
4. Stake                   9. Search transaction by ID
5. Unstake                10. Account history
11. Waiting transactions  12. Merkle proof
0. Exit"""


def when(t):
    return time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(t))


def ask_int(text):
    value = input(text).strip()
    try:
        return int(value)
    except ValueError:
        raise TxError("not a whole number: " + value)


def show_tx(node, data, tx):
    print("  id:      ", tx["id"])
    print("  type:    ", tx["type"], "| note:", tx["note"], "| time:", when(tx["timestamp"]))
    for i in tx["inputs"]:
        print("    in   %s:%d" % (i["txid"], i["index"]))
    for number, o in enumerate(tx["outputs"]):
        print("    out  [%d] %d -> %s%s" % (number, o["amount"], node.label(data, o["address"]),
                                            "  (locked)" if o["locked"] else ""))


def show_block(node, data, b):
    print("Block #%d | time %s" % (b["index"], when(b["timestamp"])))
    print("  hash:        ", b["hash"])
    print("  prev hash:   ", b["prev_hash"])
    print("  merkle root: ", b["merkle_root"])
    print("  validator:   ", node.label(data, b["validator"]) if b["validator"] else "- (genesis)")
    print("  signature:   ", b["signature"][:32] + "..." if b["signature"] else "-")
    print("  transactions: %d" % len(b["transactions"]))
    for tx in b["transactions"]:
        print("  --")
        show_tx(node, data, tx)


def show_accounts(node, data):
    ledger, wallet = replay(data["blocks"]), node.wallet()
    print("%-22s %10s %8s  %s" % ("Account", "Available", "Locked", "Key in wallet"))
    for address in data["names"]:
        available, locked = ledger.balance(address)
        note = "" if address in ledger.accounts else "  (waiting for a block)"
        print("%-22s %10d %8d  %s%s" % (node.label(data, address), available, locked,
                                        "yes" if address in wallet else "no", note))
    print("Total coins:", ledger.total_coins())


def show_history(node, data, address):
    ledger = replay(data["blocks"])
    available, locked = ledger.balance(address)
    print("Account: %s\nAvailable: %d\nLocked: %d" % (node.label(data, address), available, locked))
    print("%-6s %-9s %-24s %s" % ("Block", "Type", "From / To", "Amount"))
    outputs = {}        # (txid, number) -> output, to know what was spent
    for b in data["blocks"]:
        for tx in b["transactions"]:
            spent = sum(outputs[(i["txid"], i["index"])]["amount"]
                        for i in tx["inputs"] if tx["sender"] == address)
            got = sum(o["amount"] for o in tx["outputs"] if o["address"] == address)
            for number, o in enumerate(tx["outputs"]):
                outputs[(tx["id"], number)] = o
            if not spent and not got:
                continue
            other, amount = "", "%+d" % (got - spent)
            if tx["type"] == "transfer" and tx["sender"] == address:
                names = [data["names"].get(o["address"], "?") for o in tx["outputs"]
                         if o["address"] != address]
                other = "to " + (", ".join(names) or "self")
            elif tx["type"] == "transfer":
                other = "from " + data["names"].get(tx["sender"], "?")
            elif tx["type"] == "stake":
                amount = "lock %d" % sum(o["amount"] for o in tx["outputs"] if o["locked"])
            elif tx["type"] == "unstake":
                amount = "unlock %d" % got
            print("%-6d %-9s %-24s %s" % (b["index"], tx["type"], other, amount))


def search(node, data, text):
    text = text.strip().lower()
    if len(text) < 6:
        print("Type at least 6 characters of the ID.")
        return
    found = [(b["index"], t) for b in data["blocks"] for t in b["transactions"]
             if t["id"].startswith(text)]
    found += [(None, t) for t in data["pending"] if t["id"].startswith(text)]
    if not found:
        print("Not found.")
    for number, tx in found:
        print("Status: waiting" if number is None else "Status: confirmed in block %d" % number)
        show_tx(node, data, tx)


def run(node, choice):
    data = node.load()                # always the latest file
    if choice == "1":
        address = node.create_account(input("Name: "))
        print("Created", addr.short(address), "- the faucet of 100 coins waits for the next block.")
    elif choice == "2":
        show_accounts(node, data)
    elif choice == "3":
        sender, receiver = input("From: "), input("To: ")
        amount = ask_int("Amount: ")
        tx = node.send(sender, receiver, amount, input("Note: ").strip())
        print("Added to the waiting list. ID:", tx["id"])
    elif choice == "4":
        name = input("Account: ")
        tx = node.stake(name, ask_int("Amount to lock: "))
        print("Added to the waiting list. ID:", tx["id"])
    elif choice == "5":
        name = input("Account: ")
        address = node.find(data, name)
        locked = replay(data["blocks"]).outputs_of(address, True)
        if not locked:
            raise TxError("no locked outputs")
        for k, (ref, o) in enumerate(locked):
            print("%d) %d coins (from %s...:%d)" % (k + 1, o["amount"], ref[0][:12], ref[1]))
        k = ask_int("Which one: ")
        if not 1 <= k <= len(locked):
            raise TxError("no such output")
        tx = node.unstake(name, locked[k - 1][0])
        print("Added to the waiting list. ID:", tx["id"])
    elif choice == "6":
        block, rejected = node.create_block()
        data = node.load()
        for txid, reason in rejected:
            print("Rejected %s...: %s" % (txid[:12], reason))
        print("Block %d created by %s, %d transaction(s)" % (
            block["index"], node.label(data, block["validator"]), len(block["transactions"])))
        print("Hash:", block["hash"])
    elif choice == "7":
        print(verify_chain(data["blocks"])[1])
    elif choice == "8":
        for b in data["blocks"]:
            who = data["names"].get(b["validator"], "genesis")
            print("#%d  validator=%s  txs=%d  hash=%s..." % (
                b["index"], who, len(b["transactions"]), b["hash"][:16]))
        number = input("Block number for details (Enter = skip): ").strip()
        if number.isdigit() and int(number) < len(data["blocks"]):
            show_block(node, data, data["blocks"][int(number)])
    elif choice == "9":
        search(node, data, input("Transaction ID (or its beginning): "))
    elif choice == "10":
        show_history(node, data, node.find(data, input("Account: ")))
    elif choice == "11":
        if not data["pending"]:
            print("No waiting transactions.")
        for tx in data["pending"]:
            show_tx(node, data, tx)
    elif choice == "12":
        number, k = ask_int("Block number: "), ask_int("Transaction number in the block (from 0): ")
        if not (0 <= number < len(data["blocks"])
                and 0 <= k < len(data["blocks"][number]["transactions"])):
            raise TxError("wrong numbers")
        b = data["blocks"][number]
        leaves = records(b["transactions"])
        proof = merkle_proof(leaves, k)
        for h, side in proof:
            print("  neighbour (%s): %s" % (side, h))
        print("Transaction belongs to the block:", verify_proof(leaves[k], proof, b["merkle_root"]))
    else:
        print("Unknown command.")


def main():
    chain = sys.argv[1] if len(sys.argv) > 1 else "chain.json"
    wallet = sys.argv[2] if len(sys.argv) > 2 else "wallet.json"
    node = Node(chain, wallet)
    if not node.exists():
        name = input("New chain. Name of the starting validator [Victor]: ").strip() or "Victor"
        node.create_chain(name)
    while True:
        print("\n=== My Blockchain (PoS) === author: %s" % AUTHOR)
        print("chain: %s  wallet: %s  blocks: %d" % (chain, wallet, len(node.load()["blocks"])))
        print(MENU)
        choice = input("> ").strip()
        if choice == "0":
            break
        try:
            run(node, choice)
        except TxError as error:
            print("REJECTED:", error)
        except (ChainError, RuntimeError) as error:
            print("ERROR:", error)


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print()
