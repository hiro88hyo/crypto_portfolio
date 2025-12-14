export type Asset = {
    id: number
    symbol: string
    name: string
    asset_type: 'crypto' | 'stablecoin' | 'fiat'
    decimals?: number // from joined asset_contracts if needed
    price_jpy?: number // computed or fetched
}

export type Chain = {
    id: number
    slug: string
    name: string
}

export type Wallet = {
    id: string
    name: string
    address: string
    chain_id: number
    chain?: Chain
}

export type TransactionEntry = {
    id: string
    transaction_id: string
    wallet_id: string | null
    asset_id: number
    direction: 'in' | 'out'
    quantity: number
    asset?: Asset
}

export type Transaction = {
    id: string
    executed_at: string
    kind: string
    tx_hash: string | null
    chain?: Chain
    entries?: TransactionEntry[]
}

// Helper types for UI
export type UnifiedTransaction = Transaction & {
    summary: string
    totalValueJpy?: number
    mainAssetSymbol?: string
    mainDirection?: 'in' | 'out' | 'trade'
    wallet?: Wallet
}
