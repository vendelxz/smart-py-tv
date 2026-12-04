import { useHoldRepeat } from '../hooks/useHoldRepeat'
import { tap } from '../utils/haptics'

interface VolumeButtonProps {
    direction: 'up' | 'down'
    disabled: boolean
    onStep: () => void
}

export function VolumeButton({ direction, disabled, onStep }: VolumeButtonProps) {
    const hold = useHoldRepeat(onStep)

    return (
        <button
            type="button"
            className="btn btn-tv volume-side d-flex flex-column align-items-center justify-content-center gap-1 p-0"
            disabled={disabled}
            aria-label={direction === 'up' ? 'Aumentar volume' : 'Diminuir volume'}
            {...hold}
            onPointerDown={() => {
                // Vibra só no toque inicial, não a cada repetição
                tap()
                hold.onPointerDown()
            }}
        >
            <svg className="icon" viewBox="0 0 24 24" aria-hidden="true">
                <path d={direction === 'up' ? 'M12 5v14M5 12h14' : 'M5 12h14'} />
            </svg>
            <small className="text-body-secondary fw-normal">Vol</small>
        </button>
    )
}
