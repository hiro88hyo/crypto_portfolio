import os
from .evm import EVMProvider
from ..models import ChainType

class AvalancheProvider(EVMProvider):
    def __init__(self):
        # Default public RPC for Avalanche C-Chain
        rpc_url = os.getenv("AVALANCHE_RPC_URL", "https://api.avax.network/ext/bc/C/rpc")
        
        # Use Routescan which is free and Etherscan compatible for Avalanche
        explorer_url = "https://api.routescan.io/v2/network/mainnet/evm/43114/etherscan/api"
        
        # Routescan does not strictly require an API Key for free tier (low rate limit)
        # But if the user provides one (e.g. they have a paid plan), we can use it if they set a specific env var,
        # otherwise we leave it None.
        explorer_key = os.getenv("ROUTESCAN_API_KEY") 
        
        super().__init__(
            chain_type=ChainType.AVALANCHE,
            rpc_url=rpc_url,
            explorer_url=explorer_url,
            chain_id=43114,
            explorer_api_key=explorer_key
        )
