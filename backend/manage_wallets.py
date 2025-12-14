import sys
import os
import argparse
from dotenv import load_dotenv

# Add src to path
sys.path.append(os.path.join(os.path.dirname(__file__), 'simple_crypto'))
sys.path.append(os.path.dirname(__file__))

import simple_crypto.db_utils as db

def list_wallets(user_id):
    sb = db.get_supabase()
    # Fetch wallets with chain info
    res = sb.table("wallets").select("*, chains(name, slug)").eq("user_id", user_id).order("created_at").execute()
    wallets = res.data

    if not wallets:
        print("No wallets found.")
        return

    print(f"{'ID':<38} | {'Name':<20} | {'Chain':<15} | {'Type':<10} | {'Address'}")
    print("-" * 120)
    for w in wallets:
        chain = w.get('chains')
        chain_slug = chain.get('slug') if chain else "N/A"
        print(f"{w['id']:<38} | {w['name']:<20} | {chain_slug:<15} | {w['wallet_type']:<10} | {w['address']}")

def add_wallet(user_id):
    sb = db.get_supabase()
    
    # 1. Ask for details
    print("Adding a new wallet...")
    name = input("Wallet Name (e.g. My Metamask): ").strip()
    if not name:
        print("Name is required.")
        return

    address = input("Wallet Address: ").strip()
    if not address:
        print("Address is required.")
        return

    print("Available Chains (Slug):")
    chains_res = sb.table("chains").select("slug, name").execute()
    known_slugs = []
    if chains_res.data:
        for c in chains_res.data:
            print(f" - {c['slug']} ({c['name']})")
            known_slugs.append(c['slug'])
    
    chain_slug = input("Chain Slug (e.g. ethereum): ").strip().lower()
    chain_id = None
    if chain_slug:
        chain_id = db.get_chain_id(chain_slug)
        if not chain_id:
            print(f"Error: Chain '{chain_slug}' not found.")
            return

    wallet_type = input("Wallet Type [onchain/cex/other] (default: onchain): ").strip().lower()
    if not wallet_type:
        wallet_type = "onchain"
    
    if wallet_type not in ['onchain', 'cex', 'other']:
        print("Invalid wallet type.")
        return

    # 2. Insert
    # db.ensure_wallet checks existence but we want to force add or handle explicit add
    # let's just use insert directly to be sure
    
    new_wallet = {
        "user_id": user_id,
        "name": name,
        "address": address,
        "chain_id": chain_id,
        "wallet_type": wallet_type,
        "is_own": True
    }

    try:
        res = sb.table("wallets").insert(new_wallet).execute()
        if res.data:
            print(f"Successfully added wallet: {res.data[0]['id']}")
        else:
            print("Failed to add wallet.")
    except Exception as e:
        print(f"Error adding wallet: {e}")

def delete_wallet(user_id):
    sb = db.get_supabase()
    
    identifier = input("Enter Wallet ID or Address to delete: ").strip()
    if not identifier:
        print("Identifier required.")
        return

    # Try to find the wallet first
    # Check if UUID
    is_uuid = False
    if len(identifier) == 36 and '-' in identifier:
        is_uuid = True
    
    query = sb.table("wallets").select("*").eq("user_id", user_id)
    if is_uuid:
        query = query.eq("id", identifier)
    else:
        query = query.eq("address", identifier)
    
    res = query.execute()
    wallets = res.data
    
    if not wallets:
        print("Wallet not found.")
        return

    if len(wallets) > 1:
        print("Multiple wallets found with that address:")
        for w in wallets:
             print(f"{w['id']} - {w['name']} ({w['chain_id']})")
        print("Please use ID to delete specific wallet.")
        return

    target = wallets[0]
    confirm = input(f"Are you sure you want to delete '{target['name']}' ({target['address']})? [y/N]: ")
    if confirm.lower() != 'y':
        print("Cancelled.")
        return

    try:
        sb.table("wallets").delete().eq("id", target['id']).execute()
        print("Wallet deleted.")
    except Exception as e:
        print(f"Error deleting wallet: {e}")


def main():
    load_dotenv()
    user_id = os.getenv("IMPORTER_USER_ID")
    if not user_id:
        print("Error: IMPORTER_USER_ID not set in .env")
        sys.exit(1)

    parser = argparse.ArgumentParser(description="Manage Wallets")
    subparsers = parser.add_subparsers(dest="command", help="Command to run")

    subparsers.add_parser("list", help="List all wallets")
    subparsers.add_parser("add", help="Add a new wallet")
    subparsers.add_parser("delete", help="Delete a wallet")

    args = parser.parse_args()

    if args.command == "list":
        list_wallets(user_id)
    elif args.command == "add":
        add_wallet(user_id)
    elif args.command == "delete":
        delete_wallet(user_id)
    else:
        parser.print_help()

if __name__ == "__main__":
    main()
