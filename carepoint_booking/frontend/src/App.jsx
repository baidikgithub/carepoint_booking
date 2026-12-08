import React, { useCallback, useEffect, useState } from 'react'
import { api, onUnauthorized, tokenStore } from './api'
import { APP_NAME, APP_TAGLINE } from './config'
import AuthForm from './components/AuthForm'
import SlotsView from './components/SlotsView'
import BookingsView from './components/BookingsView'
import AdminView from './components/AdminView'

const TABS = {
  book: { label: 'Available slots', title: 'Book an appointment' },
  history: { label: 'My bookings', title: 'My booking history' },
  admin: { label: 'Admin dashboard', title: 'Admin dashboard', admin: true },
}

export default function App() {
  const [user, setUser] = useState(null)
  const [checking, setChecking] = useState(() => Boolean(tokenStore.get()))
  const [tab, setTab] = useState('book')
  const [notice, setNotice] = useState(null) // { type: 'ok' | 'err', text }

  const notify = useCallback((type, text) => setNotice({ type, text }), [])

  const signOut = useCallback((message) => {
    tokenStore.clear()
    setUser(null)
    setTab('book')
    setNotice(message ? { type: 'err', text: message } : null)
  }, [])

  useEffect(() => {
    onUnauthorized(() => signOut('Your session has expired. Please sign in again.'))
  }, [signOut])

  // Restore an existing session on page load.
  useEffect(() => {
    if (!tokenStore.get()) return
    api('/auth/me')
      .then(setUser)
      .catch(() => tokenStore.clear())
      .finally(() => setChecking(false))
  }, [])

  function switchTab(next) {
    setTab(next)
    setNotice(null)
  }

  if (checking) return <div className="center muted">Loading…</div>

  if (!user) {
    return (
      <AuthForm
        notice={notice}
        onLogin={(token, loggedIn) => {
          tokenStore.set(token)
          setUser(loggedIn)
          setNotice(null)
        }}
      />
    )
  }

  const visibleTabs = Object.entries(TABS).filter(([, t]) => !t.admin || user.role === 'admin')

  return (
    <div className="layout">
      <aside>
        <h2>✚ {APP_NAME}</h2>
        <nav>
          {visibleTabs.map(([key, t]) => (
            <button key={key} className={tab === key ? 'active' : ''} onClick={() => switchTab(key)}>
              {t.label}
            </button>
          ))}
        </nav>
        <div className="who">
          <strong>{user.name}</strong>
          <small>{user.email} · {user.role}</small>
          <button className="ghost" onClick={() => signOut()}>Sign out</button>
        </div>
      </aside>
      <main>
        <header>
          <span>{APP_NAME.toUpperCase()}</span>
          <h1>{TABS[tab].title}</h1>
          {APP_TAGLINE && <p>{APP_TAGLINE}</p>}
        </header>

        {notice && (
          <div className={`notice ${notice.type}`} role={notice.type === 'err' ? 'alert' : 'status'}>
            <span>{notice.text}</span>
            <button className="link" onClick={() => setNotice(null)} aria-label="Dismiss">✕</button>
          </div>
        )}

        {tab === 'book' && <SlotsView notify={notify} />}
        {tab === 'history' && <BookingsView notify={notify} />}
        {tab === 'admin' && user.role === 'admin' && <AdminView notify={notify} />}

        <footer>{APP_NAME}</footer>
      </main>
    </div>
  )
}
