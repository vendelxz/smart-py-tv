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
    if (hasTVs === false) return 'Nenhuma TV cadastrada.'
    if (connection === null) return 'Carregando a TV...'
    if (connection === 'connecting') return 'Conectando na TV... Depois de ligar, ela pode levar cerca de 1 minuto.'
    if (connection === 'offline') return 'TV desligada ou fora da rede. Ligue pelo botão da TV.'
    if (connection === 'pairing_required') return 'A TV precisa ser pareada de novo. Toque em TVs para parear.'
    return null
}

type BannerTone = 'info' | 'warning' | 'danger'

function bannerTone(server: ServerStatus, connection: ConnectionStatus | null): BannerTone {
    if (server === 'offline') return 'danger'
    if (server === 'connecting' || connection === null || connection === 'connecting') return 'info'
    return 'warning'
}

export function ConnectionBanner({ server, hasTVs, connection, error }: ConnectionBannerProps) {
    const status = statusMessage(server, hasTVs, connection)
    const tone = bannerTone(server, connection)
    return (
        <>
            {status !== null && (
                <p className={`alert alert-${tone} d-flex align-items-center gap-2 mb-0 py-2 px-3`} role="status">
                    {tone === 'info' && (
                        <span className="spinner-border spinner-border-sm flex-shrink-0" aria-hidden="true" />
                    )}
                    <span>{status}</span>
                </p>
            )}
            {error !== null && (
                <p className="alert alert-danger mb-0 py-2 px-3" role="alert">
                    {error}
                </p>
            )}
        </>
    )
}
