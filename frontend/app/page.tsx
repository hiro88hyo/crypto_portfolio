import { supabase } from '../lib/supabase'
import { Wallet, Transaction, UnifiedTransaction } from './types'
import TransactionCard from './components/TransactionCard'
import WalletSelector from './components/WalletSelector'
import Link from 'next/link'
import clsx from 'clsx'
import { Wallet as WalletIcon, Inbox, LogOut } from 'lucide-react'
import { createClient } from '../utils/supabase/server'
import { redirect } from 'next/navigation'


// Fetch logic
async function getWallets() {
  const { data, error } = await supabase
    .from('wallets')
    .select('*, chain:chains(*)')
    .order('name')

  if (error) console.error('Error fetching wallets', error)
  return (data as Wallet[]) || []
}

async function getTransactions(walletId?: string, page: number = 1, limit: number = 25) {
  const from = (page - 1) * limit
  const to = from + limit - 1

  let query = supabase
    .from('transactions')
    .select(`
      *,
      chain:chains(*),
      entries:transaction_entries(
        *,
        asset:assets(*),
        wallet:wallets(*)
      )
    `, { count: 'exact' })
    .order('executed_at', { ascending: false })
    .range(from, to)

  if (walletId) {
    query = supabase.from('transactions').select(`
      *,
      chain:chains(*),
      entries:transaction_entries!inner(
        *,
        asset:assets(*),
        wallet:wallets(*)
      )
    `, { count: 'exact' })
      .eq('entries.wallet_id', walletId)
      .order('executed_at', { ascending: false })
      .range(from, to)
  }

  const { data, count, error } = await query
  if (error) {
    console.error('Error fetching transactions', error)
    return { transactions: [], count: 0 }
  }
  return { transactions: (data as any[]) || [], count: count || 0 }
}

// Summary Generation Logic
function enrichTransactions(rawTxs: any[]): UnifiedTransaction[] {
  return rawTxs.map(tx => {
    // Determine main entry
    const entries = tx.entries || []
    const ins = entries.filter((e: any) => e.direction === 'in')
    const outs = entries.filter((e: any) => e.direction === 'out')

    let summary = 'Unknown Transaction'
    let mainDirection: 'in' | 'out' | 'trade' = 'trade'
    let mainAssetSymbol = ''

    if (ins.length > 0 && outs.length > 0) {
      mainDirection = 'trade'
      // Example: Swap 1 ETH -> 2000 USDC
      const inSymbol = ins[0].asset?.symbol || '?'
      const outSymbol = outs[0].asset?.symbol || '?'
      const outQty = parseFloat(outs[0].quantity)
      const inQty = parseFloat(ins[0].quantity)
      summary = `${outQty} ${outSymbol} → ${inQty} ${inSymbol} を交換`
      mainAssetSymbol = outSymbol
    } else if (ins.length > 0) {
      mainDirection = 'in'
      const e = ins[0]
      const qty = parseFloat(e.quantity).toLocaleString()
      const symbol = e.asset?.symbol || '?'
      summary = `${qty} ${symbol} を受取`
      mainAssetSymbol = symbol
    } else if (outs.length > 0) {
      mainDirection = 'out'
      // Check if it's just fee? Usually a transfer has a main asset out.
      // If role is 'fee', it might be just gas. But usually 'transfer' or 'trade'.
      const e = outs.find((t: any) => t.role !== 'fee') || outs[0]
      const qty = parseFloat(e.quantity).toLocaleString()
      const symbol = e.asset?.symbol || '?'
      summary = `${qty} ${symbol} を送信`
      mainAssetSymbol = symbol
    }

    // Determine primary wallet (use the first valid wallet found in entries)
    const mainWallet = entries.find((e: any) => e.wallet)?.wallet

    return {
      ...tx,
      summary,
      mainDirection,
      mainAssetSymbol,
      wallet: mainWallet
    }
  })
}

