export const TAP_VIBRATION_MS = 8

// Safari do iPhone não tem a API de vibração; lá vira no-op
export function tap(): void {
    if (typeof navigator.vibrate !== 'function') return
    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return
    navigator.vibrate(TAP_VIBRATION_MS)
}
