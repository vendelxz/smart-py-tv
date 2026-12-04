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
        <div className="d-flex flex-column gap-3">
            <div className="dpad mx-auto">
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
            <div className="d-flex gap-2">
                <button
                    type="button"
                    className="btn btn-tv flex-fill d-flex align-items-center justify-content-center gap-2"
                    disabled={disabled}
                    onClick={() => press('BACK')}
                >
                    <svg className="icon" viewBox="0 0 24 24" aria-hidden="true">
                        <path d="M9 14L4 9l5-5" />
                        <path d="M20 20v-7a4 4 0 0 0-4-4H4" />
                    </svg>
                    Voltar
                </button>
                <button
                    type="button"
                    className="btn btn-tv flex-fill d-flex align-items-center justify-content-center gap-2"
                    disabled={disabled}
                    onClick={() => press('HOME')}
                >
                    <svg className="icon" viewBox="0 0 24 24" aria-hidden="true">
                        <path d="M3 9l9-7 9 7v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z" />
                        <path d="M9 22V12h6v10" />
                    </svg>
                    Início
                </button>
            </div>
        </div>
    )
}
