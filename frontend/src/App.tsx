import { useState } from 'react'

import { useTVRemote } from './hooks/useTVRemote'
import { RemotePage } from './pages/RemotePage'
import { SetupPage } from './pages/SetupPage'

export function App() {
    const remote = useTVRemote()
    const [managing, setManaging] = useState(false)
    const tvs = remote.tvs ?? []
    const noTVs = remote.tvs !== null && tvs.length === 0

    async function finishPairing(tvId: string) {
        await remote.refreshTVs()
        remote.selectTV(tvId)
        setManaging(false)
    }

    function chooseTV(tvId: string) {
        remote.selectTV(tvId)
        setManaging(false)
    }

    if (remote.server === 'online' && (managing || noTVs)) {
        return (
            <SetupPage
                tvs={tvs}
                onSelect={chooseTV}
                onPaired={(tvId) => void finishPairing(tvId)}
                onRemoved={() => void remote.refreshTVs()}
                onBack={noTVs ? null : () => setManaging(false)}
            />
        )
    }
    return <RemotePage remote={remote} onManage={() => setManaging(true)} />
}
