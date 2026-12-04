import { useCallback, useEffect, useRef, useState } from 'react'

import { listTVs } from '../services/tvApi'
import { socketUrl, TVSocket } from '../services/tvSocket'
import type { Command, NavKey, StateMessage, TVSummary } from '../types/protocol'

export type ServerStatus = 'connecting' | 'online' | 'offline'

export const ERROR_VISIBLE_MS = 4000
export const SELECTED_TV_KEY = 'smart-py-tv:selected-tv'

export interface TVRemote {
    server: ServerStatus
    tvs: TVSummary[] | null
    activeTVId: string | null
    state: StateMessage | null
    error: string | null
    nav: (key: NavKey) => void
    volumeUp: () => void
    volumeDown: () => void
    toggleMute: () => void
    togglePower: () => void
    selectTV: (tvId: string) => void
    refreshTVs: () => Promise<void>
}

function errorMessage(error: unknown): string {
    return error instanceof Error ? error.message : 'Erro desconhecido'
}

function stepVolume(state: StateMessage | null, delta: number): StateMessage | null {
    if (state === null || state.volume === null) return state
    return { ...state, volume: Math.min(100, Math.max(0, state.volume + delta)) }
}

export function useTVRemote(): TVRemote {
    const [server, setServer] = useState<ServerStatus>('connecting')
    const [tvs, setTVs] = useState<TVSummary[] | null>(null)
    const [selectedId, setSelectedId] = useState<string | null>(() => localStorage.getItem(SELECTED_TV_KEY))
    const [state, setState] = useState<StateMessage | null>(null)
    const [error, setError] = useState<string | null>(null)
    const socketRef = useRef<TVSocket | null>(null)

    useEffect(() => {
        const socket = new TVSocket(socketUrl(window.location), {
            onStatus: (status) =>
                setServer(status === 'open' ? 'online' : status === 'connecting' ? 'connecting' : 'offline'),
            onMessage: (message) => {
                if (message.type === 'state') setState(message)
                else if (message.type === 'error') setError(message.message)
            },
        })
        socketRef.current = socket
        socket.connect()
        return () => socket.close()
    }, [])

    const refreshTVs = useCallback(async () => {
        try {
            setTVs(await listTVs())
        } catch (err: unknown) {
            setError(errorMessage(err))
        }
    }, [])

    useEffect(() => {
        if (server !== 'online') return
        let cancelled = false
        listTVs()
            .then((list) => {
                if (!cancelled) setTVs(list)
            })
            .catch((err: unknown) => {
                if (!cancelled) setError(errorMessage(err))
            })
        return () => {
            cancelled = true
        }
    }, [server])

    // TV escolhida que sumiu da lista (removida) cai para a primeira cadastrada
    const activeTVId = tvs?.some((tv) => tv.id === selectedId) ? selectedId : (tvs?.[0]?.id ?? null)

    useEffect(() => {
        if (activeTVId !== null) socketRef.current?.selectTV(activeTVId)
    }, [activeTVId])

    const selectTV = useCallback((tvId: string) => {
        localStorage.setItem(SELECTED_TV_KEY, tvId)
        setSelectedId(tvId)
    }, [])

    const activeState = state?.tv_id === activeTVId ? state : null

    useEffect(() => {
        if (error === null) return
        const timer = setTimeout(() => setError(null), ERROR_VISIBLE_MS)
        return () => clearTimeout(timer)
    }, [error])

    const run = useCallback((command: Command) => {
        socketRef.current?.send(command).catch((err: unknown) => setError(errorMessage(err)))
    }, [])

    const nav = useCallback((key: NavKey) => run({ type: 'nav', key }), [run])

    // Volume otimista: a tela muda na hora e o estado da TV corrige depois
    const volumeUp = useCallback(() => {
        setState((current) => stepVolume(current, 1))
        run({ type: 'volume', action: 'up' })
    }, [run])

    const volumeDown = useCallback(() => {
        setState((current) => stepVolume(current, -1))
        run({ type: 'volume', action: 'down' })
    }, [run])

    const muted = activeState?.muted ?? false
    const toggleMute = useCallback(() => run({ type: 'mute', muted: !muted }), [run, muted])

    const isOn = activeState?.connection === 'connected' && activeState.power === 'on'
    const togglePower = useCallback(() => run({ type: 'power', action: isOn ? 'off' : 'on' }), [run, isOn])

    return {
        server,
        tvs,
        activeTVId,
        state: activeState,
        error,
        nav,
        volumeUp,
        volumeDown,
        toggleMute,
        togglePower,
        selectTV,
        refreshTVs,
    }
}
