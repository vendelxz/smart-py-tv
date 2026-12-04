import type { NavKey } from '../types/protocol'
import { tap } from '../utils/haptics'

interface DPadProps {
    disabled: boolean
    onPress: (key: NavKey) => void
}

const ARROWS: { key: NavKey; label: string; area: string }[] = [
    { key: 'UP', label: 'Cima', area: 'up' },
    { key: 'LEFT', label: 'Esquerda', area: 'left' },
    { key: 'RIGHT', label: 'Direita', area: 'right' },
    { key: 'DOWN', label: 'Baixo', area: 'down' },
]

export function DPad({ disabled, onPress }: DPadProps) {
    function press(key: NavKey) {
        tap()
        onPress(key)
    }

    return (
        <div className="dpad">
            {ARROWS.map(({ key, label, area }) => (
                <button
                    key={key}
                    type="button"
                    className={`btn btn-tv p-0 dpad-${area}`}
                    disabled={disabled}
                    aria-label={label}
                    onClick={() => press(key)}
                >
                    <svg className="icon icon-lg" viewBox="0 0 24 24" aria-hidden="true">
                        <path d="M6 15l6-6 6 6" />
                    </svg>
                </button>
            ))}
            <button
                type="button"
                className="btn btn-tv btn-tv-accent dpad-ok rounded-circle p-0 fs-5"
                disabled={disabled}
                onClick={() => press('ENTER')}
            >
                OK
            </button>
        </div>
    )
}
