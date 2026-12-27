"""Address = the full public key written as text: "e_hex:n_hex"."""


def to_address(public_key):
    n, e = public_key
    return "%x:%x" % (e, n)


def to_public_key(address):
    e, n = address.split(":")
    return int(n, 16), int(e, 16)


def short(address):
    n = address.split(":")[-1]
    return "%s...%s" % (n[:4], n[-4:])
