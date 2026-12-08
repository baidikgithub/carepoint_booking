import { fileURLToPath } from 'node:url'
import { defineConfig, loadEnv } from 'vite'
import react from '@vitejs/plugin-react'

// The project-wide .env lives one folder up (shared with docker compose and the backend).
// Only VITE_* variables are exposed to browser code.
const envDir = fileURLToPath(new URL('..', import.meta.url))

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, envDir, 'FRONTEND_')
  return {
    envDir,
    plugins: [react()],
    server: { port: Number(env.FRONTEND_PORT) || 5173, strictPort: true },
  }
})
