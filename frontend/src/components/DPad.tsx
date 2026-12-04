import type { NavKey } from '../types/protocol'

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
    return (
        <div className="dpad-section">
            <div className="dpad">
                {ARROWS.map(({ key, label, area }) => (
                    <button
                        key={key}
                        type="button"
                        className={`dpad-arrow dpad-${area}`}
                        disabled={disabled}
                        aria-label={label}
                        onClick={() => onPress(key)}
                    >
                        <svg viewBox="0 0 24 24" aria-hidden="true">
                            <path d="M6 15l6-6 6 6" />
                        </svg>
                    </button>
                ))}
                <button type="button" className="dpad-ok" disabled={disabled} onClick={() => onPress('ENTER')}>
                    OK
                </button>
            </div>
            <div className="row">
                <button type="button" disabled={disabled} onClick={() => onPress('BACK')}>
                    Voltar
                </button>
                <button type="button" disabled={disabled} onClick={() => onPress('HOME')}>
                    Início
                </button>
            </div>
        </div>
    )
}
