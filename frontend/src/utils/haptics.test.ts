import { afterEach, describe, expect, it, vi } from 'vitest'

import { TAP_VIBRATION_MS, tap } from './haptics'

function stubReducedMotion(reduce: boolean) {
    vi.stubGlobal('matchMedia', (query: string) => ({ matches: reduce, media: query }))
}

describe('tap', () => {
    afterEach(() => {
        vi.unstubAllGlobals()
        Reflect.deleteProperty(navigator, 'vibrate')
    })

    it('vibra quando a API existe', () => {
        const vibrate = vi.fn()
        Object.defineProperty(navigator, 'vibrate', { value: vibrate, configurable: true })
        stubReducedMotion(false)

        tap()

        expect(vibrate).toHaveBeenCalledWith(TAP_VIBRATION_MS)
    })

    it('não vibra com movimento reduzido', () => {
        const vibrate = vi.fn()
        Object.defineProperty(navigator, 'vibrate', { value: vibrate, configurable: true })
        stubReducedMotion(true)

        tap()

        expect(vibrate).not.toHaveBeenCalled()
    })

    it('não falha sem a API', () => {
        expect(() => tap()).not.toThrow()
    })
})
