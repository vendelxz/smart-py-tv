import react from '@vitejs/plugin-react'
import { defineConfig } from 'vitest/config'

const backend = 'http://localhost:8000'

export default defineConfig({
    plugins: [react()],
    build: {
        outDir: '../backend/app/static',
        emptyOutDir: true,
    },
    server: {
        proxy: {
            '/api': backend,
            '/ws': { target: backend, ws: true },
        },
    },
    test: {
        environment: 'jsdom',
        setupFiles: ['src/test/setup.ts'],
    },
})
