"""Console client. Usage: python main.py <MinerName> [file.json]"""
import sys
import time
from bc import storage
from bc.block import mine_block
from bc.merkle import merkle_proof, verify_proof
from bc.verify import verify_chain

AUTHOR = "Dossymzhan Rashadinov"


def show_block(b):
    print("Block #%d | time %s" % (b["index"], time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(b["timestamp"]))))
    print("  miner:       ", b["miner"])
    print("  prev hash:   ", b["prev_hash"])
    print("  merkle root: ", b["merkle_root"])
    print("  nonce:       ", b["nonce"])
    print("  hash:        ", b["hash"])
    print("  records:")
    for i, r in enumerate(b["records"]):
        print("    [%d] %s" % (i, r))


def main():
    if len(sys.argv) < 2:
        print("Usage: python main.py <MinerName> [file.json]")
        return
    miner = sys.argv[1]
    path = sys.argv[2] if len(sys.argv) > 2 else "chain.json"

    while True:
        data = storage.load(path)          # re-read the file before every command
        print("\n=== My Blockchain === author: %s" % AUTHOR)
        print("Miner: %s file: %s blocks: %d" % (miner, path, len(data["blocks"])))
        print("1. Add a record\n2. Show waiting records\n3. Mine\n4. Verify")
        print("5. Show blocks and block details\n6. Check a record with a Merkle proof\n0. Exit")
        choice = input("> ").strip()
        data = storage.load(path)          # re-read the file AFTER the command is typed

        if choice == "1":
            rec = input("Record (e.g. Alice -> Bob: 10): ").strip()
            if rec:
                data = storage.load(path)  # re-read again right before saving
                data["pending"].append(rec)
                storage.save(path, data)
                print("Added.")
        elif choice == "2":
            if not data["pending"]:
                print("No waiting records.")
            for i, r in enumerate(data["pending"]):
                print("%d. %s" % (i + 1, r))
        elif choice == "3":
            print("Mining...")
            t0 = time.time()
            b = mine_block(data["blocks"][-1], data["pending"], miner)
            data["blocks"].append(b)
            data["pending"] = []
            storage.save(path, data)
            print("Block number: %d" % b["index"])
            print("Records:      %d" % len(b["records"]))
            print("Merkle root:  %s" % b["merkle_root"])
            print("Nonce found:  %d (%.3f s)" % (b["nonce"], time.time() - t0))
            print("Block hash:   %s" % b["hash"])
        elif choice == "4":
            ok, msg = verify_chain(data["blocks"])
            print(msg)
        elif choice == "5":
            for b in data["blocks"]:
                print("#%d  miner=%s  records=%d  hash=%s..." % (b["index"], b["miner"], len(b["records"]), b["hash"][:16]))
            n = input("Block number for details (Enter = skip): ").strip()
            if n.isdigit() and int(n) < len(data["blocks"]):
                show_block(data["blocks"][int(n)])
        elif choice == "6":
            n = input("Block number: ").strip()
            k = input("Record number in the block: ").strip()
            if n.isdigit() and k.isdigit() and int(n) < len(data["blocks"]) \
                    and int(k) < len(data["blocks"][int(n)]["records"]):
                b = data["blocks"][int(n)]
                rec = b["records"][int(k)]
                proof = merkle_proof(b["records"], int(k))
                print("Record:", rec)
                for h, side in proof:
                    print("  neighbour (%s): %s" % (side, h))
                print("Merkle root in header:", b["merkle_root"])
                print("Record belongs to the block:", verify_proof(rec, proof, b["merkle_root"]))
            else:
                print("Wrong numbers.")
        elif choice == "0":
            break
        else:
            print("Unknown command.")


if __name__ == "__main__":
    main()
