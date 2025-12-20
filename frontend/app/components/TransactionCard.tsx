import { UnifiedTransaction } from '../types'
import { ArrowDownLeft, ArrowUpRight } from 'lucide-react'
import { cn } from '@/lib/utils'
import Link from 'next/link'

// Helper for date formatting
const formatDate = (dateString: string) => {
    const date = new Date(dateString)
    return new Intl.DateTimeFormat('ja-JP', {
        month: 'short',
        day: 'numeric',
        hour: '2-digit',
        minute: '2-digit',
    }).format(date)
}

export default function TransactionCard({ tx }: { tx: UnifiedTransaction }) {
    const isSend = tx.mainDirection === 'out'
    const isReceive = tx.mainDirection === 'in'

    // Status color mapping
    const statusColor = "text-green-600" // Assuming confirmed for now as per schema

    return (
        <Link href={`/transactions/${tx.id}`} className="block mb-3" prefetch={false}>
            <div className="bg-card text-card-foreground border border-border rounded-xl p-4 shadow-sm hover:shadow-md transition-shadow cursor-pointer">
                <div className="flex items-start justify-between gap-3">
                    <div className="flex items-start gap-3 flex-1">
                        <div
                            className={cn(
                                "p-2 rounded-full",
                                isSend ? "bg-red-50" : "bg-green-50"
                            )}
                        >
                            {isSend ? (
                                <ArrowUpRight className="w-5 h-5 text-red-600" />
                            ) : (
                                <ArrowDownLeft className="w-5 h-5 text-green-600" />
                            )}
                        </div>

                        <div className="flex-1 min-w-0">
                            <div className="flex items-center justify-between mb-1">
                                <span className="font-medium">
                                    {isSend ? "送信" : "受信"}
                                </span>
                                <span className={cn(
                                    "font-medium",
                                    isSend ? "text-red-600" : "text-green-600"
                                )}>
                                    {isSend ? "-" : "+"}
                                    {tx.summary.replace(/^(Received|Sent|Swap)\s/, '')}
                                </span>
                            </div>

                            <div className="text-xs text-muted-foreground mb-1 line-clamp-1">
                                {tx.summary}
                            </div>

                            <div className="flex items-center justify-between mt-2">
                                <span className="text-xs text-muted-foreground">
                                    {formatDate(tx.executed_at)}
                                </span>
                                <div className="flex items-center gap-2">
                                    {tx.wallet && (
                                        <span className="text-xs text-muted-foreground bg-muted px-2 py-0.5 rounded-full">
                                            {tx.wallet.name}
                                        </span>
                                    )}
                                </div>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
        </Link>
    )
}
