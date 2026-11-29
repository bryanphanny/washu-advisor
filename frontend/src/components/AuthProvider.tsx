'use client'

import { createContext, useContext, useEffect, ReactNode } from 'react'
import { api, setAuthToken } from '@/lib/api'

// Prototype mode — no Supabase auth. Token is set at module load so every
// API call has it before any component mounts.
setAuthToken('guest-token')

interface AuthContextType {
  canUseAI: boolean
  isAdmin: boolean
  isGuest: boolean
  signOut: () => void
}

const AuthContext = createContext<AuthContextType | null>(null)

const VALUE: AuthContextType = {
  canUseAI: true,
  isAdmin: false,
  isGuest: true,
  signOut: () => {},
}

export function AuthProvider({ children }: { children: ReactNode }) {
  useEffect(() => {
    api.planner.init().catch(() => {})
  }, [])

  return (
    <AuthContext.Provider value={VALUE}>
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth() {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error('useAuth must be used within AuthProvider')
  return ctx
}
