from abc import ABC, abstractmethod
from typing import List, Optional
from ..models import Transaction

class ChainProvider(ABC):
    @abstractmethod
    def get_transactions(self, address: str) -> List[Transaction]:
        """Fetch native currency transactions for the given address."""
        pass

    @abstractmethod
    def get_token_transfers(self, address: str) -> List[Transaction]:
        """Fetch ERC20 token transfers for the given address."""
        pass

    @abstractmethod
    def get_transaction(self, txid: str) -> Transaction:
        """Fetch details of a specific transaction."""
        pass
