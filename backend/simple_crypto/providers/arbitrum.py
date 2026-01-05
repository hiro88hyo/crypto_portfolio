import os
from .evm import EVMProvider
from ..models import ChainType

class ArbitrumProvider(EVMProvider):
    def __init__(self):
        # Arbitrum (Chain ID 42161)
        # Using Arbiscan/Etherscan V2
        rpc_url = os.getenv("ARBITRUM_RPC_URL", "https://arb1.arbitrum.io/rpc")
        explorer_key = os.getenv("ETHERSCAN_API_KEY") 
        
        super().__init__(
            chain_type=ChainType.ARBITRUM,
            rpc_url=rpc_url,
            explorer_url="https://api.etherscan.io/v2/api",
            chain_id=42161,
            explorer_api_key=explorer_key
        )
