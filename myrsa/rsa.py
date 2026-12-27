"""RSA from scratch. Public key = (n, e), private key = (n, d).

Textbook RSA without random padding: for learning only.
"""
from .numbers import mod_pow, mod_inverse, extended_gcd, random_prime

E = 65537
DEFAULT_BITS = 1024


def generate_keys(bits=DEFAULT_BITS):
    """Return (public_key, private_key). Every call gives a new pair."""
    while True:
        p = random_prime(bits // 2)
        q = random_prime(bits - bits // 2)
        phi = (p - 1) * (q - 1)
        if p != q and extended_gcd(E, phi)[0] == 1:
            break
    n = p * q
    return (n, E), (n, mod_inverse(E, phi))


def apply_key(number, key):
    """The RSA operation itself; used with the public or the private key."""
    n, exponent = key
    if not 0 <= number < n:
        raise ValueError("number must be in range 0 .. n-1")
    return mod_pow(number, exponent, n)


def encrypt(message, public_key):
    """Split the text into parts smaller than n. Returns a list of numbers."""
    data = message.encode("utf-8")
    size = (public_key[0].bit_length() - 1) // 8 - 1      # bytes of text per part
    if size < 1:
        raise ValueError("modulus too small for text")
    parts = []
    for i in range(0, len(data), size):
        # the leading byte 0x01 keeps zero bytes and marks a correct decryption
        block = b"\x01" + data[i:i + size]
        parts.append(apply_key(int.from_bytes(block, "big"), public_key))
    return parts


def decrypt(ciphertext, private_key):
    """Return the text, or raise ValueError if the key is wrong."""
    data = b""
    for part in ciphertext:
        number = apply_key(part, private_key)
        block = number.to_bytes((number.bit_length() + 7) // 8, "big")
        if block[:1] != b"\x01":
            raise ValueError("wrong key or damaged ciphertext")
        data += block[1:]
    return data.decode("utf-8")        # UnicodeDecodeError is a ValueError
