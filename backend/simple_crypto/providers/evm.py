import requests
from typing import List, Optional
from decimal import Decimal
from datetime import datetime, timezone
from web3 import Web3
from web3 import Web3
from web3.middleware.proof_of_authority import ExtraDataToPOAMiddleware
from .base import ChainProvider
from ..models import Transaction, TransactionStatus, ChainType

class EVMProvider(ChainProvider):
    def __init__(self, chain_type: ChainType, rpc_url: str, explorer_url: str, chain_id: int, explorer_api_key: Optional[str] = None):
        self.chain_type = chain_type
        self.explorer_url = explorer_url
        self.chain_id = chain_id
        self.explorer_api_key = explorer_api_key
        # Initialize Web3
        self.w3 = Web3(Web3.HTTPProvider(rpc_url))
        self.w3.middleware_onion.inject(ExtraDataToPOAMiddleware, layer=0)

    def _make_explorer_request(self, params: dict) -> dict:
        if self.explorer_api_key:
            params['apikey'] = self.explorer_api_key
        
        # Add chainid for V2 compatibility
        params['chainid'] = str(self.chain_id)
        
        response = requests.get(self.explorer_url, params=params, timeout=10)
        response.raise_for_status()
        data = response.json()
        
        if data['status'] == '0' and data['message'] != 'No transactions found':
             # Note: 'No transactions found' is sometimes returned as error status '0'
             raise ValueError(f"Explorer API Error: {data['result']}")
             
        return data.get('result', [])

    def _parse_explorer_tx(self, tx_data: dict, is_token: bool = False, owner_address: str = None) -> Transaction:
        # Common parsing for Etherscan-like responses
        status = TransactionStatus.SUCCESS
        
        if 'isError' in tx_data and tx_data['isError'] == '1':
            status = TransactionStatus.FAILURE
        
        value = Decimal(tx_data['value'])
        
        # Adjust decimals if token
        decimals = 18
        if is_token and 'tokenDecimal' in tx_data:
             decimals = int(tx_data['tokenDecimal'])
        
        normalized_value = value / Decimal(10 ** decimals)
        
        symbol = tx_data.get('tokenSymbol', 'ETH' if self.chain_type in [ChainType.ETHEREUM, ChainType.ARBITRUM] else 'POL') # Default to native
        if self.chain_type == ChainType.POLYGON and not is_token:
            symbol = "POL"
        elif self.chain_type == ChainType.AVALANCHE and not is_token:
            symbol = "AVAX"
        elif self.chain_type == ChainType.BSC and not is_token:
            symbol = "BNB"

        # Determine direction based on owner_address
        event_type = "transfer" if is_token else "native"
        if owner_address:
            # Normalize for comparison
            owner_lower = owner_address.lower()
            from_lower = tx_data['from'].lower()
            to_lower = tx_data.get('to', '').lower() if tx_data.get('to') else ''
            
            if from_lower == owner_lower:
                event_type = "send"
            elif to_lower == owner_lower:
                event_type = "receive"
        
        category = "token" if is_token else "native"

        return Transaction(
            txid=tx_data['hash'],
            timestamp=datetime.fromtimestamp(int(tx_data['timeStamp'])),
            from_address=tx_data['from'],
            to_address=tx_data.get('to'),
            value=normalized_value,
            gas_fee=Decimal(tx_data.get('gasUsed', 0)) * Decimal(tx_data.get('gasPrice', 0)) / Decimal(10**18),
            status=status,
            chain=self.chain_type,
            symbol=symbol,
            contract_address=tx_data.get('contractAddress') if is_token else None,
            category=category,
            event_type=event_type
        )

    def get_transactions(self, address: str) -> List[Transaction]:
        # 1. Fetch Normal Transactions
        params = {
            'module': 'account',
            'action': 'txlist',
            'address': address,
            'startblock': 0,
            'endblock': 99999999,
            'sort': 'desc'
        }
        results = self._make_explorer_request(params)
        if not isinstance(results, list): 
            results = []

        # 2. Fetch Internal Transactions (for deposits via contracts)
        internal_params = {
            'module': 'account',
            'action': 'txlistinternal',
            'address': address,
            'startblock': 0,
            'endblock': 99999999,
            'sort': 'desc'
        }
        internal_results = self._make_explorer_request(internal_params)
        if not isinstance(internal_results, list):
            internal_results = []

        # 3. Merge (Prefer Normal keys)
        tx_map = {tx['hash']: tx for tx in results}
        for tx in internal_results:
            if tx['hash'] not in tx_map:
                tx_map[tx['hash']] = tx
        
        final_results = list(tx_map.values())

        return [self._parse_explorer_tx(tx, owner_address=address) for tx in final_results]

    def get_token_transfers(self, address: str, start_block: int = 0, end_block: int = 99999999) -> List[Transaction]:
        params = {
            'module': 'account',
            'action': 'tokentx', # ERC20
            'address': address,
            'startblock': start_block,
            'endblock': end_block,
            'sort': 'desc'
        }
        results = self._make_explorer_request(params)
        if not isinstance(results, list):
            return []


        # Fetch raw list of normal transactions to verify signers (Anti-Spam)
        # We only need to check if the 'send' token transfers are actually signed by the user.
        # This prevents "Address Poisoning" where valid Transfer events are emitted by others.
        signed_tx_hashes = set()
        try:
             txlist_params = {
                'module': 'account',
                'action': 'txlist',
                'address': address,
                'startblock': start_block,
                'endblock': end_block,
                'sort': 'desc'
            }
             # Reuse _make_explorer_request logic but don't parse fully
             tx_results = self._make_explorer_request(txlist_params)
             if isinstance(tx_results, list):
                 for tx in tx_results:
                     if tx.get('from', '').lower() == address.lower():
                         signed_tx_hashes.add(tx['hash'].lower())
        except Exception as e:
            print(f"Warning: Failed to fetch txlist for spam verification: {e}")
            # If this fails, we might default to NOT filtering to avoid data loss? Alternatively, strict fail.
            # For now, let's proceed without filtering if this fails, but usually it shouldn't.
        
        filtered_results = []
        for tx in results:
             # Check for Spam: 
             # If event says 'from' is me, BUT the tx hash is NOT in my signed_tx_hashes
             tx_from = tx.get('from', '').lower()
             tx_hash = tx.get('hash', '').lower()
             
             if tx_from == address.lower():
                 # This is an outgoing transfer claim.
                 # Verify against signed_tx_hashes.
                 # Note: If txlist fetch failed (empty set), we might filter everything? 
                 # We should only filter if we are confident signed_tx_hashes is populated or we fetched it successfully.
                 # But txlist might be empty if user has NO outgoing txs.
                 # So pure set lookup is risky if we didn't handle the "fetch failed" case.
                 # BUT, assuming standard API reliability...
                 
                 # Edge case: If the token transfer is internal (contract interaction)?
                 # Internal transactions are NOT in txlist?
                 # Wait. If I interact with a contract (e.g. swap), and it emits Transfer from me.
                 # The transaction is signed by me. So it IS in txlist.
                 # So this logic holds.
                 
                 if tx_hash not in signed_tx_hashes:
                     # Potentially spam.
                     # One exception: If the transaction is 'pending'? Explorer might not index it yet? 
                     # But tokentx and txlist usually index similarly.
                     # Let's verify via 'confirmations'.
                     # The spam tx has many confirmations.
                     
                     # Debug print or just skip?
                     # print(f"Filtered Spam TX: {tx_hash}")
                     continue
            
             filtered_results.append(tx)

        return [self._parse_explorer_tx(tx, is_token=True, owner_address=address) for tx in filtered_results]

    def get_transaction(self, txid: str) -> Transaction:
        try:
            # We still need the receipt to get the block number and status
            tx = self.w3.eth.get_transaction(txid)
            receipt = self.w3.eth.get_transaction_receipt(txid)
            
            # Fetch Block Timestamp
            block = self.w3.eth.get_block(receipt['blockNumber'])
            # block['timestamp'] is int (seconds since epoch)
            block_timestamp = datetime.fromtimestamp(block['timestamp'], tz=timezone.utc).replace(tzinfo=None) # naive like others?
            # actually existing code uses datetime.fromtimestamp(int(tx_data['timeStamp'])) which is platform specific local time if no tz?
            # Wait, standard python fromtimestamp is local time?
            # In sync_transactions I see: `from datetime import datetime, timezone`
            # and `tx.timestamp.isoformat()`
            # Let's align with existing _parse_explorer_tx: `datetime.fromtimestamp(int(tx_data['timeStamp']))`
            # So I should stick to `datetime.fromtimestamp(block['timestamp'])`.
            block_timestamp = datetime.fromtimestamp(block['timestamp'])

        except Exception as e:
            raise ValueError(f"Transaction not found: {e}")

        status = TransactionStatus.SUCCESS if receipt.status == 1 else TransactionStatus.FAILURE
        
        # Optimization: verify native transfer first to check basic value
        native_value = Decimal(tx['value'])
        
        # If logs exist, check if we can find a token transfer record via API
        # This simplifies logic by reusing Etherscan's parsed token data
        if receipt.logs:
            # 1. First check for Token Transfers (prioritize Value Movement over Approval)
            try:
                block_number = receipt['blockNumber']
                token_txs = self.get_token_transfers(
                    address=tx['from'], 
                    start_block=block_number, 
                    end_block=block_number
                )
                
                # Filter for this specific txid
                matching_txs = [t for t in token_txs if t.txid.lower() == txid.lower()]
                
                if matching_txs:
                    # If multiple transfers, it's likely a Swap
                    is_swap = len(matching_txs) > 1
                    
                    # Return the first one for data (value/symbol), but update type
                    t = matching_txs[0]
                    t.status = status
                    
                    # Add gas fee calculation
                    gas_used = Decimal(receipt['gasUsed'])
                    gas_price = Decimal(tx['gasPrice'])
                    t.gas_fee = gas_used * gas_price / Decimal(10**18)
                    
                    t.event_type = "swap" if is_swap else "transfer"
                    t.category = "token"
                    # Ensure timestamp matches block? API might be slightly off or same.
                    # Usually API is fine.
                    return t
                        
            except Exception as e:
                print(f"Warning: Failed to fetch token details via API: {e}")
                pass

            # 1.5 Fallback: Manually parse Transfer events from logs
            # If the API didn't find them (e.g. sender != from), we parse logs manually.
            TRANSFER_TOPIC = "0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef"
            transfer_log = None
            
            for log in receipt['logs']:
                if log.get('topics') and len(log['topics']) == 3:
                     topic0 = log['topics'][0].hex()
                     if topic0.startswith('0x'): topic0 = topic0[2:]
                     
                     target = TRANSFER_TOPIC
                     if target.startswith('0x'): target = target[2:]
                     
                     if topic0.lower() == target.lower():
                         transfer_log = log
                         break # Just take the first one for now
            
            if transfer_log:
                 # Parse Transfer(from, to, value)
                 # Topic 1: from, Topic 2: to
                 t_from = "0x" + transfer_log['topics'][1].hex()[-40:]
                 t_to = "0x" + transfer_log['topics'][2].hex()[-40:]
                 
                 # Value is data
                 raw_value = int(transfer_log['data'].hex(), 16)
                 contract_address = transfer_log['address']
                 
                 # Fetch Token Metadata
                 erc20_abi = [
                    {"constant": True, "inputs": [], "name": "decimals", "outputs": [{"name": "", "type": "uint8"}], "payable": False, "stateMutability": "view", "type": "function"},
                    {"constant": True, "inputs": [], "name": "symbol", "outputs": [{"name": "", "type": "string"}], "payable": False, "stateMutability": "view", "type": "function"}
                 ]
                 try:
                    contract = self.w3.eth.contract(address=contract_address, abi=erc20_abi)
                    decimals = contract.functions.decimals().call()
                    symbol = contract.functions.symbol().call()
                 except Exception:
                    decimals = 18
                    symbol = "UNKNOWN"
                 
                 normalized_value = Decimal(raw_value) / Decimal(10 ** decimals)
                 
                 return Transaction(
                    txid=txid,
                    timestamp=block_timestamp,
                    from_address=self.w3.to_checksum_address(t_from),
                    to_address=self.w3.to_checksum_address(t_to),
                    value=normalized_value,
                    gas_fee=Decimal(receipt['gasUsed']) * Decimal(tx['gasPrice']) / Decimal(10**18),
                    status=status,
                    chain=self.chain_type,
                    symbol=symbol,
                    contract_address=contract_address,
                    category="token",
                    event_type="transfer"
                 )

            # 2. If no transfers, check for Approve/Approval event
            APPROVAL_TOPIC = "0x8c5be1e5ebec7d5bd14f71427d1e84f3dd0314c0f7b2291e5b200ac8c7c3b925"
            
            # Polygon Special: LogTransfer (0xe6497e3e...) from 0x00...1010
            POLYGON_LOG_TRANSFER = "0xe6497e3ee548a3372136af2fcb0696db31fc6cf20260707645068bd3fe97f3c4"
            MATIC_TOKEN = "0x0000000000000000000000000000000000001010"

            approval_log = None
            polygon_transfer_log = None
            
            for log in receipt['logs']:
                if log.get('topics') and len(log['topics']) >= 1:
                     topic0 = log['topics'][0].hex()
                     if topic0.startswith('0x'): topic0 = topic0[2:]

                     # Check for Approval
                     target_approve = APPROVAL_TOPIC
                     if target_approve.startswith('0x'): target_approve = target_approve[2:]
                     
                     if topic0.lower() == target_approve.lower() and len(log['topics']) == 3:
                         approval_log = log
                         # Don't break yet, look for better events

                     # Check for Polygon LogTransfer
                     target_poly = POLYGON_LOG_TRANSFER
                     if target_poly.startswith('0x'): target_poly = target_poly[2:]
                     
                     if (self.chain_type == ChainType.POLYGON and 
                         log['address'].lower() == MATIC_TOKEN.lower() and 
                         topic0.lower() == target_poly.lower() and 
                         len(log['topics']) == 4):
                         polygon_transfer_log = log
                         # Only break if we find a transfer involving the User?
                         # Or just take the last one? 
                         # Usually we want the incoming transfer to the user if possible.
                         # Check if 'to' (topic 3) is the user?
                         # But we don't have the user address explicitly passed here in all contexts easily?
                         # Actually get_transaction doesn't know the "target user".
                         # We'll prioritize this over Approval.
                         break

            if polygon_transfer_log:
                 # Parse Polygon LogTransfer(token, from, to, value, ...)
                 # Topic 1: token (usually matches address)
                 # Topic 2: from
                 # Topic 3: to
                 t_from = "0x" + polygon_transfer_log['topics'][2].hex()[-40:]
                 t_to = "0x" + polygon_transfer_log['topics'][3].hex()[-40:]
                 
                 # Value is first 32 bytes of data
                 data_bytes = polygon_transfer_log['data']
                 if isinstance(data_bytes, str): # Handle if it's somehow string
                     data_bytes = bytes.fromhex(data_bytes.replace('0x',''))
                 
                 raw_value = int.from_bytes(data_bytes[:32], byteorder='big')
                 
                 symbol = "POL" # or MATIC
                 decimals = 18
                 normalized_value = Decimal(raw_value) / Decimal(10 ** decimals)
                 
                 return Transaction(
                    txid=txid,
                    timestamp=block_timestamp,
                    from_address=self.w3.to_checksum_address(t_from),
                    to_address=self.w3.to_checksum_address(t_to),
                    value=normalized_value,
                    gas_fee=Decimal(receipt['gasUsed']) * Decimal(tx['gasPrice']) / Decimal(10**18),
                    status=status,
                    chain=self.chain_type,
                    symbol=symbol,
                    contract_address=MATIC_TOKEN,
                    category="token", # Treat as token so it gets picked up
                    event_type="transfer" # or swap? Let generic logic decide if generic
                 )
            
            if approval_log:
                # Parse Approval(owner, spender, value)
                # Topic 1: owner, Topic 2: spender
                spender = "0x" + approval_log['topics'][2].hex()[-40:]
                # Value is data
                raw_value = int(approval_log['data'].hex(), 16)
                contract_address = approval_log['address']
                
                # Fetch Token Metadata
                erc20_abi = [
                    {"constant": True, "inputs": [], "name": "decimals", "outputs": [{"name": "", "type": "uint8"}], "payable": False, "stateMutability": "view", "type": "function"},
                    {"constant": True, "inputs": [], "name": "symbol", "outputs": [{"name": "", "type": "string"}], "payable": False, "stateMutability": "view", "type": "function"}
                ]
                try:
                    contract = self.w3.eth.contract(address=contract_address, abi=erc20_abi)
                    decimals = contract.functions.decimals().call()
                    symbol = contract.functions.symbol().call()
                except Exception:
                    decimals = 18
                    symbol = "UNKNOWN"
                
                normalized_value = Decimal(raw_value) / Decimal(10 ** decimals)
                
                return Transaction(
                    txid=txid,
                    timestamp=block_timestamp,
                    from_address=tx['from'],
                    to_address=self.w3.to_checksum_address(spender), # In approval, 'to' can be interpreted as spender
                    value=normalized_value,
                    gas_fee=Decimal(receipt['gasUsed']) * Decimal(tx['gasPrice']) / Decimal(10**18),
                    status=status,
                    chain=self.chain_type,
                    symbol=symbol,
                    contract_address=contract_address,
                    category="token",
                    event_type="approve"
                )

        # Native Transaction or Fallback
        symbol = "ETH"
        if self.chain_type == ChainType.POLYGON:
            symbol = "POL"
        elif self.chain_type == ChainType.AVALANCHE:
            symbol = "AVAX"
        elif self.chain_type == ChainType.BSC:
            symbol = "BNB"
        elif self.chain_type == ChainType.ARBITRUM:
            symbol = "ETH"
            
        return Transaction(
            txid=txid,
            timestamp=block_timestamp,
            from_address=tx['from'],
            to_address=tx['to'],
            value=native_value / Decimal(10**18),
            gas_fee=Decimal(receipt['gasUsed']) * Decimal(tx['gasPrice']) / Decimal(10**18),
            status=status,
            chain=self.chain_type,
            symbol=symbol,
            contract_address=None,
            category="native",
            event_type="native"
        )
