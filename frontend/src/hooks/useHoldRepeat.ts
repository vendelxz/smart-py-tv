import { useCallback, useEffect, useRef } from 'react'
import type { MouseEvent } from 'react'

export const HOLD_DELAY_MS = 400
export const REPEAT_INTERVAL_MS = 150

export interface HoldRepeatHandlers {
    onPointerDown: () => void
    onPointerUp: () => void
    onPointerLeave: () => void
    onPointerCancel: () => void
    onClick: (event: MouseEvent) => void
}

// Segurar o botão repete a ação em ritmo fixo, que já limita quantos comandos vão para a TV
export function useHoldRepeat(action: () => void): HoldRepeatHandlers {
    const timer = useRef<ReturnType<typeof setTimeout> | null>(null)
    const actionRef = useRef(action)

    useEffect(() => {
        actionRef.current = action
    }, [action])

    const stop = useCallback(() => {
        if (timer.current !== null) clearTimeout(timer.current)
        timer.current = null
    }, [])

    const start = useCallback(() => {
        stop()
        actionRef.current()
        const tick = () => {
            actionRef.current()
            timer.current = setTimeout(tick, REPEAT_INTERVAL_MS)
        }
        timer.current = setTimeout(tick, HOLD_DELAY_MS)
    }, [stop])

    useEffect(() => stop, [stop])

    // Clique pelo teclado (Enter, Espaço) não gera pointerdown e chega com detail 0
    const onClick = useCallback((event: MouseEvent) => {
        if (event.detail === 0) actionRef.current()
    }, [])

    return { onPointerDown: start, onPointerUp: stop, onPointerLeave: stop, onPointerCancel: stop, onClick }
}
