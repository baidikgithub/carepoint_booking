// All values come from the project .env file (VITE_* variables). See ../.env.example.
const env = import.meta.env

if (!env.VITE_API_URL) {
  console.warn('VITE_API_URL is not set in .env; falling back to http://localhost:8000/api')
}

export const API_URL = (env.VITE_API_URL || 'http://localhost:8000/api').replace(/\/+$/, '')
export const APP_NAME = env.VITE_APP_NAME || 'CarePoint'
export const APP_TAGLINE = env.VITE_APP_TAGLINE || ''
