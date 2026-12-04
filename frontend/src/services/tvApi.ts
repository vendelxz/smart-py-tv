import type { ApiError, DiscoveredTV, TVSummary } from '../types/protocol'

export class ApiRequestError extends Error {
    readonly code: string

    constructor(code: string, message: string) {
        super(message)
        this.code = code
    }
}

function isApiError(body: unknown): body is ApiError {
    return (
        typeof body === 'object' &&
        body !== null &&
        typeof (body as { code?: unknown }).code === 'string' &&
        typeof (body as { message?: unknown }).message === 'string'
    )
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
    let response: Response
    try {
        response = await fetch(path, init)
    } catch {
        throw new ApiRequestError('server_offline', 'Servidor fora do ar')
    }
    if (response.status === 204) return undefined as T
    const body: unknown = await response.json().catch(() => null)
    if (!response.ok) {
        if (isApiError(body)) throw new ApiRequestError(body.code, body.message)
        throw new ApiRequestError('request_failed', 'Não foi possível concluir o pedido')
    }
    return body as T
}

export function listTVs(): Promise<TVSummary[]> {
    return request<TVSummary[]>('/api/tvs')
}

export function discoverTVs(): Promise<DiscoveredTV[]> {
    return request<DiscoveredTV[]>('/api/tvs/discover')
}

export function addTV(name: string, host: string): Promise<TVSummary> {
    return request<TVSummary>('/api/tvs', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ name, host }),
    })
}

// Só responde quando o pedido é aceito na TV ou expira (até cerca de 2 minutos)
export function pairTV(tvId: string): Promise<TVSummary> {
    return request<TVSummary>(`/api/tvs/${encodeURIComponent(tvId)}/pair`, { method: 'POST' })
}

export function removeTV(tvId: string): Promise<void> {
    return request<void>(`/api/tvs/${encodeURIComponent(tvId)}`, { method: 'DELETE' })
}
