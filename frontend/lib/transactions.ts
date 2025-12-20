import { supabase } from './supabase'

export async function getTransaction(id: string) {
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
