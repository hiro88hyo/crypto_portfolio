from typing import List
from dotenv import load_dotenv
from .models import Transaction, ChainType
from .providers.base import ChainProvider
from .providers.ethereum import EthereumProvider
from .providers.polygon import PolygonProvider
from .providers.avalanche import AvalancheProvider
from .providers.bsc import BSCProvider
from .providers.arbitrum import ArbitrumProvider

# Load environment variables (from .env if exists)
load_dotenv()

class CryptoClient:
    def __init__(self, chain: str):
        self.provider: ChainProvider
        if chain.lower() == ChainType.ETHEREUM:
            self.provider = EthereumProvider()
        elif chain.lower() == ChainType.POLYGON:
            self.provider = PolygonProvider()
        elif chain.lower() == ChainType.AVALANCHE:
            self.provider = AvalancheProvider()
        elif chain.lower() == ChainType.BSC:
            self.provider = BSCProvider()
        elif chain.lower() == ChainType.ARBITRUM:
            self.provider = ArbitrumProvider()
        else:
            raise ValueError(f"Unsupported chain: {chain}")

    def get_history(self, address: str) -> List[Transaction]:
        """
        Get transaction history (including tokens) for the given address.
        Note: This combines native transactions and token transfers.
        """
        native_txs = self.provider.get_transactions(address)
        token_txs = self.provider.get_token_transfers(address)
        
        # Deduplicate and merge by txid
        txs_map = {}
        
        # 1. Add all native txs first
        for tx in native_txs:
            txs_map[tx.txid] = tx
            
        # 2. Merge token txs
        token_tx_ids = set()
        for tx in token_txs:
            token_tx_ids.add(tx.txid)
            if tx.txid in txs_map:
                # User requested: Add token_tx to map (Use token tx instead of native)
                # But wait, if native has value (unlikely if token tx also exists? swap?), we might overwrite.
                # Usually native value is 0 for token txs.
                txs_map[tx.txid] = tx
            else:
                # User requested: If not in map, add with event_type 'token_receive'
                tx.event_type = 'token_receive'
                txs_map[tx.txid] = tx

        # 3. Polygon Special Fix: Check 0-value native txs that have NO token events
        # This catches "LogTransfer" Native Token transfers (MATIC) that API misses.
        if self.provider.chain_type == ChainType.POLYGON:
            for tx in native_txs:
                if tx.value == 0 and tx.txid not in token_tx_ids:
                    # Potential hidden LogTransfer
                    try:
                        # Deep fetch (fetch receipt)
                        # This works because we updated EVMProvider.get_transaction to parse LogTransfer
                        deep_tx = self.provider.get_transaction(tx.txid)
                        
                        # If the deep fetch found something interesting (Value > 0 or Token)
                        if deep_tx.value > 0 or deep_tx.category == 'token':
                            txs_map[tx.txid] = deep_tx
                            # print(f"Recovered Polygon LogTransfer for {tx.txid} (Val: {deep_tx.value})")
                    except Exception as e:
                        # print(f"Deep fetch failed for {tx.txid}: {e}")
                        pass
        
        # Convert back to list and sort
        all_txs = list(txs_map.values())
        all_txs.sort(key=lambda x: x.timestamp, reverse=True)
        #print(all_txs)
        return all_txs

    def get_tx(self, txid: str) -> Transaction:
        """Get details for a specific transaction ID."""
        return self.provider.get_transaction(txid)
