import React, { useState } from 'react'
import { api } from '../api'
import { APP_NAME, APP_TAGLINE } from '../config'

const EMPTY = { name: '', email: '', password: '', confirm: '' }

export default function AuthForm({ onLogin, notice }) {
  const [mode, setMode] = useState('login')
  const [form, setForm] = useState(EMPTY)
  const [error, setError] = useState(notice?.type === 'err' ? notice.text : '')
  const [busy, setBusy] = useState(false)
  const isRegister = mode === 'register'

  const update = (field) => (e) => setForm((f) => ({ ...f, [field]: e.target.value }))

  function switchMode() {
    setMode(isRegister ? 'login' : 'register')
    setForm((f) => ({ ...EMPTY, email: f.email }))
    setError('')
  }

  async function submit(e) {
    e.preventDefault()
    setError('')
    if (isRegister && form.password !== form.confirm) {
      setError('Passwords do not match.')
      return
    }
    setBusy(true)
    try {
      const credentials = { email: form.email.trim(), password: form.password }
      if (isRegister) {
        await api('/auth/register', { method: 'POST', body: { name: form.name.trim(), ...credentials }, auth: false })
      }
      const session = await api('/auth/login', { method: 'POST', body: credentials, auth: false })
      onLogin(session.access_token, session.user)
    } catch (err) {
      setError(err.message)
      setBusy(false)
    }
  }

  return (
    <div className="auth">
      <form onSubmit={submit}>
        <h1>{APP_NAME}</h1>
        {APP_TAGLINE && <p className="muted">{APP_TAGLINE}</p>}
        <h2>{isRegister ? 'Create an account' : 'Sign in'}</h2>

        {isRegister && (
          <label>
            Full name
            <input value={form.name} onChange={update('name')} minLength={2} maxLength={100} autoComplete="name" required />
          </label>
        )}
        <label>
          Email
          <input type="email" value={form.email} onChange={update('email')} autoComplete="email" required />
        </label>
        <label>
          Password
          <input
            type="password"
            value={form.password}
            onChange={update('password')}
            minLength={isRegister ? 10 : undefined}
            maxLength={72}
            autoComplete={isRegister ? 'new-password' : 'current-password'}
            required
          />
        </label>
        {isRegister && (
          <>
            <small className="hint">At least 10 characters, including a letter and a number.</small>
            <label>
              Confirm password
              <input type="password" value={form.confirm} onChange={update('confirm')} autoComplete="new-password" required />
            </label>
          </>
        )}

        {error && <p className="notice err">{error}</p>}

        <button type="submit" disabled={busy}>
          {busy ? 'Please wait…' : isRegister ? 'Create account' : 'Sign in'}
        </button>
        <button type="button" className="link" onClick={switchMode}>
          {isRegister ? 'Already have an account? Sign in' : "Don't have an account? Register"}
        </button>
      </form>
    </div>
  )
}
