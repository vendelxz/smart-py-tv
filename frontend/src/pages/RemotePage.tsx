import { ConnectionBanner } from '../components/ConnectionBanner'
import { DPad } from '../components/DPad'
import { MediaControls } from '../components/MediaControls'
import { PowerButton } from '../components/PowerButton'
import { TVPicker } from '../components/TVPicker'
import type { TVRemote } from '../hooks/useTVRemote'

interface RemotePageProps {
    remote: TVRemote
    onManage: () => void
}

export function RemotePage({ remote, onManage }: RemotePageProps) {
    const { state } = remote
    const connected = remote.server === 'online' && state?.connection === 'connected'

    return (
        <main className="remote">
            <header className="header">
                {remote.tvs !== null && remote.tvs.length > 0 ? (
                    <TVPicker
                        tvs={remote.tvs}
                        activeTVId={remote.activeTVId}
                        onSelect={remote.selectTV}
                        onManage={onManage}
                    />
                ) : (
                    <h1>Controle da TV</h1>
                )}
                <PowerButton isOn={connected && state?.power === 'on'} onToggle={remote.togglePower} />
            </header>
            <ConnectionBanner
                server={remote.server}
                hasTVs={remote.tvs === null ? null : remote.tvs.length > 0}
                connection={state?.connection ?? null}
                error={remote.error}
            />
            <DPad disabled={!connected} onPress={remote.nav} />
            <MediaControls
                disabled={!connected}
                volume={state?.volume ?? null}
                muted={state?.muted ?? null}
                onVolumeUp={remote.volumeUp}
                onVolumeDown={remote.volumeDown}
                onToggleMute={remote.toggleMute}
            />
        </main>
    )
}
