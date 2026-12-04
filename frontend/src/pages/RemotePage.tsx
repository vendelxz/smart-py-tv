import { ConnectionBanner } from '../components/ConnectionBanner'
import { DPad } from '../components/DPad'
import { MuteControl } from '../components/MuteControl'
import { NavButtons } from '../components/NavButtons'
import { PowerButton } from '../components/PowerButton'
import { TVPicker } from '../components/TVPicker'
import { VolumeButton } from '../components/VolumeButton'
import type { TVRemote } from '../hooks/useTVRemote'

interface RemotePageProps {
    remote: TVRemote
    onManage: () => void
}

export function RemotePage({ remote, onManage }: RemotePageProps) {
    const { state } = remote
    const connected = remote.server === 'online' && state?.connection === 'connected'

    return (
        <main className="app-shell d-flex flex-column gap-4">
            <header className="d-flex align-items-center gap-2">
                {remote.tvs !== null && remote.tvs.length > 0 ? (
                    <TVPicker
                        tvs={remote.tvs}
                        activeTVId={remote.activeTVId}
                        onSelect={remote.selectTV}
                        onManage={onManage}
                    />
                ) : (
                    <h1 className="h5 fw-semibold text-truncate mb-0 flex-grow-1">Controle da TV</h1>
                )}
                <PowerButton isOn={connected && state?.power === 'on'} onToggle={remote.togglePower} />
            </header>
            <ConnectionBanner
                server={remote.server}
                hasTVs={remote.tvs === null ? null : remote.tvs.length > 0}
                connection={state?.connection ?? null}
                error={remote.error}
            />
            <div className="d-flex justify-content-center gap-2">
                <VolumeButton direction="down" disabled={!connected} onStep={remote.volumeDown} />
                <DPad disabled={!connected} onPress={remote.nav} />
                <VolumeButton direction="up" disabled={!connected} onStep={remote.volumeUp} />
            </div>
            <div className="d-flex flex-column gap-2">
                <NavButtons disabled={!connected} onPress={remote.nav} />
                <MuteControl
                    disabled={!connected}
                    volume={state?.volume ?? null}
                    muted={state?.muted ?? null}
                    onToggleMute={remote.toggleMute}
                />
            </div>
        </main>
    )
}
