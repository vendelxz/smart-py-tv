import { useState } from 'react'
import type { FormEvent } from 'react'

import { useTVSetup } from '../hooks/useTVSetup'
import type { ConnectionStatus, TVSummary } from '../types/protocol'

interface SetupPageProps {
    tvs: TVSummary[]
    onSelect: (tvId: string) => void
    onPaired: (tvId: string) => void
    onRemoved: () => void
    onBack: (() => void) | null
}

const CONNECTION_LABELS: Record<ConnectionStatus, string> = {
    connected: 'Conectada',
    connecting: 'Conectando',
    offline: 'Desligada',
    pairing_required: 'Precisa parear',
}

const CONNECTION_BADGES: Record<ConnectionStatus, string> = {
    connected: 'bg-success-subtle text-success-emphasis',
    connecting: 'bg-primary-subtle text-primary-emphasis',
    offline: 'bg-body-secondary text-body-secondary',
    pairing_required: 'bg-warning-subtle text-warning-emphasis',
}

export function SetupPage({ tvs, onSelect, onPaired, onRemoved, onBack }: SetupPageProps) {
    const setup = useTVSetup()
    const [name, setName] = useState('TV')
    const [host, setHost] = useState('')
    const busy = setup.pairingHost !== null
    const registeredHosts = new Set(tvs.map((tv) => tv.host))

    async function pair(tvName: string, tvHost: string, existingId?: string) {
        const tvId = await setup.pair(tvName, tvHost, existingId)
        if (tvId !== null) onPaired(tvId)
    }

    async function remove(tvId: string) {
        if (await setup.remove(tvId)) onRemoved()
    }

    function submitManual(event: FormEvent) {
        event.preventDefault()
        void pair(name.trim(), host.trim())
    }

    return (
        <main className="app-shell d-flex flex-column gap-4">
            <header className="d-flex align-items-center justify-content-between gap-2">
                <h1 className="h5 fw-semibold mb-0">Configurar TVs</h1>
                {onBack !== null && (
                    <button type="button" className="btn btn-tv" onClick={onBack}>
                        Voltar
                    </button>
                )}
            </header>

            {busy && (
                <p className="alert alert-info d-flex align-items-center gap-2 mb-0 py-2 px-3" role="status">
                    <span className="spinner-border spinner-border-sm flex-shrink-0" aria-hidden="true" />
                    <span>Aceite o pedido na tela da TV ({setup.pairingHost}). Aguardando...</span>
                </p>
            )}
            {setup.error !== null && (
                <p className="alert alert-danger mb-0 py-2 px-3" role="alert">
                    {setup.error}
                </p>
            )}

            {tvs.length > 0 && (
                <section className="d-flex flex-column gap-2" aria-labelledby="registered-title">
                    <h2 id="registered-title" className="h6 text-body-secondary mb-0">
                        TVs cadastradas
                    </h2>
                    <ul className="list-unstyled d-flex flex-column gap-2 mb-0">
                        {tvs.map((tv) => (
                            <li key={tv.id} className="card bg-body-tertiary p-3 gap-3">
                                <div className="d-flex align-items-start justify-content-between gap-2">
                                    <div className="d-flex flex-column min-w-0">
                                        <strong className="text-truncate">{tv.name}</strong>
                                        <small className="text-body-secondary">{tv.host}</small>
                                    </div>
                                    <span className={`badge rounded-pill ${CONNECTION_BADGES[tv.connection]}`}>
                                        {CONNECTION_LABELS[tv.connection]}
                                    </span>
                                </div>
                                <div className="d-flex gap-2">
                                    <button
                                        type="button"
                                        className="btn btn-tv btn-tv-accent flex-fill"
                                        disabled={busy}
                                        onClick={() => onSelect(tv.id)}
                                    >
                                        Usar
                                    </button>
                                    <button
                                        type="button"
                                        className="btn btn-tv flex-fill"
                                        disabled={busy}
                                        aria-label={`Parear ${tv.name}`}
                                        onClick={() => void pair(tv.name, tv.host, tv.id)}
                                    >
                                        Parear
                                    </button>
                                    <button
                                        type="button"
                                        className="btn btn-tv btn-tv-danger flex-fill"
                                        disabled={busy}
                                        onClick={() => void remove(tv.id)}
                                    >
                                        Remover
                                    </button>
                                </div>
                            </li>
                        ))}
                    </ul>
                </section>
            )}

            <section className="d-flex flex-column gap-2" aria-labelledby="discover-title">
                <h2 id="discover-title" className="h6 text-body-secondary mb-0">
                    Buscar na rede
                </h2>
                <button
                    type="button"
                    className="btn btn-tv w-100 d-flex align-items-center justify-content-center gap-2"
                    disabled={busy || setup.discovering}
                    onClick={() => void setup.discover()}
                >
                    {setup.discovering && <span className="spinner-border spinner-border-sm" aria-hidden="true" />}
                    {setup.discovering ? 'Buscando...' : 'Buscar TVs'}
                </button>
                {setup.discovered !== null && setup.discovered.length === 0 && (
                    <p className="small text-body-secondary mb-0">
                        Nenhuma TV encontrada. Confira se a TV está ligada na mesma rede.
                    </p>
                )}
                {setup.discovered !== null && setup.discovered.length > 0 && (
                    <ul className="list-unstyled d-flex flex-column gap-2 mb-0">
                        {setup.discovered.map((tv) => (
                            <li key={tv.host} className="card bg-body-tertiary p-3 gap-3">
                                <div className="d-flex align-items-start justify-content-between gap-2">
                                    <div className="d-flex flex-column min-w-0">
                                        <strong className="text-truncate">{tv.name}</strong>
                                        <small className="text-body-secondary">
                                            {tv.host}
                                            {tv.model !== null && ` - ${tv.model}`}
                                        </small>
                                    </div>
                                    {registeredHosts.has(tv.host) && (
                                        <span className="badge rounded-pill bg-body-secondary text-body-secondary">
                                            Já cadastrada
                                        </span>
                                    )}
                                </div>
                                {!registeredHosts.has(tv.host) && (
                                    <button
                                        type="button"
                                        className="btn btn-tv btn-tv-accent w-100"
                                        disabled={busy}
                                        aria-label={`Parear ${tv.name}`}
                                        onClick={() => void pair(tv.name, tv.host)}
                                    >
                                        Parear
                                    </button>
                                )}
                            </li>
                        ))}
                    </ul>
                )}
            </section>

            <section className="d-flex flex-column gap-2" aria-labelledby="manual-title">
                <h2 id="manual-title" className="h6 text-body-secondary mb-0">
                    Adicionar pelo IP
                </h2>
                <form className="d-flex flex-column gap-3" onSubmit={submitManual}>
                    <label className="form-label text-body-secondary mb-0 w-100">
                        Nome
                        <input
                            className="form-control mt-1"
                            value={name}
                            onChange={(event) => setName(event.target.value)}
                            required
                        />
                    </label>
                    <label className="form-label text-body-secondary mb-0 w-100">
                        IP da TV
                        <input
                            className="form-control mt-1"
                            value={host}
                            onChange={(event) => setHost(event.target.value)}
                            placeholder="192.168.0.50"
                            inputMode="decimal"
                            required
                        />
                    </label>
                    <button type="submit" className="btn btn-tv btn-tv-accent w-100" disabled={busy}>
                        Parear
                    </button>
                </form>
            </section>
        </main>
    )
}
