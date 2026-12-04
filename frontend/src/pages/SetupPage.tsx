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
        <main className="remote setup">
            <header className="header">
                <h1>Configurar TVs</h1>
                {onBack !== null && (
                    <button type="button" className="secondary" onClick={onBack}>
                        Voltar
                    </button>
                )}
            </header>

            {busy && (
                <p className="banner" role="status">
                    Aceite o pedido na tela da TV ({setup.pairingHost}). Aguardando...
                </p>
            )}
            {setup.error !== null && (
                <p className="banner banner-error" role="alert">
                    {setup.error}
                </p>
            )}

            {tvs.length > 0 && (
                <section aria-labelledby="registered-title">
                    <h2 id="registered-title">TVs cadastradas</h2>
                    <ul className="tv-list">
                        {tvs.map((tv) => (
                            <li key={tv.id}>
                                <div>
                                    <strong>{tv.name}</strong>
                                    <span className="hint">
                                        {tv.host} - {CONNECTION_LABELS[tv.connection]}
                                    </span>
                                </div>
                                <div className="row">
                                    <button type="button" disabled={busy} onClick={() => onSelect(tv.id)}>
                                        Usar
                                    </button>
                                    <button
                                        type="button"
                                        disabled={busy}
                                        aria-label={`Parear ${tv.name}`}
                                        onClick={() => void pair(tv.name, tv.host, tv.id)}
                                    >
                                        Parear
                                    </button>
                                    <button type="button" disabled={busy} onClick={() => void remove(tv.id)}>
                                        Remover
                                    </button>
                                </div>
                            </li>
                        ))}
                    </ul>
                </section>
            )}

            <section aria-labelledby="discover-title">
                <h2 id="discover-title">Buscar na rede</h2>
                <button type="button" disabled={busy || setup.discovering} onClick={() => void setup.discover()}>
                    {setup.discovering ? 'Buscando...' : 'Buscar TVs'}
                </button>
                {setup.discovered !== null && setup.discovered.length === 0 && (
                    <p className="hint">Nenhuma TV encontrada. Confira se a TV está ligada na mesma rede.</p>
                )}
                {setup.discovered !== null && setup.discovered.length > 0 && (
                    <ul className="tv-list">
                        {setup.discovered.map((tv) => (
                            <li key={tv.host}>
                                <div>
                                    <strong>{tv.name}</strong>
                                    <span className="hint">
                                        {tv.host}
                                        {tv.model !== null && ` - ${tv.model}`}
                                    </span>
                                </div>
                                {registeredHosts.has(tv.host) ? (
                                    <span className="hint">Já cadastrada</span>
                                ) : (
                                    <button
                                        type="button"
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

            <section aria-labelledby="manual-title">
                <h2 id="manual-title">Adicionar pelo IP</h2>
                <form className="manual-form" onSubmit={submitManual}>
                    <label>
                        Nome
                        <input value={name} onChange={(event) => setName(event.target.value)} required />
                    </label>
                    <label>
                        IP da TV
                        <input
                            value={host}
                            onChange={(event) => setHost(event.target.value)}
                            placeholder="192.168.0.50"
                            inputMode="decimal"
                            required
                        />
                    </label>
                    <button type="submit" disabled={busy}>
                        Parear
                    </button>
                </form>
            </section>
        </main>
    )
}
