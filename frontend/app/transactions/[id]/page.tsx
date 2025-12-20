import { getTransaction } from '@/lib/transactions'
import { notFound } from 'next/navigation'
import TransactionDetailView from '@/app/components/TransactionDetailView'

export default async function TransactionDetail({ params }: { params: Promise<{ id: string }> }) {
    const { id } = await params
    const tx = await getTransaction(id)

    if (!tx) notFound()

    return (
        <main className="min-h-screen bg-gray-50">
            <TransactionDetailView tx={tx} />
        </main>
    )
}
