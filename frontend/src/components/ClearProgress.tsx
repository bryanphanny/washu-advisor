'use client'

import { useState } from 'react'
import { api } from '@/lib/api'

interface Props {
  onCleared: () => void
}

type Step = 'warn' | 'clearing' | 'error'

export default function ClearProgress({ onCleared }: Props) {
  const [step, setStep] = useState<Step | null>(null)
  const [errorMsg, setErrorMsg] = useState('')

  const open = () => setStep('warn')
  const cancel = () => {
    setStep(null)
    setErrorMsg('')
  }

  const confirmClear = async () => {
    setStep('clearing')
    try {
      await api.planner.reset()
      setStep(null)
      onCleared()
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : 'Reset failed')
      setStep('error')
    }
  }

  return (
    <>
      <button
        onClick={open}
        className="flex items-center gap-2 text-white/70 hover:text-white text-sm font-medium transition-colors"
        title="Clear all planner progress"
      >
        <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
          <polyline points="3 6 5 6 21 6"/>
          <path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/>
        </svg>
        Clear progress
      </button>

      {step !== null && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-black/40"
          onClick={step !== 'clearing' ? cancel : undefined}
        >
          <div className="bg-white rounded-2xl shadow-2xl w-full max-w-md mx-4 p-6" onClick={e => e.stopPropagation()}>

            {step === 'warn' && (
              <>
                <div className="flex items-center gap-3 mb-4">
                  <div className="w-10 h-10 rounded-full bg-red-100 flex items-center justify-center flex-shrink-0">
                    <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#A51417" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                      <path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"/>
                      <line x1="12" y1="9" x2="12" y2="13"/>
                      <line x1="12" y1="17" x2="12.01" y2="17"/>
                    </svg>
                  </div>
                  <div>
                    <div className="text-base font-bold text-gray-900">Clear all progress?</div>
                    <div className="text-sm text-gray-500 mt-0.5">This cannot be undone</div>
                  </div>
                </div>

                <p className="text-sm text-gray-600 mb-2">
                  This will:
                </p>
                <ul className="text-sm text-gray-600 space-y-1 mb-5 ml-4 list-disc">
                  <li>Delete every planned and completed course in your planner</li>
                  <li>Delete all AP/transfer credits</li>
                  <li>Delete all semesters, including any imported from a transcript</li>
                  <li>Recreate a fresh default 8-semester plan</li>
                </ul>

                <div className="flex gap-3">
                  <button
                    onClick={confirmClear}
                    className="flex-1 text-sm font-semibold text-white py-2.5 rounded-xl transition-colors"
                    style={{ backgroundColor: '#A51417' }}
                  >
                    Clear everything
                  </button>
                  <button
                    onClick={cancel}
                    className="flex-1 text-sm font-semibold text-gray-600 bg-gray-100 hover:bg-gray-200 py-2.5 rounded-xl transition-colors"
                  >
                    Cancel
                  </button>
                </div>
              </>
            )}

            {step === 'clearing' && (
              <div className="flex flex-col items-center py-6 gap-4">
                <div className="w-10 h-10 border-4 border-gray-200 rounded-full animate-spin" style={{ borderTopColor: '#A51417' }} />
                <div className="text-base font-semibold text-gray-700">Clearing progress...</div>
              </div>
            )}

            {step === 'error' && (
              <>
                <div className="flex items-center gap-3 mb-4">
                  <div className="w-10 h-10 rounded-full bg-red-100 flex items-center justify-center flex-shrink-0">
                    <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#dc2626" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                      <circle cx="12" cy="12" r="10"/><line x1="15" y1="9" x2="9" y2="15"/><line x1="9" y1="9" x2="15" y2="15"/>
                    </svg>
                  </div>
                  <div>
                    <div className="text-base font-bold text-gray-900">Reset failed</div>
                    <div className="text-sm text-gray-500 mt-0.5">{errorMsg}</div>
                  </div>
                </div>
                <button
                  onClick={cancel}
                  className="w-full text-sm font-semibold text-gray-600 bg-gray-100 hover:bg-gray-200 py-2.5 rounded-xl transition-colors"
                >
                  Close
                </button>
              </>
            )}

          </div>
        </div>
      )}
    </>
  )
}
