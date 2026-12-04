import type { TVSummary } from '../types/protocol'

interface TVPickerProps {
    tvs: TVSummary[]
    activeTVId: string | null
    onSelect: (tvId: string) => void
    onManage: () => void
}

export function TVPicker({ tvs, activeTVId, onSelect, onManage }: TVPickerProps) {
    return (
        <div className="d-flex align-items-center gap-2 flex-grow-1 min-w-0">
            <select
                className="form-select fw-semibold"
                aria-label="TV"
                value={activeTVId ?? ''}
                onChange={(event) => onSelect(event.target.value)}
            >
                {tvs.map((tv) => (
                    <option key={tv.id} value={tv.id}>
                        {tv.name}
                    </option>
                ))}
            </select>
            <button type="button" className="btn btn-tv flex-shrink-0" onClick={onManage}>
                TVs
            </button>
        </div>
    )
}
