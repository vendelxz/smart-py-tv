import type { NavKey } from '../types/protocol'
import { tap } from '../utils/haptics'

interface NavButtonsProps {
    disabled: boolean
    onPress: (key: NavKey) => void
}

export function NavButtons({ disabled, onPress }: NavButtonsProps) {
    function press(key: NavKey) {
        tap()
        onPress(key)
    }

    return (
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
    )
}
