import { ConnectionBanner } from '../components/ConnectionBanner'
import { DPad } from '../components/DPad'
import { MediaControls } from '../components/MediaControls'
import { PowerButton } from '../components/PowerButton'
import { useTVRemote } from '../hooks/useTVRemote'

export function RemotePage() {
    const remote = useTVRemote()
    const { state } = remote
    const connected = remote.server === 'online' && state?.connection === 'connected'
    const tvName = remote.tvs?.find((tv) => tv.id === state?.tv_id)?.name ?? 'Controle da TV'

    return (
        <main className="remote">
            <header className="header">
                <h1>{tvName}</h1>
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