export default async function Home({ searchParams }: { searchParams: Promise<{ wallet?: string, page?: string }> }) {
  const supabase = await createClient()
  const { data: { user }, error } = await supabase.auth.getUser()

  if (error || !user) {
    redirect('/login')
  }

  const { wallet, page } = await searchParams
  const selectedWalletId = wallet
  const currentPage = Number(page) || 1
  const ITEMS_PER_PAGE = 25

  const wallets = await getWallets()
  const { transactions: rawTransactions, count } = await getTransactions(selectedWalletId, currentPage, ITEMS_PER_PAGE)
  const transactions = enrichTransactions(rawTransactions)
  const totalPages = Math.ceil((count || 0) / ITEMS_PER_PAGE)

  const getWalletName = () => {
    if (!selectedWalletId || selectedWalletId === "all") return "すべてのウォレット"
    return wallets.find((w) => w.id === selectedWalletId)?.name || ""
  }

  return (
    <div className="min-h-screen bg-gray-50 flex flex-col">
      {/* Header */}
      <div className="bg-gradient-to-r from-blue-600 to-purple-600 text-white px-4 py-6 shadow-lg">
        <div className="max-w-md mx-auto">
          <div className="flex items-center gap-3 mb-6">
            <WalletIcon className="w-8 h-8" />
            <h1 className="text-xl font-bold">仮想通貨ポートフォリオ</h1>
          </div>

          <div className="flex justify-between items-center mb-4 text-sm text-blue-100">
            <span>{user.email}</span>
            <form action="/auth/signout" method="post">
              <button className="flex items-center gap-1 hover:text-white transition-colors">
                <LogOut className="w-4 h-4" />
                Sign out
              </button>
            </form>
          </div>

          <WalletSelector wallets={wallets} selectedId={selectedWalletId} />
        </div>
      </div>

      {/* Transaction List */}
      <div className="flex-1 overflow-hidden">
        <div className="max-w-md mx-auto h-full flex flex-col">
          <div className="px-4 py-6">
            <h2 className="text-gray-900 font-bold text-lg">トランザクション履歴</h2>
            <p className="text-sm text-gray-500 mt-1">
              {getWalletName()}
            </p>
          </div>

          <div className="flex-1 overflow-y-auto px-4 pb-6">
            {transactions.length > 0 ? (
              <div className="space-y-3">
                {transactions.map((tx) => (
                  <TransactionCard key={tx.id} tx={tx} />
                ))}

                {/* Pagination Controls */}
                <div className="flex justify-center items-center gap-4 py-4 pt-6">
                  {currentPage > 1 ? (
                    <Link
                      href={{
                        query: { ...await searchParams, page: currentPage - 1 }
                      }}
                      className="px-4 py-2 bg-white border border-gray-300 rounded-lg text-sm font-medium text-gray-700 hover:bg-gray-50"
                    >
                      前のページ
                    </Link>
                  ) : (
                    <button disabled className="px-4 py-2 bg-gray-100 border border-gray-200 rounded-lg text-sm font-medium text-gray-400 cursor-not-allowed">
                      前のページ
                    </button>
                  )}

                  <span className="text-sm text-gray-600">
                    {currentPage} / {totalPages || 1}
                  </span>

                  {currentPage < totalPages ? (
                    <Link
                      href={{
                        query: { ...await searchParams, page: currentPage + 1 }
                      }}
                      className="px-4 py-2 bg-white border border-gray-300 rounded-lg text-sm font-medium text-gray-700 hover:bg-gray-50"
                    >
                      次のページ
                    </Link>
                  ) : (
                    <button disabled className="px-4 py-2 bg-gray-100 border border-gray-200 rounded-lg text-sm font-medium text-gray-400 cursor-not-allowed">
                      次のページ
                    </button>
                  )}
                </div>
              </div>
            ) : (
              <div className="flex flex-col items-center justify-center py-16 text-gray-400">
                <Inbox className="w-16 h-16 mb-4" />
                <p>トランザクションがありません</p>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  )
}
