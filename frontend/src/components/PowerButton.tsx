interface PowerButtonProps {
    isOn: boolean
    onToggle: () => void
}

export function PowerButton({ isOn, onToggle }: PowerButtonProps) {
    return (
        <button type="button" className="power" onClick={onToggle} aria-label={isOn ? 'Desligar' : 'Ligar'}>
            {isOn ? 'Desligar' : 'Ligar'}
        </button>
    )
}
