"""Encryption and the three signature cases."""
from myrsa import generate_keys, encrypt, decrypt, apply_key
from mysignature import sign, verify


def main():
    print("Small example: 65 ->", apply_key(65, (3233, 17)), "->", apply_key(2790, (3233, 2753)))
    public, private = generate_keys()
    other_public, other_private = generate_keys()
    print("Modulus bits:", public[0].bit_length())
    cipher = encrypt("Hello, blockchain!", public)
    print("Decrypted with the right key:", decrypt(cipher, private))
    try:
        print("Decrypted with a wrong key:", decrypt(cipher, other_private))
    except ValueError as error:
        print("Decrypted with a wrong key: FAILED (%s)" % error)
    signature = sign("Alice -> Bob: 30", private)
    print("Valid signature:  ", verify("Alice -> Bob: 30", signature, public))
    print("Changed message:  ", verify("Alice -> Bob: 31", signature, public))
    print("Wrong public key: ", verify("Alice -> Bob: 30", signature, other_public))


if __name__ == "__main__":
    main()
