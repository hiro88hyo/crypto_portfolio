import { getTransaction } from '@/lib/transactions'
import Modal from '@/app/components/Modal'
import TransactionDetailView from '@/app/components/TransactionDetailView'

export default async function TransactionModal({ params }: { params: Promise<{ id: string }> }) {
    const { id } = await params
    const tx = await getTransaction(id)

    if (!tx) return null

    return (
        <Modal>
            <TransactionDetailView tx={tx} isModal={true} />
        </Modal>
    )
}
