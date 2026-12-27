"""100+ blocks with stakes 50 / 30 / 20. Usage: python experiment.py [blocks]"""
import os
import sys
import tempfile

from bc.node import Node


def main():
    blocks = int(sys.argv[1]) if len(sys.argv) > 1 else 100
    with tempfile.TemporaryDirectory() as folder:
        node = Node(os.path.join(folder, "chain.json"), os.path.join(folder, "wallet.json"), bits=512)
        node.create_chain("Victor")
        node.create_account("Alice")
        node.create_account("Bob")
        node.create_block()
        node.stake("Alice", 30)
        node.stake("Bob", 20)
        node.create_block()                      # from now on the stakes are 50/30/20
        count = {}
        for _ in range(blocks):
            block, _rejected = node.create_block()
            count[block["validator"]] = count.get(block["validator"], 0) + 1
        data = node.load()
        print("%-8s %6s %13s %14s" % ("Name", "Stake", "Stake share", "Block share"))
        for name, stake in (("Victor", 50), ("Alice", 30), ("Bob", 20)):
            got = count.get(node.find(data, name), 0)
            print("%-8s %6d %12.1f%% %8.1f%% (%d)" % (name, stake, stake, got * 100 / blocks, got))
        print("Blocks counted:", blocks)


if __name__ == "__main__":
    main()
