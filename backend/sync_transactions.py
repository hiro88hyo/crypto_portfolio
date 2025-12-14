import sys
import os
import argparse
from datetime import datetime, timezone
from decimal import Decimal
import json

# Add src to path
sys.path.append(os.path.join(os.path.dirname(__file__), 'simple_crypto'))
sys.path.append(os.path.dirname(__file__))

from simple_crypto.client import CryptoClient
from simple_crypto.models import Transaction, ChainType
import simple_crypto.db_utils as db

def main():
    parser = argparse.ArgumentParser(description="Sync wallet transactions to Supabase")
    parser.add_argument("chain", nargs="?", help="Chain name (ethereum, polygon, avalanche, bsc)")
    parser.add_argument("address", nargs="?", help="Wallet address")
    args = parser.parse_args()

    user_id = os.getenv("IMPORTER_USER_ID")
    if not user_id:
        print("Error: IMPORTER_USER_ID not set in .env")
        sys.exit(1)

    sb = db.get_supabase()

    chain_slug = args.chain
    address = args.address
    wallet_id = None

    # Interactive mode if arguments are missing
    if not chain_slug or not address:
        print(f"Fetching wallets for user {user_id}...")
        res_wallets = sb.table("wallets").select("*, chains(name, slug)").eq("user_id", user_id).execute()
        #res_wallets = sb.table("wallets").select("*, chains(name, slug)").execute()
        wallets = res_wallets.data
        
        if not wallets:
            print("No wallets found in DB.")
            sys.exit(0)

        print("\nSelect a wallet to sync:")
        for i, w in enumerate(wallets):
            c_name = w.get('chains', {}).get('name', 'Unknown')
            print(f"{i + 1}. {w['name']} ({c_name}) - {w['address']}")

        try:
            choice = input("\nEnter number: ")
            idx = int(choice) - 1
            if 0 <= idx < len(wallets):
                selected = wallets[idx]
                address = selected['address']
                chain_slug = selected.get('chains', {}).get('slug')
                wallet_id = selected['id']
                if not chain_slug:
                     print("Error: Selected wallet has no associated chain slug.")
                     sys.exit(1)
            else:
                print("Invalid selection.")
                sys.exit(1)
        except ValueError:
            print("Invalid input.")
            sys.exit(1)
    else:
        chain_slug = chain_slug.lower()

    print(f"Starting sync for checking {chain_slug} address {address}...")

    # 1. Setup DB & Cache (if not already set)
    chain_id = db.get_chain_id(chain_slug)
    if not chain_id:
        print(f"Error: Chain '{chain_slug}' not found in DB.")
        sys.exit(1)
        
    if not wallet_id:
        wallet_id = db.ensure_wallet(user_id, chain_id, address, f"My {chain_slug} Wallet")
    
    print(f"Wallet ID: {wallet_id}")

    # 2. Fetch history
    client = CryptoClient(chain_slug)
    try:
        txs = client.get_history(address)
        print(f"Fetched {len(txs)} transactions from on-chain provider.")
    except Exception as e:
        print(f"Error fetching history: {e}")
        sys.exit(1)

    # 3. Process transactions
    new_count = 0
    skip_count = 0
    
    # Get native asset ID for gas interactions
    native_symbols = {
        "ethereum": "ETH",
        "polygon": "MATIC",
        "avalanche": "AVAX",
        "bsc": "BNB"
    }
    native_symbol = native_symbols.get(chain_slug, "ETH")
    native_asset_id = db.get_asset_id(native_symbol)
    if not native_asset_id:
        print(f"Warning: Native asset {native_symbol} not found in DB. Gas fees might fail.")

    for tx in txs:
        # Spam Check: Filter unknown tokens before checking DB or inserting
        is_known_system_contract = False
        MATIC_TOKEN = "0x0000000000000000000000000000000000001010"
        
        if chain_slug == 'polygon' and tx.contract_address and tx.contract_address.lower() == MATIC_TOKEN.lower():
            is_known_system_contract = True

        if tx.category == 'token' and tx.contract_address and not is_known_system_contract:
            # Check if we know this contract
            # We use chain_id from earlier
            known_asset_id = db.get_asset_by_contract(chain_id, tx.contract_address)
            if not known_asset_id:
                print(f"Skipping unknown token transaction {tx.txid} (Contract: {tx.contract_address})")
                continue

        # Check if TX exists using unique constraint (chain_id, tx_hash)
        res = sb.table("transactions").select("id").eq("chain_id", chain_id).eq("tx_hash", tx.txid).execute()
        
        transaction_id = None
        if res.data:
            print(f"Transaction {tx.txid[:10]}... exists. Checking entries...")
            transaction_id = res.data[0]['id']
        else:
            # Prepare Transaction Data
            tx_data = {
                "user_id": user_id,
                "source": "onchain",
                "chain_id": chain_id,
                "tx_hash": tx.txid,
                "executed_at": tx.timestamp.isoformat(),
                "kind": "transfer", # Simplified
                "note": f"Imported from {chain_slug}",
                "raw_data": json.loads(tx.model_dump_json())
            }
            
            try:
                # Insert Transaction
                tx_res = sb.table("transactions").insert(tx_data).execute()
                if not tx_res.data:
                    print(f"Failed to insert TX {tx.txid}")
                    continue
                    
                transaction_id = tx_res.data[0]['id']
            except Exception as e:
                print(f"Error inserting TX {tx.txid}: {e}")
                continue

        # Create Entries
        try:
            # Check if entries already exist for this wallet/transaction combo to avoid duplicates
            existing_entries = sb.table("transaction_entries").select("id").eq("transaction_id", transaction_id).eq("wallet_id", wallet_id).execute()
            if existing_entries.data:
                print(f"Entries for TX {tx.txid[:10]} already exist. Skipping.")
                skip_count += 1
                continue
            
            entries = []
            

            
            # 1. Gas Fee (if sent by me)
            # Normalize addresses
            is_sender = tx.from_address.lower() == address.lower()
            
            if is_sender and tx.gas_fee > 0 and native_asset_id:
                entries.append({
                    "transaction_id": transaction_id,
                    "wallet_id": wallet_id,
                    "asset_id": native_asset_id,
                    "direction": "out",
                    "quantity": float(tx.gas_fee),
                    "role": "fee",
                    "is_internal": False
                })

            # 2. Token/Native Transfer
            # Skip transfer entries for Approvals (they only cost gas)
            if tx.event_type != 'approve':
                # Resolve Asset ID
                asset_id = None
                
                is_polygon_native_token = (chain_slug == 'polygon' and 
                                           tx.contract_address and 
                                           tx.contract_address.lower() == "0x0000000000000000000000000000000000001010".lower())

                if tx.category == 'native' or is_polygon_native_token:
                    asset_id = native_asset_id
                else:
                    # Token
                    asset_id = db.get_asset_id(tx.symbol)
                
                if asset_id:
                    # Simple logic: If I am sender, it's OUT. If I am receiver, it's IN.
                    # If I am BOTH, it creates two entries? Or just ignore?
                    # Usually self-transfer is just gas fee.
                    
                    if is_sender:
                         entries.append({
                            "transaction_id": transaction_id,
                            "wallet_id": wallet_id,
                            "asset_id": asset_id,
                            "direction": "out",
                            "quantity": float(tx.value),
                            "role": "transfer",
                            "is_internal": False 
                        })
                    
                    if tx.to_address and tx.to_address.lower() == address.lower():
                        # If I sent to myself, this would duplicate quantity if I added both.
                        # But usually transaction_entries track MY balance change.
                        # If I sent to myself, net change is 0 (excluding gas).
                        # So I should handle that.
                        
                        if is_sender:
                            # Self transfer.
                            # Do we record IN and OUT? 
                            # Let's record IN as well so it balances?
                            # Or record 'is_internal'=True?
                            entries.append({
                                "transaction_id": transaction_id,
                                "wallet_id": wallet_id,
                                "asset_id": asset_id,
                                "direction": "in",
                                "quantity": float(tx.value),
                                "role": "transfer",
                                "is_internal": True
                            })
                        else:
                            # Receive from other
                             entries.append({
                                "transaction_id": transaction_id,
                                "wallet_id": wallet_id,
                                "asset_id": asset_id,
                                "direction": "in",
                                "quantity": float(tx.value),
                                "role": "transfer",
                                "is_internal": False
                            })
                else:
                    print(f"Skipping entry for {tx.symbol} (Asset not found)")

            if entries:
                sb.table("transaction_entries").insert(entries).execute()
            
            new_count += 1
            print(f"Imported TX: {tx.txid[:10]}...")

        except Exception as e:
            print(f"Error processing TX {tx.txid}: {e}")

    print(f"Sync complete. New: {new_count}, Skipped: {skip_count}")

if __name__ == "__main__":
    main()
