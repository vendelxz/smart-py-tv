import { act, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { statusMessage } from '../components/ConnectionBanner'
import { HOLD_DELAY_MS, REPEAT_INTERVAL_MS } from '../hooks/useHoldRepeat'
import type { TVRemote } from '../hooks/useTVRemote'
import type { StateMessage } from '../types/protocol'
import { RemotePage } from './RemotePage'

const connectedState: StateMessage = {
    type: 'state',
    tv_id: 'sala',
    connection: 'connected',
    power: 'on',
    volume: 30,
    muted: false,
    current_app: 'com.webos.app.livetv',
    input: null,
}

function fakeRemote(overrides: Partial<TVRemote> = {}): TVRemote {
    return {
        server: 'online',
        tvs: [
            { id: 'sala', name: 'TV da sala', host: '192.168.0.110', connection: 'connected' },
            { id: 'quarto', name: 'TV do quarto', host: '192.168.0.111', connection: 'offline' },
        ],
        activeTVId: 'sala',
        state: connectedState,
        error: null,
        nav: vi.fn(),
        volumeUp: vi.fn(),
        volumeDown: vi.fn(),
        toggleMute: vi.fn(),
        togglePower: vi.fn(),
        selectTV: vi.fn(),
        refreshTVs: vi.fn(),
        ...overrides,
    }
}

describe('RemotePage', () => {
    beforeEach(() => {
        vi.useFakeTimers()
    })

    afterEach(() => {
        vi.useRealTimers()
    })

    it('mostra a TV conectada e envia navegação', () => {
        const remote = fakeRemote()
        render(<RemotePage remote={remote} onManage={vi.fn()} />)

        fireEvent.click(screen.getByRole('button', { name: 'Cima' }))
        fireEvent.click(screen.getByRole('button', { name: 'OK' }))

        expect((screen.getByRole('combobox', { name: 'TV' }) as HTMLSelectElement).value).toBe('sala')
        expect(screen.queryByRole('status')).toBeNull()
        expect(remote.nav).toHaveBeenNthCalledWith(1, 'UP')
        expect(remote.nav).toHaveBeenNthCalledWith(2, 'ENTER')
        expect(screen.getByRole('button', { name: 'Desligar' })).toBeTruthy()
    })

    it('desabilita os comandos com a TV offline, menos o de ligar', () => {
        render(
            <RemotePage
                remote={fakeRemote({ state: { ...connectedState, connection: 'offline', power: 'off' } })}
                onManage={vi.fn()}
            />,
        )

        expect(screen.getByRole('status').textContent).toBe('TV desligada ou fora da rede. Ligue pelo botão da TV.')
        expect((screen.getByRole('button', { name: 'Cima' }) as HTMLButtonElement).disabled).toBe(true)
        expect((screen.getByRole('button', { name: 'Aumentar volume' }) as HTMLButtonElement).disabled).toBe(true)
        expect((screen.getByRole('button', { name: 'Ligar' }) as HTMLButtonElement).disabled).toBe(false)
    })

    it('troca de TV e abre o gerenciamento', () => {
        const remote = fakeRemote()
        const onManage = vi.fn()
        render(<RemotePage remote={remote} onManage={onManage} />)

        fireEvent.change(screen.getByRole('combobox', { name: 'TV' }), { target: { value: 'quarto' } })
        fireEvent.click(screen.getByRole('button', { name: 'TVs' }))

        expect(remote.selectTV).toHaveBeenCalledWith('quarto')
        expect(onManage).toHaveBeenCalledTimes(1)
    })

    it('mostra erro de comando', () => {
        render(<RemotePage remote={fakeRemote({ error: 'A TV não executou o comando' })} onManage={vi.fn()} />)

        expect(screen.getByRole('alert').textContent).toBe('A TV não executou o comando')
    })

    it('repete o volume enquanto o botão é segurado', () => {
        const remote = fakeRemote()
        render(<RemotePage remote={remote} onManage={vi.fn()} />)
        const button = screen.getByRole('button', { name: 'Aumentar volume' })

        fireEvent.pointerDown(button)
        act(() => vi.advanceTimersByTime(HOLD_DELAY_MS + REPEAT_INTERVAL_MS))
        fireEvent.pointerUp(button)
        act(() => vi.advanceTimersByTime(REPEAT_INTERVAL_MS * 3))

        expect(remote.volumeUp).toHaveBeenCalledTimes(3)
    })

    it('aceita o volume pelo teclado', () => {
        const remote = fakeRemote()
        render(<RemotePage remote={remote} onManage={vi.fn()} />)

        fireEvent.click(screen.getByRole('button', { name: 'Diminuir volume' }), { detail: 0 })

        expect(remote.volumeDown).toHaveBeenCalledTimes(1)
    })
})

describe('statusMessage', () => {
    it('separa servidor fora do ar, TV offline e pareamento', () => {
        expect(statusMessage('offline', true, 'connected')).toMatch(/^Servidor fora do ar/)
        expect(statusMessage('online', false, null)).toMatch(/^Nenhuma TV cadastrada/)
        expect(statusMessage('online', true, 'connecting')).toMatch(/^Conectando na TV/)
        expect(statusMessage('online', true, 'pairing_required')).toMatch(/^A TV precisa ser pareada de novo/)
        expect(statusMessage('online', true, 'connected')).toBeNull()
    })
})
