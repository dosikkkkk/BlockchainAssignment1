"""Number theory written by hand: no pow(a, b, m), no gcd, no library prime test."""
import random

_rng = random.SystemRandom()      # randomness from the operating system

SMALL_PRIMES = [2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47, 53, 59, 61,
                67, 71, 73, 79, 83, 89, 97, 101, 103, 107, 109, 113]


def mod_pow(base, exponent, modulus):
    """(base ^ exponent) mod modulus by square-and-multiply."""
    result = 1 % modulus
    base = base % modulus
    while exponent > 0:
        if exponent & 1:
            result = (result * base) % modulus
        base = (base * base) % modulus
        exponent >>= 1
    return result


def extended_gcd(a, b):
    """Euclidean algorithm. Returns (g, x, y) with a*x + b*y = g."""
    old_r, r = a, b
    old_x, x = 1, 0
    old_y, y = 0, 1
    while r != 0:
        q = old_r // r
        old_r, r = r, old_r - q * r
        old_x, x = x, old_x - q * x
        old_y, y = y, old_y - q * y
    return old_r, old_x, old_y


def mod_inverse(a, m):
    g, x, _ = extended_gcd(a, m)
    if g != 1:
        raise ValueError("no inverse")
    return x % m


def is_probable_prime(n, rounds=40):
    """Miller-Rabin test."""
    if n < 2:
        return False
    for p in SMALL_PRIMES:
        if n % p == 0:
            return n == p
    d, s = n - 1, 0
    while d % 2 == 0:              # n - 1 = d * 2^s with odd d
        d //= 2
        s += 1
    for _ in range(rounds):
        a = _rng.randrange(2, n - 1)
        x = mod_pow(a, d, n)
        if x == 1 or x == n - 1:
            continue
        for _ in range(s - 1):
            x = (x * x) % n
            if x == n - 1:
                break
        else:
            return False           # a proves that n is composite
    return True


def random_prime(bits):
    while True:
        # two top bits = 1, so p*q has the full length; lowest bit = 1, so it is odd
        n = _rng.getrandbits(bits) | (3 << (bits - 2)) | 1
        if is_probable_prime(n):
            return n
