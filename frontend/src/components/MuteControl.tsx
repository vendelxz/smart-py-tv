interface MuteControlProps {
    disabled: boolean
    volume: number | null
    muted: boolean | null
    onToggleMute: () => void
}

export function MuteControl({ disabled, volume, muted, onToggleMute }: MuteControlProps) {
    return (
        <div className="d-flex align-items-center gap-2">
            <div className="volume-readout text-center lh-1 flex-shrink-0">
                <div className="fs-4 fw-semibold tabular">{muted ? '--' : (volume ?? '--')}</div>
                <small className="text-body-secondary">Volume</small>
            </div>
            <button
                type="button"
                className={`btn btn-tv flex-fill ${muted ? 'btn-tv-danger' : ''}`}
                disabled={disabled}
                aria-pressed={muted ?? false}
                onClick={onToggleMute}
            >
                {muted ? 'Tirar do mudo' : 'Mudo'}
            </button>
        </div>
    )
}
