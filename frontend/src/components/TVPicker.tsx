import type { TVSummary } from '../types/protocol'

interface TVPickerProps {
    tvs: TVSummary[]
    activeTVId: string | null
    onSelect: (tvId: string) => void
    onManage: () => void
}

export function TVPicker({ tvs, activeTVId, onSelect, onManage }: TVPickerProps) {
    return (
        <div className="tv-picker">
            <select aria-label="TV" value={activeTVId ?? ''} onChange={(event) => onSelect(event.target.value)}>
                {tvs.map((tv) => (
                    <option key={tv.id} value={tv.id}>
                        {tv.name}
                    </option>
                ))}
            </select>
            <button type="button" className="secondary" onClick={onManage}>
                TVs
            </button>
        </div>
    )
}
