"""RSA signature. Uses our own hash (Assignment 1) and our own RSA (Task 1)."""
from mysha256 import sha256_hex
from myrsa import apply_key


def _hash_number(message, n):
    # For n of 512 bits or more the 256-bit hash is smaller than n, so % changes nothing.
    return int(sha256_hex(message), 16) % n


def sign(message, private_key):
    return apply_key(_hash_number(message, private_key[0]), private_key)


def verify(message, signature, public_key):
    if not 0 <= signature < public_key[0]:
        return False
    return apply_key(signature, public_key) == _hash_number(message, public_key[0])
