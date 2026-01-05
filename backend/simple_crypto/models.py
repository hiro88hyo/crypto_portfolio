from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import Optional
from pydantic import BaseModel, Field

class ChainType(str, Enum):
    ETHEREUM = "ethereum"
    POLYGON = "polygon"
    AVALANCHE = "avalanche"
    BSC = "bsc"
    ARBITRUM = "arbitrum"

class TransactionStatus(str, Enum):
    SUCCESS = "success"
    FAILURE = "failure"
    PENDING = "pending"

class Transaction(BaseModel):
    """
    Unified transaction model for crypto assets.
    """
    txid: str = Field(..., description="Transaction Hash")
    timestamp: datetime = Field(..., description="Transaction Timestamp")
    from_address: str = Field(..., description="Sender Address")
    to_address: Optional[str] = Field(None, description="Receiver Address")
    value: Decimal = Field(..., description="Value in native currency or token amount (adjusted for decimals)")
    gas_fee: Decimal = Field(..., description="Gas Fee paid in native currency")
    status: TransactionStatus = Field(..., description="Transaction Status")
    chain: ChainType = Field(..., description="Blockchain Network")
    
    # Token specific fields
    symbol: str = Field(..., description="Currency Symbol (e.g. ETH, MATIC, USDT)")
    contract_address: Optional[str] = Field(None, description="Token Contract Address. None for native currency.")
    category: str = Field("native", description="Asset Category (native, token)")
    event_type: str = Field("transfer", description="Event Type (e.g. transfer, approve, native)")
    
    class Config:
        json_encoders = {
            Decimal: str
        }
