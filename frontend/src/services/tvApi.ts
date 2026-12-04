import type { TVSummary } from '../types/protocol'

export async function listTVs(): Promise<TVSummary[]> {
    const response = await fetch('/api/tvs')
    if (!response.ok) {
        throw new Error('Não foi possível carregar as TVs')
    }
    return (await response.json()) as TVSummary[]
}
