import type { ClientMessage, Command, ServerMessage } from '../types/protocol'

export type SocketStatus = 'connecting' | 'open' | 'closed'

// O backend desiste de um comando em 10 s; aqui espera um pouco mais para receber o erro dele
export const COMMAND_TIMEOUT_MS = 12000
export const RECONNECT_DELAYS_MS = [500, 1000, 2000, 5000]

export class CommandError extends Error {
    readonly code: string

    constructor(code: string, message: string) {
        super(message)
        this.code = code
    }
}

interface PendingCommand {
    resolve: () => void
    reject: (error: CommandError) => void
    timer: ReturnType<typeof setTimeout>
}

interface SocketHandlers {
    onMessage: (message: ServerMessage) => void
    onStatus: (status: SocketStatus) => void
}

export function socketUrl(location: Location): string {
    const protocol = location.protocol === 'https:' ? 'wss' : 'ws'
    return `${protocol}://${location.host}/ws`
}

function isServerMessage(data: unknown): data is ServerMessage {
    return typeof data === 'object' && data !== null && typeof (data as { type?: unknown }).type === 'string'
}

export class TVSocket {
    private readonly url: string
    private readonly handlers: SocketHandlers
    private socket: WebSocket | null = null
    private nextId = 1
    private readonly pending = new Map<number, PendingCommand>()
    private selectedTV: string | null = null
    private attempt = 0
    private reconnectTimer: ReturnType<typeof setTimeout> | null = null
    private stopped = false

    constructor(url: string, handlers: SocketHandlers) {
        this.url = url
        this.handlers = handlers
    }

    connect(): void {
        this.stopped = false
        this.handlers.onStatus('connecting')
        const socket = new WebSocket(this.url)
        this.socket = socket
        socket.onopen = () => {
            this.attempt = 0
            this.handlers.onStatus('open')
            if (this.selectedTV !== null) {
                this.write({ type: 'select_tv', tv_id: this.selectedTV })
            }
        }
        socket.onmessage = (event: MessageEvent<string>) => this.receive(event.data)
        socket.onclose = () => {
            if (this.socket !== socket) return
            this.socket = null
            this.rejectAll(new CommandError('server_offline', 'Servidor fora do ar'))
            this.handlers.onStatus('closed')
            if (!this.stopped) this.scheduleReconnect()
        }
    }

    close(): void {
        this.stopped = true
        if (this.reconnectTimer !== null) clearTimeout(this.reconnectTimer)
        this.socket?.close()
    }

    selectTV(tvId: string): void {
        this.selectedTV = tvId
        if (this.isOpen()) this.write({ type: 'select_tv', tv_id: tvId })
    }

    send(command: Command): Promise<void> {
        if (!this.isOpen()) {
            return Promise.reject(new CommandError('server_offline', 'Servidor fora do ar'))
        }
        const id = this.nextId++
        return new Promise<void>((resolve, reject) => {
            const timer = setTimeout(() => {
                this.pending.delete(id)
                reject(new CommandError('timeout', 'A TV não respondeu a tempo'))
            }, COMMAND_TIMEOUT_MS)
            this.pending.set(id, { resolve, reject, timer })
            this.write({ ...command, id })
        })
    }

    private isOpen(): boolean {
        return this.socket?.readyState === WebSocket.OPEN
    }

    private write(message: ClientMessage): void {
        this.socket?.send(JSON.stringify(message))
    }

    private receive(raw: string): void {
        let data: unknown
        try {
            data = JSON.parse(raw)
        } catch {
            return
        }
        if (!isServerMessage(data)) return

        const commandId = data.type === 'ack' || data.type === 'error' ? data.id : null
        const pending = commandId === null ? undefined : this.pending.get(commandId)
        if (commandId !== null && pending !== undefined) {
            this.pending.delete(commandId)
            clearTimeout(pending.timer)
            if (data.type === 'error') pending.reject(new CommandError(data.code, data.message))
            else pending.resolve()
            return
        }
        this.handlers.onMessage(data)
    }

    private rejectAll(error: CommandError): void {
        for (const pending of this.pending.values()) {
            clearTimeout(pending.timer)
            pending.reject(error)
        }
        this.pending.clear()
    }

    private scheduleReconnect(): void {
        const delay = RECONNECT_DELAYS_MS[Math.min(this.attempt, RECONNECT_DELAYS_MS.length - 1)]
        this.attempt += 1
        this.reconnectTimer = setTimeout(() => this.connect(), delay)
    }
}
