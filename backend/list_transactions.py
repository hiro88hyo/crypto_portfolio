import sys
import os
from datetime import datetime
import simple_crypto.db_utils as db

# Add src path
sys.path.append(os.path.join(os.path.dirname(__file__)))

def main():
    sb = db.get_supabase()
    user_id = os.getenv("IMPORTER_USER_ID")
    
    if not user_id:
        print("Error: IMPORTER_USER_ID not set in .env")
        sys.exit(1)

    print(f"Fetching wallets for user {user_id}...")

    # 1. Get Wallets
    # Join with chains to get chain name
    res_wallets = sb.table("wallets").select("*, chains(name, slug)").eq("user_id", user_id).execute()
    #res_wallets = sb.table("wallets").select("*, chains(name, slug)").execute()
    wallets = res_wallets.data

    if not wallets:
        print("No wallets found.")
        return

    for wallet in wallets:
        chain_info = wallet.get('chains') or {}
        chain_name = chain_info.get('name', 'Unknown Chain')
        print("\n" + "="*60)
        print(f" Wallet: {wallet['name']}")
        print(f" Address: {wallet['address']}")
        print(f" Chain: {chain_name}")
        print("="*60)

        # 2. Get Entries for this wallet
        # We want to see history of movements for this wallet.
        # Select entries, join with transactions (for date, hash) and assets (for symbol)
        # Order by transactions.executed_at DESC
        
        # Note: Sorting by joined column in Supabase (Postgrest) can be tricky.
        # But we can sort by created_at or try to sort by the nested column if supported,
        # or simplified: sort by stored created_at of entry, or fetch and sort in python.
        # Fetching all might be heavy eventually, but fine for now.
        
        res_entries = sb.table("transaction_entries")\
            .select("*, transactions(*), assets(*)")\
            .eq("wallet_id", wallet['id'])\
            .order("created_at", desc=True)\
            .execute()
            
        entries = res_entries.data
        
        # Sort by executed_at in python just to be sure (since we ordered by created_at)
        entries.sort(key=lambda x: x.get('transactions', {}).get('executed_at', ''), reverse=True)

        if not entries:
            print("  (No transactions)")
            continue

        for entry in entries:
            tx = entry.get('transactions', {})
            asset = entry.get('assets', {})
            
            date_str = tx.get('executed_at', '????-??-??')
            tx_hash = tx.get('tx_hash', '---')
            # Shorten hash
            if tx_hash and len(tx_hash) > 10:
                tx_hash = tx_hash[:6] + "..." + tx_hash[-4:]
            
            direction = entry['direction'].upper()
            qty = float(entry['quantity'])
            symbol = asset.get('symbol', '???')
            role = entry['role']

            # Filter spam: 0 amount transfers
            if role == 'transfer' and qty == 0:
                continue
            
            # Format: [Date] [Hash] [IN/OUT] 100.0 ETH (transfer)
            print(f"  {date_str} [{tx_hash}] {direction:3} {qty:,.4f} {symbol} ({role})")

if __name__ == "__main__":
    main()
