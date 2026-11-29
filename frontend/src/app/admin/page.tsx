'use client'

import { useRouter } from 'next/navigation'

export default function AdminPage() {
  const router = useRouter()

  return (
    <div className="flex flex-col h-full bg-gray-50">
      <div className="h-14 flex-shrink-0 flex items-center px-6 shadow-md" style={{ backgroundColor: '#A51417' }}>
        <button onClick={() => router.push('/')} className="text-white/80 hover:text-white mr-4 transition-colors">
          <svg width="20" height="20" fill="none" stroke="currentColor" strokeWidth="2" viewBox="0 0 24 24">
            <path d="M19 12H5M5 12l7-7M5 12l7 7" strokeLinecap="round" strokeLinejoin="round"/>
          </svg>
        </button>
        <span className="text-white font-semibold">Admin Panel</span>
      </div>
      <div className="flex-1 flex items-center justify-center">
        <div className="text-center">
          <div className="text-gray-400 text-lg font-semibold mb-2">Admin unavailable in prototype mode</div>
          <div className="text-gray-400 text-sm mb-6">Authentication is paused — all users run as a shared guest account.</div>
          <button
            onClick={() => router.push('/')}
            className="text-sm font-semibold text-white px-5 py-2.5 rounded-xl"
            style={{ backgroundColor: '#A51417' }}
          >
            Back to Planner
          </button>
        </div>
      </div>
    </div>
  )
}
