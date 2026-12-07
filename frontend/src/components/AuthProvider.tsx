'use client'

import { createContext, useContext, useState, useEffect, ReactNode } from 'react'
import type { Session, User } from '@supabase/supabase-js'
import { supabase } from '@/lib/supabase'
import { api, setAuthToken } from '@/lib/api'
import LoginScreen from './LoginScreen'

const GUEST_STORAGE_KEY = 'washu-advisor-guest'

interface AuthContextType {
  session: Session | null
  user: User | null
  isGuest: boolean
  canUseAI: boolean
  signIn: (email: string, password: string) => Promise<void>
  signUp: (email: string, password: string) => Promise<void>
  signOut: () => Promise<void>
}

const AuthContext = createContext<AuthContextType | null>(null)

export function AuthProvider({ children }: { children: ReactNode }) {
  const [session, setSession] = useState<Session | null>(null)
  const [isGuest, setIsGuest] = useState(false)
  const [initialized, setInitialized] = useState(false)

  useEffect(() => {
    const { data: { subscription } } = supabase.auth.onAuthStateChange(async (event, newSession) => {
      setSession(newSession)

      if (newSession) {
        // A real session always wins over a previously-chosen guest session.
        localStorage.removeItem(GUEST_STORAGE_KEY)
        setIsGuest(false)
        setAuthToken(newSession.access_token)
      }

      if (event === 'INITIAL_SESSION') {
        if (newSession) {
          await api.planner.init().catch(() => {})
        } else if (localStorage.getItem(GUEST_STORAGE_KEY) === 'true') {
          setIsGuest(true)
          setAuthToken('guest-token')
          await api.planner.init().catch(() => {})
        }
        setInitialized(true)
      } else if (event === 'SIGNED_IN' && newSession) {
        await api.planner.init().catch(() => {})
      } else if (event === 'SIGNED_OUT') {
        setAuthToken(null)
      }
    })

    return () => subscription.unsubscribe()
  }, [])

  const signIn = async (email: string, password: string) => {
    const { error } = await supabase.auth.signInWithPassword({ email, password })
    if (error) throw error
  }

  const signUp = async (email: string, password: string) => {
    const { error } = await supabase.auth.signUp({ email, password })
    if (error) throw error
  }

  const continueAsGuest = () => {
    localStorage.setItem(GUEST_STORAGE_KEY, 'true')
    setIsGuest(true)
    setAuthToken('guest-token')
    api.planner.init().catch(() => {})
  }

  const signOut = async () => {
    localStorage.removeItem(GUEST_STORAGE_KEY)
    setIsGuest(false)
    setAuthToken(null)
    if (session) await supabase.auth.signOut()
  }

  if (!initialized) {
    return (
      <div className="flex h-full items-center justify-center text-gray-400 text-sm">
        Loading...
      </div>
    )
  }

  if (!session && !isGuest) {
    return <LoginScreen signIn={signIn} signUp={signUp} onGuest={continueAsGuest} />
  }

  return (
    <AuthContext.Provider
      value={{ session, user: session?.user ?? null, isGuest, canUseAI: true, signIn, signUp, signOut }}
    >
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth() {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error('useAuth must be used within AuthProvider')
  return ctx
}
