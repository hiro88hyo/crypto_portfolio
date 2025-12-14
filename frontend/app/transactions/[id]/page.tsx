import { supabase } from '@/lib/supabase'
import Link from 'next/link'
import { ArrowLeft, ExternalLink } from 'lucide-react'
import { notFound } from 'next/navigation'
import clsx from 'clsx'

async function getTransaction(id: string) {
    const { data, error } = await supabase
        .from('transactions')
        .select(`
      *,
      chain:chains(*),
      entries:transaction_entries(
        *,
        asset:assets(*),
        wallet:wallets(*)
      )
    `)
        .eq('id', id)
        .single()

    if (error || !data) return null
    return data
}

// Logic to build explorer URL
function getExplorerUrl(chainSlug: string, txHash: string) {
    // Mapping of slug to explorer base URL
    // Ideally this should be in the 'chains' table (explorer_url), but it's not in the schema provided.
    // I will hardcode common ones or try to infer.
    // Schema had 'explorer_url' in Python code but not clearly in SQL shown (Wait, SQL had 'chains(..., evm_chain_id)').
    // I'll make a helper map here.
    const explorers: Record<string, string> = {
        'ethereum': 'https://etherscan.io/tx/',
        'polygon': 'https://polygonscan.com/tx/',
        'bsc': 'https://bscscan.com/tx/',
        'avalanche': 'https://snowtrace.io/tx/',
        'bitcoin': 'https://mempool.space/tx/',
        'solana': 'https://solscan.io/tx/'
    }
    // Fallback if chain slug matches but not in list (unlikely for now)
    const base = explorers[chainSlug]
    if (base) return base + txHash
    return null
}

export default async function TransactionDetail({ params }: { params: Promise<{ id: string }> }) {
    const { id } = await params
    const tx = await getTransaction(id)

    if (!tx) notFound()

    const explorerUrl = tx.chain && tx.tx_hash ? getExplorerUrl(tx.chain.slug, tx.tx_hash) : null

    return (
        <main className="container pb-10">
            {/* Header */}
            <header className="sticky top-0 z-10 py-6 bg-transparent mb-2 flex items-center gap-4">
                <Link href="/" className="p-2 -ml-2 rounded-full hover:bg-gray-100 transition-colors text-gray-900">
                    <ArrowLeft size={28} />
                </Link>
                <h1 className="text-2xl font-bold text-gray-900">Details</h1>
            </header>

            <div className="space-y-6">
                {/* Main Info */}
                <section className="bg-card border border-border rounded-xl p-8 shadow-sm relative overflow-hidden">
                    <div className="absolute top-0 right-0 p-32 bg-primary/10 blur-[100px] rounded-full pointer-events-none -mr-16 -mt-16"></div>

                    <div className="relative z-10 w-full">
                        <div className="text-sm text-muted-foreground font-medium mb-1 tracking-wider uppercase">Executed At</div>
                        <div className="text-2xl font-semibold text-foreground mb-6">
                            {new Date(tx.executed_at).toLocaleString('ja-JP')}
                        </div>

                        <div className="text-sm text-muted-foreground font-medium mb-1 tracking-wider uppercase">Blockchain</div>
                        <div className="text-xl font-medium text-foreground mb-6 capitalize flex items-center gap-2">
                            {tx.chain?.name || 'Unknown'}
                            <span className="text-xs bg-muted px-2 py-1 rounded-md text-muted-foreground border border-border">
                                {tx.chain?.slug}
                            </span>
                        </div>

                        {tx.note && (
                            <>
                                <div className="text-sm text-muted-foreground font-medium mb-2 tracking-wider uppercase">Note</div>
                                <div className="text-base mb-6 bg-muted border border-border p-4 rounded-xl text-foreground">
                                    {tx.note}
                                </div>
                            </>
                        )}

                        {explorerUrl && (
                            <a
                                href={explorerUrl}
                                target="_blank"
                                rel="noopener noreferrer"
                                className="inline-flex items-center gap-2 text-primary hover:text-primary/80 transition-colors mt-2 font-bold text-lg group"
                            >
                                View on Explorer
                                <ExternalLink size={18} className="group-hover:translate-x-1 transition-transform" />
                            </a>
                        )}
                    </div>
                </section>

                {/* Entries */}
                <section>
                    <h2 className="text-lg font-bold text-muted-foreground mb-4 px-2 uppercase tracking-widest text-xs">Transaction Entries</h2>
                    <div className="space-y-3">
                        {tx.entries?.map((entry: any) => (
                            <div key={entry.id} className="bg-card border border-border rounded-xl p-5 flex justify-between items-center group hover:shadow-md transition-all">
                                <div>
                                    <div className="font-bold text-xl text-foreground mb-1 flex items-center gap-2">
                                        {entry.asset?.symbol}
                                        <span className={clsx(
                                            "text-xs px-2 py-0.5 rounded-full font-bold uppercase",
                                            entry.direction === 'in' ? "bg-green-100 text-green-700" : "bg-red-100 text-red-700"
                                        )}>
                                            {entry.direction}
                                        </span>
                                    </div>
                                    <div className="text-sm text-muted-foreground font-medium">
                                        {entry.wallet?.name}
                                    </div>
                                </div>
                                <div className={clsx(
                                    "text-2xl font-mono font-bold tracking-tight",
                                    entry.direction === 'in' ? "text-green-600" : "text-red-600"
                                )}>
                                    {entry.direction === 'in' ? '+' : '-'}{parseFloat(entry.quantity).toLocaleString()}
                                </div>
                            </div>
                        ))}
                    </div>
                </section>
            </div>
        </main>
    )
}
