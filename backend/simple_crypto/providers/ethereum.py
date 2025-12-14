import os
from .evm import EVMProvider
from ..models import ChainType

class EthereumProvider(EVMProvider):
    def __init__(self):
        rpc_url = os.getenv("ETHEREUM_RPC_URL", "https://cloudflare-eth.com")
        explorer_key = os.getenv("ETHERSCAN_API_KEY")
        super().__init__(
            chain_type=ChainType.ETHEREUM,
            rpc_url=rpc_url,
            explorer_url="https://api.etherscan.io/v2/api",
            chain_id=1,
            explorer_api_key=explorer_key
        )
