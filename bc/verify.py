"""Full verification: start with an empty UTXO set and repeat the whole chain."""
from mysignature import verify

from . import address as addr
from .block import block_hash, records, ZERO_HASH
from .ledger import Ledger, TxError
from .merkle import merkle_root
from .pos import choose_validator
from .tx import GENESIS_STAKE, FAUCET_AMOUNT, REWARD_AMOUNT


class ChainError(Exception):
    pass


def replay(blocks):
    """Return the Ledger after the last block, or raise ChainError('Block N: reason')."""
    if not blocks:
        raise ChainError("Chain is empty")
    ledger = Ledger()
    for i, b in enumerate(blocks):
        try:
            _check_block(ledger, blocks, i, b)
        except (ChainError, TxError) as error:
            raise ChainError("Block %d: %s" % (i, error))
        except (KeyError, TypeError, ValueError, AttributeError, IndexError):
            raise ChainError("Block %d: damaged block" % i)
    return ledger


def _check_block(ledger, blocks, i, b):
    if b["index"] != i:
        raise ChainError("wrong block number")
    if b["prev_hash"] != (ZERO_HASH if i == 0 else blocks[i - 1]["hash"]):
        raise ChainError("wrong previous hash")
    txs = b["transactions"]
    if not txs or merkle_root(records(txs)) != b["merkle_root"]:
        raise ChainError("wrong Merkle root")
    if block_hash(b) != b["hash"]:
        raise ChainError("wrong block hash")

    if i == 0:
        if len(txs) != 1 or txs[0]["type"] != "genesis" or b["validator"] or b["signature"]:
            raise ChainError("wrong genesis block")
    else:
        # stakes are taken from the ledger BEFORE the transactions of this block
        if b["validator"] != choose_validator(b["prev_hash"], i, ledger.stakes()):
            raise ChainError("wrong validator")
        types = [t["type"] for t in txs]
        if types[0] != "reward" or types.count("reward") != 1 or "genesis" in types:
            raise ChainError("a block needs exactly one reward, as the first transaction")
        if txs[0]["outputs"][0]["address"] != b["validator"]:
            raise ChainError("the reward does not go to the validator")

    for t in txs:
        ledger.apply(t)

    if i > 0:
        key = addr.to_public_key(b["validator"])
        if not b["signature"] or not verify(b["hash"], int(b["signature"], 16), key):
            raise ChainError("wrong block signature")

    expected = GENESIS_STAKE + FAUCET_AMOUNT * ledger.faucets + REWARD_AMOUNT * i
    if ledger.total_coins() != expected:
        raise ChainError("wrong total number of coins")


def verify_chain(blocks):
    try:
        replay(blocks)
    except ChainError as error:
        return False, str(error)
    return True, "Blockchain is valid"
