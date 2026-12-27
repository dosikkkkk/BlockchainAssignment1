"""Actions of a client: accounts, transactions, blocks. Works on the two files."""
from myrsa import generate_keys
from myrsa.rsa import DEFAULT_BITS

from . import address as addr
from . import storage
from .block import make_block, ZERO_HASH
from .ledger import TxError
from .pos import choose_validator
from .tx import make_tx, output, FAUCET_AMOUNT, REWARD_AMOUNT, GENESIS_STAKE
from .verify import replay


class Node:
    def __init__(self, chain_path="chain.json", wallet_path="wallet.json", bits=DEFAULT_BITS):
        self.chain_path = chain_path
        self.wallet_path = wallet_path
        self.bits = bits

    # ---------- files ----------
    def exists(self):
        return storage.read(self.chain_path) is not None

    def load(self):
        return storage.read(self.chain_path)

    def wallet(self):
        return storage.read(self.wallet_path, {})

    def private_key(self, address):
        entry = self.wallet().get(address)
        if entry is None:
            return None
        return addr.to_public_key(address)[0], int(entry["d"], 16)

    def _new_key(self, name):
        public, private = generate_keys(self.bits)
        address = addr.to_address(public)
        wallet = self.wallet()
        wallet[address] = {"name": name, "d": "%x" % private[1]}
        storage.write(self.wallet_path, wallet)
        return address

    # ---------- names ----------
    def find(self, data, name):
        for address, known in data["names"].items():
            if known.lower() == name.strip().lower():
                return address
        raise TxError("unknown account: " + name)

    def label(self, data, address):
        return "%s (%s)" % (data["names"].get(address, "?"), addr.short(address))

    # ---------- actions ----------
    def create_chain(self, validator_name="Victor"):
        with storage.locked(self.chain_path):
            if self.exists():
                return
            address = self._new_key(validator_name)
            genesis = make_tx("genesis", [output(address, GENESIS_STAKE, True)], note="genesis")
            block = make_block(0, ZERO_HASH, "", [genesis])
            storage.write(self.chain_path,
                          {"blocks": [block], "pending": [], "names": {address: validator_name}})

    def create_account(self, name):
        name = name.strip()
        if not name:
            raise TxError("the name is empty")
        with storage.locked(self.chain_path):
            data = self.load()
            if name.lower() in [n.lower() for n in data["names"].values()]:
                raise TxError("this name is already used")
            address = self._new_key(name)
            data["names"][address] = name
            data["pending"].append(make_tx("faucet", [output(address, FAUCET_AMOUNT)], note="faucet"))
            storage.write(self.chain_path, data)
        return address

    @staticmethod
    def reserved(data):
        return {(i["txid"], i["index"]) for t in data["pending"] for i in t["inputs"]}

    def _submit(self, data, ledger, tx):
        """Check first, only then add to the waiting list."""
        ledger.check(tx, self.reserved(data))
        data["pending"].append(tx)
        storage.write(self.chain_path, data)
        return tx

    def _key_or_fail(self, address):
        key = self.private_key(address)
        if key is None:
            raise TxError("this wallet has no private key for that account")
        return key

    def _spend(self, kind, sender_name, receiver_name, amount, note):
        if type(amount) is not int or amount <= 0:
            raise TxError("amount must be a positive whole number")
        with storage.locked(self.chain_path):
            data = self.load()
            ledger = replay(data["blocks"])
            sender = self.find(data, sender_name)
            receiver = sender if receiver_name is None else self.find(data, receiver_name)
            key = self._key_or_fail(sender)
            reserved = self.reserved(data)
            refs, total = [], 0
            for ref, o in ledger.outputs_of(sender, False):
                if total >= amount:
                    break
                if ref not in reserved:
                    refs.append(ref)
                    total += o["amount"]
            if total < amount:
                raise TxError("not enough coins: free to spend %d, needed %d (locked: %d)"
                              % (total, amount, ledger.balance(sender)[1]))
            outputs = [output(receiver, amount, kind == "stake")]
            if total > amount:
                outputs.append(output(sender, total - amount))     # change
            tx = make_tx(kind, outputs, sender, refs, note, key)
            return self._submit(data, ledger, tx)

    def send(self, sender, receiver, amount, note=""):
        return self._spend("transfer", sender, receiver, amount, note)

    def stake(self, name, amount):
        return self._spend("stake", name, None, amount, "stake")

    def unstake(self, name, ref):
        """ref = (txid, output number) of a locked output."""
        with storage.locked(self.chain_path):
            data = self.load()
            ledger = replay(data["blocks"])
            sender = self.find(data, name)
            key = self._key_or_fail(sender)
            if ref not in ledger.utxo:
                raise TxError("input does not exist or is already spent")
            amount = ledger.utxo[ref]["amount"]
            tx = make_tx("unstake", [output(sender, amount)], sender, [ref], "unstake", key)
            return self._submit(data, ledger, tx)

    def create_block(self):
        """Return (block, list of rejected waiting transactions)."""
        with storage.locked(self.chain_path):
            data = self.load()
            blocks = data["blocks"]
            ledger = replay(blocks)
            number, prev_hash = len(blocks), blocks[-1]["hash"]
            validator = choose_validator(prev_hash, number, ledger.stakes())
            key = self.private_key(validator)
            if key is None:
                raise TxError("it is the turn of %s, this wallet has no key for it"
                              % self.label(data, validator))
            reward = make_tx("reward", [output(validator, REWARD_AMOUNT)],
                             note="reward for block %d" % number)
            ledger.apply(reward)
            chosen, rejected = [reward], []
            for tx in data["pending"]:
                try:
                    if tx["type"] in ("reward", "genesis"):
                        raise TxError("only the program creates this type")
                    ledger.apply(tx)
                    chosen.append(tx)
                except TxError as error:
                    rejected.append((tx["id"], str(error)))
            block = make_block(number, prev_hash, validator, chosen, key)
            blocks.append(block)
            data["pending"] = []
            storage.write(self.chain_path, data)
            return block, rejected
