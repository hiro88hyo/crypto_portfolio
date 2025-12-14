from .moralis import MoralisProvider
from ..models import ChainType

class BSCProvider(MoralisProvider):
    def __init__(self):
        super().__init__(
            chain_type=ChainType.BSC,
            chain_id_hex="0x38" # BSC Mainnet
        )
