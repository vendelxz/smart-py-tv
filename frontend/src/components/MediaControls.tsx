import { useHoldRepeat } from '../hooks/useHoldRepeat'

interface MediaControlsProps {
    disabled: boolean
    volume: number | null
    muted: boolean | null
    onVolumeUp: () => void
    onVolumeDown: () => void
    onToggleMute: () => void
}

export function MediaControls({ disabled, volume, muted, onVolumeUp, onVolumeDown, onToggleMute }: MediaControlsProps) {
    const volumeDown = useHoldRepeat(onVolumeDown)
    const volumeUp = useHoldRepeat(onVolumeUp)

    return (
        <div className="media">
            <div className="row">
                <button type="button" disabled={disabled} aria-label="Diminuir volume" {...volumeDown}>
                    Vol -
                </button>
                <span className="volume">{muted ? 'Mudo' : `Volume ${volume ?? '--'}`}</span>
                <button type="button" disabled={disabled} aria-label="Aumentar volume" {...volumeUp}>
                    Vol +
                </button>
            </div>
            <button type="button" disabled={disabled} aria-pressed={muted ?? false} onClick={onToggleMute}>
                {muted ? 'Tirar do mudo' : 'Mudo'}
            </button>
        </div>
    )
}
