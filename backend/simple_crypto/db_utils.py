import os
import sys
from typing import Optional, Dict, Any
from dotenv import load_dotenv
from supabase import create_client, Client

# Add src to path if needed (though usually handled by execution context)
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

load_dotenv()

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")

_client: Optional[Client] = None
_chain_cache: Dict[str, int] = {}
_asset_cache: Dict[str, int] = {}
_wallet_cache: Dict[str, str] = {} # address -> wallet_id

def get_supabase() -> Client:
    global _client
    if _client is None:
        if not SUPABASE_URL or not SUPABASE_KEY:
            raise ValueError("SUPABASE_URL and SUPABASE_KEY must be set in .env")
        _client = create_client(SUPABASE_URL, SUPABASE_KEY)
    return _client

def get_chain_id(slug: str) -> Optional[int]:
    """Get chain ID from DB by slug (e.g., 'ethereum', 'polygon')."""
    if slug in _chain_cache:
        return _chain_cache[slug]
    
    sb = get_supabase()
    # chains table: id, slug, ...
    res = sb.table("chains").select("id").eq("slug", slug).execute()
    if res.data and len(res.data) > 0:
        cid = res.data[0]['id']
        _chain_cache[slug] = cid
        return cid
    return None

def get_asset_id(symbol: str) -> Optional[int]:
    """
    Get asset ID from DB by symbol (e.g., 'ETH', 'USDT').
    Note: purely symbol based for now. ideally should check contract address too.
    """
    if symbol in _asset_cache:
        return _asset_cache[symbol]
    
    sb = get_supabase()
    res = sb.table("assets").select("id").eq("symbol", symbol).execute()
    if res.data and len(res.data) > 0:
        aid = res.data[0]['id']
        _asset_cache[symbol] = aid
        return aid
    
    # Check if we should auto-register? For now, return None
    print(f"Warning: Asset {symbol} not found in DB.")
    return None

def ensure_wallet(user_id: str, chain_id: int, address: str, name: str) -> str:
    """
    Ensure wallet exists for user and return wallet_id.
    """
    key = f"{chain_id}_{address}"
    if key in _wallet_cache:
        return _wallet_cache[key]
    
    sb = get_supabase()
    # Check if exists
    res = sb.table("wallets").select("id")\
        .eq("user_id", user_id)\
        .eq("chain_id", chain_id)\
        .eq("address", address)\
        .execute()
        
    if res.data and len(res.data) > 0:
        wid = res.data[0]['id']
        _wallet_cache[key] = wid
        return wid
    
    # Create
    data = {
        "user_id": user_id,
        "chain_id": chain_id,
        "address": address,
        "name": name,
        "wallet_type": "onchain",
        "is_own": True
    }
    res = sb.table("wallets").insert(data).execute()
    wid = res.data[0]['id']
    _wallet_cache[key] = wid
    return wid

def get_asset_by_contract(chain_id: int, contract_address: str) -> Optional[int]:
    """
    Get asset ID from DB by chain_id and contract_address.
    """
    if not contract_address:
        return None
        
    contract_address = contract_address.lower()
    start_key = f"c_{chain_id}_{contract_address}"
    
    # We can reuse _asset_cache but maybe cleaner to have separate or prefix?
    # Let's use a separate cache key format in _asset_cache or a new dict?
    # Using _asset_cache with a prefix is fine.
    
    if start_key in _asset_cache:
        return _asset_cache[start_key]
    
    sb = get_supabase()
    res = sb.table("asset_contracts")\
        .select("asset_id")\
        .eq("chain_id", chain_id)\
        .ilike("contract_address", contract_address)\
        .execute()
        
    if res.data and len(res.data) > 0:
        aid = res.data[0]['asset_id']
        _asset_cache[start_key] = aid
        return aid
        
    return None
