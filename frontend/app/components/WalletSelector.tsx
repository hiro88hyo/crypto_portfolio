"use client"

import * as React from "react"
import { useRouter } from 'next/navigation'
import {
    Select,
    SelectContent,
    SelectItem,
    SelectTrigger,
    SelectValue,
    SelectPortal,
} from "@radix-ui/react-select"
import { Wallet as WalletIcon, ChevronDown } from "lucide-react"
import { Wallet } from '../types'
import { cn } from "@/lib/utils"

interface WalletSelectorProps {
    wallets: Wallet[]
    selectedId?: string
}

export default function WalletSelector({ wallets, selectedId }: WalletSelectorProps) {
    const router = useRouter()

    const onWalletChange = (walletId: string) => {
        if (walletId === 'all') {
            router.push('/')
        } else {
            router.push(`/?wallet=${walletId}`)
        }
    }

    const getDisplayValue = () => {
        if (!selectedId || selectedId === "all") return "すべてのウォレット"
        const wallet = wallets.find((w) => w.id === selectedId)
        return wallet?.name || "ウォレットを選択"
    }

    return (
        <Select value={selectedId || 'all'} onValueChange={onWalletChange}>
            <SelectTrigger className="flex items-center justify-between w-full px-4 py-3 bg-white border border-gray-200 rounded-lg shadow-sm hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-blue-500">
                <div className="flex items-center gap-3">
                    <WalletIcon className="w-5 h-5 text-gray-600" />
                    <span className="text-gray-900 text-sm font-medium">{getDisplayValue()}</span>
                </div>
                <ChevronDown className="w-5 h-5 text-gray-400" />
            </SelectTrigger>
            <SelectPortal>
                <SelectContent className="bg-white border border-gray-200 rounded-lg shadow-lg overflow-hidden z-50 min-w-[300px]" position="popper">
                    <SelectItem
                        value="all"
                        className="px-4 py-3 cursor-pointer hover:bg-gray-50 focus:bg-gray-50 outline-none data-[highlighted]:bg-gray-50 flex items-center"
                    >
                        <span className="text-gray-900 text-sm">すべてのウォレット</span>
                    </SelectItem>
                    {wallets.map((w) => (
                        <SelectItem
                            key={w.id}
                            value={w.id}
                            className="px-4 py-3 cursor-pointer hover:bg-gray-50 focus:bg-gray-50 outline-none border-t border-gray-100 data-[highlighted]:bg-gray-50 block"
                        >
                            <div className="flex flex-col gap-0.5">
                                <span className="text-gray-900 text-sm font-medium">{w.name}</span>
                                <span className="text-xs text-gray-500 font-mono">{w.address.slice(0, 8)}...{w.address.slice(-6)}</span>
                            </div>
                        </SelectItem>
                    ))}
                </SelectContent>
            </SelectPortal>
        </Select>
    )
}
