import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import type { ServerMessage } from '../types/protocol'
import { COMMAND_TIMEOUT_MS, CommandError, RECONNECT_DELAYS_MS, socketUrl, TVSocket } from './tvSocket'
import type { SocketStatus } from './tvSocket'

class FakeWebSocket {
    static readonly CONNECTING = 0
    static readonly OPEN = 1
    static readonly CLOSED = 3
    static instances: FakeWebSocket[] = []

    readyState = FakeWebSocket.CONNECTING
    sent: unknown[] = []
    onopen: (() => void) | null = null
    onmessage: ((event: { data: string }) => void) | null = null
    onclose: (() => void) | null = null

    constructor(readonly url: string) {
        FakeWebSocket.instances.push(this)
    }

    send(data: string): void {
        this.sent.push(JSON.parse(data))
    }

    close(): void {
        this.serverClose()
    }

    open(): void {
        this.readyState = FakeWebSocket.OPEN
        this.onopen?.()
    }

    receive(message: ServerMessage): void {
        this.onmessage?.({ data: JSON.stringify(message) })
    }

    serverClose(): void {
        this.readyState = FakeWebSocket.CLOSED
        this.onclose?.()
    }
}

function latest(): FakeWebSocket {
    return FakeWebSocket.instances[FakeWebSocket.instances.length - 1]
}

function createSocket() {
    const messages: ServerMessage[] = []
    const statuses: SocketStatus[] = []
    const socket = new TVSocket('ws://pc:8000/ws', {
        onMessage: (message) => messages.push(message),
        onStatus: (status) => statuses.push(status),
    })
    return { socket, messages, statuses }
}

describe('TVSocket', () => {
    beforeEach(() => {
        FakeWebSocket.instances = []
        vi.stubGlobal('WebSocket', FakeWebSocket)
        vi.useFakeTimers()
    })

    afterEach(() => {
        vi.useRealTimers()
        vi.unstubAllGlobals()
    })

    it('monta a URL a partir da página', () => {
        expect(socketUrl({ protocol: 'http:', host: '192.168.0.10:8000' } as Location)).toBe(
            'ws://192.168.0.10:8000/ws',
        )
        expect(socketUrl({ protocol: 'https:', host: 'pc' } as Location)).toBe('wss://pc/ws')
    })

    it('envia select_tv ao abrir', () => {
        const { socket, statuses } = createSocket()
        socket.selectTV('sala')
        socket.connect()

        latest().open()

        expect(latest().sent).toEqual([{ type: 'select_tv', tv_id: 'sala' }])
        expect(statuses).toEqual(['connecting', 'open'])
    })

    it('resolve o comando no ack', async () => {
        const { socket } = createSocket()
        socket.connect()
        latest().open()

        const result = socket.send({ type: 'nav', key: 'UP' })
        latest().receive({ type: 'ack', id: 1 })

        await expect(result).resolves.toBeUndefined()
        expect(latest().sent).toEqual([{ type: 'nav', key: 'UP', id: 1 }])
    })

    it('rejeita o comando com a mensagem do backend', async () => {
        const { socket } = createSocket()
        socket.connect()
        latest().open()

        const result = socket.send({ type: 'nav', key: 'UP' })
        latest().receive({ type: 'error', id: 1, code: 'tv_offline', message: 'A TV está desligada ou fora da rede' })

        await expect(result).rejects.toEqual(new CommandError('tv_offline', 'A TV está desligada ou fora da rede'))
    })

    it('rejeita o comando sem resposta depois do timeout', async () => {
        const { socket } = createSocket()
        socket.connect()
        latest().open()

        const result = socket.send({ type: 'volume', action: 'up' })
        vi.advanceTimersByTime(COMMAND_TIMEOUT_MS)

        await expect(result).rejects.toMatchObject({ code: 'timeout' })
    })

    it('rejeita comando com o servidor fora do ar', async () => {
        const { socket } = createSocket()
        socket.connect()

        await expect(socket.send({ type: 'nav', key: 'UP' })).rejects.toMatchObject({ code: 'server_offline' })
    })

    it('repassa mensagens que não são resposta de comando', () => {
        const { socket, messages } = createSocket()
        socket.connect()
        latest().open()

        latest().receive({ type: 'error', id: null, code: 'tv_not_found', message: 'TV não encontrada' })
        latest().receive({ type: 'inputs', tv_id: 'sala', inputs: [] })

        expect(messages.map((m) => m.type)).toEqual(['error', 'inputs'])
    })

    it('reconecta e seleciona a TV de novo quando a conexão cai', async () => {
        const { socket, statuses } = createSocket()
        socket.selectTV('sala')
        socket.connect()
        latest().open()
        const pending = socket.send({ type: 'nav', key: 'UP' })

        latest().serverClose()
        await expect(pending).rejects.toMatchObject({ code: 'server_offline' })
        vi.advanceTimersByTime(RECONNECT_DELAYS_MS[0])
        latest().open()

        expect(FakeWebSocket.instances).toHaveLength(2)
        expect(latest().sent).toEqual([{ type: 'select_tv', tv_id: 'sala' }])
        expect(statuses).toEqual(['connecting', 'open', 'closed', 'connecting', 'open'])
    })

    it('não reconecta depois de fechado pelo app', () => {
        const { socket } = createSocket()
        socket.connect()
        latest().open()

        socket.close()
        vi.advanceTimersByTime(RECONNECT_DELAYS_MS[RECONNECT_DELAYS_MS.length - 1])

        expect(FakeWebSocket.instances).toHaveLength(1)
    })
})
