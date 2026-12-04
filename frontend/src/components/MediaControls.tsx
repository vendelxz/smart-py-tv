import { useHoldRepeat } from '../hooks/useHoldRepeat'
import type { HoldRepeatHandlers } from '../hooks/useHoldRepeat'
import { tap } from '../utils/haptics'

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

    // Vibra só no toque inicial, não a cada repetição
    function withTap(handlers: HoldRepeatHandlers): HoldRepeatHandlers {
        return {
            ...handlers,
            onPointerDown: () => {
                tap()
                handlers.onPointerDown()
            },
        }
    }

    return (
        <div className="d-flex flex-column gap-2 rounded-4 p-2 bg-body-tertiary">
            <div className="d-flex align-items-center gap-2">
                <button
                    type="button"
                    className="btn btn-tv btn-icon"
                    disabled={disabled}
                    aria-label="Diminuir volume"
                    {...withTap(volumeDown)}
                >
                    <svg className="icon" viewBox="0 0 24 24" aria-hidden="true">
                        <path d="M5 12h14" />
                    </svg>
                </button>
                <div className="flex-grow-1 text-center lh-1">
                    <div className="fs-2 fw-semibold tabular">{muted ? 'Mudo' : (volume ?? '--')}</div>
                    <small className="text-body-secondary">Volume</small>
                </div>
                <button
                    type="button"
                    className="btn btn-tv btn-icon"
                    disabled={disabled}
                    aria-label="Aumentar volume"
                    {...withTap(volumeUp)}
                >
                    <svg className="icon" viewBox="0 0 24 24" aria-hidden="true">
                        <path d="M12 5v14M5 12h14" />
                    </svg>
                </button>
            </div>
            <button
                type="button"
                className={`btn btn-tv ${muted ? 'btn-tv-danger' : ''}`}
                disabled={disabled}
                aria-pressed={muted ?? false}
                onClick={onToggleMute}
            >
                {muted ? 'Tirar do mudo' : 'Mudo'}
            </button>
        </div>
    )
}
