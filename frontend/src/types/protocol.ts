// Espelha backend/app/api/messages.py e backend/app/api/tvs.py

export type NavKey = 'UP' | 'DOWN' | 'LEFT' | 'RIGHT' | 'ENTER' | 'BACK' | 'HOME'
export type MediaAction = 'PLAY' | 'PAUSE' | 'STOP' | 'REWIND' | 'FAST_FORWARD'
export type ConnectionStatus = 'connecting' | 'connected' | 'offline' | 'pairing_required'
export type PowerStatus = 'on' | 'off'

export interface SelectTVMessage {
    type: 'select_tv'
    tv_id: string
}

export type Command =
    | { type: 'nav'; key: NavKey }
    | { type: 'volume'; action: 'set'; level: number }
    | { type: 'volume'; action: 'up' | 'down' }
    | { type: 'mute'; muted: boolean }
    | { type: 'media'; action: MediaAction }
    | { type: 'power'; action: 'on' | 'off' }
    | { type: 'app'; app_id: string }
    | { type: 'input'; input_id: string }

export type CommandMessage = Command & { id: number }

export type ClientMessage = SelectTVMessage | CommandMessage

export interface AckMessage {
    type: 'ack'
    id: number
}

export interface ErrorMessage {
    type: 'error'
    id: number | null
    code: string
    message: string
}

export interface StateMessage {
    type: 'state'
    tv_id: string
    connection: ConnectionStatus
    power: PowerStatus
    volume: number | null
    muted: boolean | null
    current_app: string | null
    input: string | null
}

export interface TVApp {
    id: string
    title: string
    icon: string | null
}

export interface AppsMessage {
    type: 'apps'
    tv_id: string
    apps: TVApp[]
}

export interface TVInput {
    id: string
    label: string
}

export interface InputsMessage {
    type: 'inputs'
    tv_id: string
    inputs: TVInput[]
}

export type ServerMessage = AckMessage | ErrorMessage | StateMessage | AppsMessage | InputsMessage

export interface TVSummary {
    id: string
    name: string
    host: string
    connection: ConnectionStatus
}

export interface DiscoveredTV {
    host: string
    name: string
    model: string | null
}

export interface ApiError {
    code: string
    message: string
}
