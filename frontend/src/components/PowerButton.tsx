interface PowerButtonProps {
    isOn: boolean
    onToggle: () => void
}

export function PowerButton({ isOn, onToggle }: PowerButtonProps) {
    const tone = isOn ? 'btn-tv-danger' : 'btn-tv-success'
    return (
        <button
            type="button"
            className={`btn btn-tv btn-icon rounded-circle flex-shrink-0 ${tone}`}
            onClick={onToggle}
            aria-label={isOn ? 'Desligar' : 'Ligar'}
        >
            <svg className="icon" viewBox="0 0 24 24" aria-hidden="true">
                <path d="M18.36 6.64a9 9 0 1 1-12.73 0" />
                <path d="M12 2v10" />
            </svg>
        </button>
    )
}
