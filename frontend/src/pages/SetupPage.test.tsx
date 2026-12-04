import { fireEvent, render, screen } from '@testing-library/react'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import { addTV, ApiRequestError, discoverTVs, pairTV } from '../services/tvApi'
import type { TVSummary } from '../types/protocol'
import { SetupPage } from './SetupPage'

vi.mock('../services/tvApi', async (importOriginal) => ({
    ...(await importOriginal<typeof import('../services/tvApi')>()),
    discoverTVs: vi.fn(),
    addTV: vi.fn(),
    pairTV: vi.fn(),
    removeTV: vi.fn(),
}))

const sala: TVSummary = { id: 'sala', name: 'TV da sala', host: '192.168.0.110', connection: 'connected' }

function renderSetup(tvs: TVSummary[] = []) {
    const props = { tvs, onSelect: vi.fn(), onPaired: vi.fn(), onRemoved: vi.fn(), onBack: null }
    render(<SetupPage {...props} />)
    return props
}

describe('SetupPage', () => {
    beforeEach(() => {
        vi.resetAllMocks()
    })

    it('busca, cadastra e pareia uma TV encontrada', async () => {
        vi.mocked(discoverTVs).mockResolvedValue([{ host: '192.168.0.120', name: '[LG] webOS TV', model: '28MT49S' }])
        vi.mocked(addTV).mockResolvedValue({ ...sala, id: 'lg-webos-tv', host: '192.168.0.120' })
        let accept: (tv: TVSummary) => void = () => {}
        vi.mocked(pairTV).mockReturnValue(new Promise((resolve) => (accept = resolve)))
        const props = renderSetup()

        fireEvent.click(screen.getByRole('button', { name: 'Buscar TVs' }))
        fireEvent.click(await screen.findByRole('button', { name: 'Parear [LG] webOS TV' }))

        expect((await screen.findByRole('status')).textContent).toMatch(/^Aceite o pedido na tela da TV/)
        accept(sala)
        await vi.waitFor(() => expect(props.onPaired).toHaveBeenCalledWith('lg-webos-tv'))
        expect(addTV).toHaveBeenCalledWith('[LG] webOS TV', '192.168.0.120')
    })

    it('marca TV encontrada que já está cadastrada', async () => {
        vi.mocked(discoverTVs).mockResolvedValue([{ host: sala.host, name: '[LG] webOS TV', model: null }])
        renderSetup([sala])

        fireEvent.click(screen.getByRole('button', { name: 'Buscar TVs' }))

        expect(await screen.findByText('Já cadastrada')).toBeTruthy()
    })

    it('mostra o erro do backend quando o pareamento falha', async () => {
        vi.mocked(pairTV).mockRejectedValue(new ApiRequestError('pairing_required', 'Pareamento recusado na TV'))
        const props = renderSetup([sala])

        fireEvent.click(screen.getByRole('button', { name: 'Parear TV da sala' }))

        expect((await screen.findByRole('alert')).textContent).toBe('Pareamento recusado na TV')
        expect(props.onPaired).not.toHaveBeenCalled()
        expect(addTV).not.toHaveBeenCalled()
    })
})
