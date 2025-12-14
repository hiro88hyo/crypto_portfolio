import os
from .evm import EVMProvider
from ..models import ChainType

class PolygonProvider(EVMProvider):
    def __init__(self):
        rpc_url = os.getenv("POLYGON_RPC_URL", "https://polygon-rpc.com")
        # Use ETHERSCAN_API_KEY as V2 unifies access
        explorer_key = os.getenv("ETHERSCAN_API_KEY") 
        super().__init__(
            chain_type=ChainType.POLYGON,
            rpc_url=rpc_url,
            explorer_url="https://api.etherscan.io/v2/api",
            chain_id=137,
            explorer_api_key=explorer_key
        )
