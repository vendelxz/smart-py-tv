import type { ServerStatus } from '../hooks/useTVRemote'
import type { ConnectionStatus } from '../types/protocol'

interface ConnectionBannerProps {
    server: ServerStatus
    hasTVs: boolean | null
    connection: ConnectionStatus | null
    error: string | null
}

export function statusMessage(
    server: ServerStatus,
    hasTVs: boolean | null,
    connection: ConnectionStatus | null,
): string | null {
    if (server === 'connecting') return 'Conectando ao servidor...'
    if (server === 'offline') return 'Servidor fora do ar. Confira se o PC está ligado com o backend rodando.'
    if (hasTVs === false) return 'Nenhuma TV cadastrada. Pareie pelo PC com scripts/validate_tv.py.'
    if (connection === null) return 'Carregando a TV...'
    if (connection === 'connecting') return 'Conectando na TV... Depois de ligar, ela pode levar cerca de 1 minuto.'
    if (connection === 'offline') return 'TV desligada ou fora da rede. Ligue pelo botão da TV.'
    if (connection === 'pairing_required') return 'A TV precisa ser pareada de novo.'
    return null
}

export function ConnectionBanner({ server, hasTVs, connection, error }: ConnectionBannerProps) {
    const status = statusMessage(server, hasTVs, connection)
    return (
        <>
            {status !== null && (
                <p className="banner" role="status">
                    {status}
                </p>
            )}
            {error !== null && (
                <p className="banner banner-error" role="alert">
                    {error}
                </p>
            )}
        </>
    )
}
