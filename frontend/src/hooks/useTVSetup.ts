import { useCallback, useState } from 'react'

import { addTV, discoverTVs, pairTV, removeTV } from '../services/tvApi'
import type { DiscoveredTV } from '../types/protocol'

export interface TVSetup {
    discovered: DiscoveredTV[] | null
    discovering: boolean
    pairingHost: string | null
    error: string | null
    discover: () => Promise<void>
    pair: (name: string, host: string, existingId?: string) => Promise<string | null>
    remove: (tvId: string) => Promise<boolean>
}

function errorMessage(error: unknown): string {
    return error instanceof Error ? error.message : 'Erro desconhecido'
}

export function useTVSetup(): TVSetup {
    const [discovered, setDiscovered] = useState<DiscoveredTV[] | null>(null)
    const [discovering, setDiscovering] = useState(false)
    const [pairingHost, setPairingHost] = useState<string | null>(null)
    const [error, setError] = useState<string | null>(null)

    const discover = useCallback(async () => {
        setDiscovering(true)
        setError(null)
        try {
            setDiscovered(await discoverTVs())
        } catch (err: unknown) {
            setError(errorMessage(err))
        } finally {
            setDiscovering(false)
        }
    }, [])

    const pair = useCallback(async (name: string, host: string, existingId?: string) => {
        setPairingHost(host)
        setError(null)
        try {
            const tvId = existingId ?? (await addTV(name, host)).id
            await pairTV(tvId)
            return tvId
        } catch (err: unknown) {
            setError(errorMessage(err))
            return null
        } finally {
            setPairingHost(null)
        }
    }, [])

    const remove = useCallback(async (tvId: string) => {
        setError(null)
        try {
            await removeTV(tvId)
            return true
        } catch (err: unknown) {
            setError(errorMessage(err))
            return false
        }
    }, [])

    return { discovered, discovering, pairingHost, error, discover, pair, remove }
}
