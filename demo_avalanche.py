"""Avalanche effect: change one character, count changed output bits."""
from mysha256 import sha256_hex


def bits(hex_str):
    n = int(hex_str, 16)
    return format(n, "0256b")


def main():
    a, b = "Alice -> Bob: 10", "Alice -> Bob: 11"
    ha, hb = sha256_hex(a), sha256_hex(b)
    diff = sum(1 for x, y in zip(bits(ha), bits(hb)) if x != y)
    print(a, "->", ha)
    print(b, "->", hb)
    print("Changed bits: %d of 256 (%.1f%%)" % (diff, diff / 256 * 100))


if __name__ == "__main__":
    main()
