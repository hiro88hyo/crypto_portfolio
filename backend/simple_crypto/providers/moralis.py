import os
import requests
from typing import List, Optional
from decimal import Decimal
from datetime import datetime
from .base import ChainProvider
from ..models import Transaction, TransactionStatus, ChainType

class MoralisProvider(ChainProvider):
    def __init__(self, chain_type: ChainType, chain_id_hex: str = "0x38"):
        self.chain_type = chain_type
        # Moralis uses "0x38" for BSC
        self.chain_id_hex = chain_id_hex
        self.api_key = os.getenv("MORALIS_API_KEY")
        if not self.api_key:
            raise ValueError("MORALIS_API_KEY environment variable is not set.")
        
        self.base_url = "https://deep-index.moralis.io/api/v2.2"
        self.headers = {
            "accept": "application/json",
            "X-API-Key": self.api_key
        }

    def _make_request(self, endpoint: str, params: dict = None) -> dict:
        if params is None:
            params = {}
        
        # Ensure chain is set
        if 'chain' not in params:
            params['chain'] = self.chain_id_hex
            
        url = f"{self.base_url}{endpoint}"
        response = requests.get(url, headers=self.headers, params=params, timeout=10)
        
        if response.status_code != 200:
             # Basic error handling
             try:
                 error_msg = response.json().get('message', response.text)
             except:
                 error_msg = response.text
             raise ValueError(f"Moralis API Error ({response.status_code}): {error_msg}")
             
        return response.json()

    def get_transactions(self, address: str) -> List[Transaction]:
        # Get native transactions
        # Endpoint: /{address}
        endpoint = f"/{address}"
        params = {
            "order": "DESC",
            "limit": 100 # Adjust as needed
        }
        
        data = self._make_request(endpoint, params)
        results = data.get('result', [])
        
        transactions = []
        for tx in results:
            # Parse native transaction
            status = TransactionStatus.SUCCESS if tx.get('receipt_status') == '1' else TransactionStatus.FAILURE
            
            value = Decimal(tx['value'])
            # Native currency has 18 decimals
            normalized_value = value / Decimal(10**18)
            
            # Gas fee
            gas_price = Decimal(tx['gas_price'])
            gas_used = Decimal(tx['receipt_gas_used'])
            gas_fee = (gas_price * gas_used) / Decimal(10**18)
            
            # Symbol depends on chain (Assuming BSC for now based on usage)
            symbol = "BNB" if self.chain_type == ChainType.BSC else "ETH"

            transactions.append(Transaction(
                txid=tx['hash'],
                # Moralis returns block_timestamp in ISO format usually, or string
                timestamp=datetime.strptime(tx['block_timestamp'], "%Y-%m-%dT%H:%M:%S.%fZ"),
                from_address=tx['from_address'],
                to_address=tx['to_address'],
                value=normalized_value,
                gas_fee=gas_fee,
                status=status,
                chain=self.chain_type,
                symbol=symbol,
                contract_address=None,
                category="native",
                event_type="native"
            ))
            
        return transactions

    def get_token_transfers(self, address: str) -> List[Transaction]:
        # Get token transfers
        # Endpoint: /{address}/erc20/transfers
        endpoint = f"/{address}/erc20/transfers"
        params = {
            "order": "DESC",
            "limit": 100
        }
        
        data = self._make_request(endpoint, params)
        results = data.get('result', [])
        
        transactions = []
        for tx in results:
            # Check transaction_index vs log_index if needed for uniqueness?
            # Creating a Transaction object for each transfer
            
            # Status isn't explicitly in transfer endpoint usually, assume success if indexed?
            # Or fetch tx details? Moralis transfers are usually successful logs.
            status = TransactionStatus.SUCCESS 
            
            raw_value = Decimal(tx['value'])
            decimals = int(tx['token_decimals']) if tx['token_decimals'] else 18
            normalized_value = raw_value / Decimal(10**decimals)
            
            # Note: Moralis transfer endpoint doesn't give gas fee used for the specific tx context directly
            # We might set it to 0 or need to look it up. For list view, 0 is often acceptable or estimate.
            # However, since this is a list of ALL transfers, fetching receipt for each is too expensive.
            # We will set gas_fee to 0 for now as it's a "Transfer Event" view.
            gas_fee = Decimal(0)

            # Determine event type (send/receive)
            event_type = "transfer"
            if tx['from_address'].lower() == address.lower():
                event_type = "send"
            elif tx['to_address'].lower() == address.lower():
                event_type = "receive"

            transactions.append(Transaction(
                txid=tx['transaction_hash'],
                timestamp=datetime.strptime(tx['block_timestamp'], "%Y-%m-%dT%H:%M:%S.%fZ"),
                from_address=tx['from_address'],
                to_address=tx['to_address'],
                value=normalized_value,
                gas_fee=gas_fee,
                status=status,
                chain=self.chain_type,
                symbol=tx['token_symbol'],
                contract_address=tx['address'],
                category="token",
                event_type=event_type
            ))
            
        return transactions

    def get_transaction(self, txid: str) -> Transaction:
        # Get single transaction details
        # Endpoint: /transaction/{transaction_hash}
        endpoint = f"/transaction/{txid}"
        
        tx = self._make_request(endpoint)
        
        status = TransactionStatus.SUCCESS if tx.get('receipt_status') == '1' else TransactionStatus.FAILURE
        
        # Native value
        value = Decimal(tx['value'])
        normalized_value = value / Decimal(10**18)
        
        # Gas
        gas_price = Decimal(tx['gas_price'])
        gas_used = Decimal(tx['receipt_gas_used'])
        gas_fee = (gas_price * gas_used) / Decimal(10**18)
        
        # Symbol
        symbol = "BNB" if self.chain_type == ChainType.BSC else "ETH"

        # By default return as native, client might merge with token transfers later
        # OR we could check logs_count and try to infer.
        # But per interface, this returns the base transaction.
        
        return Transaction(
            txid=tx['hash'],
            timestamp=datetime.strptime(tx['block_timestamp'], "%Y-%m-%dT%H:%M:%S.%fZ"),
            from_address=tx['from_address'],
            to_address=tx['to_address'],
            value=normalized_value,
            gas_fee=gas_fee,
            status=status,
            chain=self.chain_type,
            symbol=symbol,
            contract_address=None,
            category="native", # Defaulting to native container
            event_type="native"
        )
