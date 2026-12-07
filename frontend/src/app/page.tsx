'use client'

import { useState, useEffect, useCallback, useRef } from 'react'
import { DndContext, DragEndEvent, DragOverlay, DragStartEvent, MeasuringStrategy, MouseSensor, TouchSensor, pointerWithin, useSensor, useSensors } from '@dnd-kit/core'
import NavBar from '@/components/NavBar'
import RequirementsSidebar from '@/components/RequirementsSidebar'
import SemesterGrid from '@/components/SemesterGrid'
import CourseCatalog from '@/components/CourseCatalog'
import Chat from '@/components/Chat'
import { api } from '@/lib/api'
import type { AuditCategory, UserCourse, Course, Semester } from '@/lib/types'
import styles from './page.module.scss'

type MobilePane = 'requirements' | 'planner' | 'catalog'

export default function Page() {
  const [mobilePane, setMobilePane] = useState<MobilePane>('planner')
  const [audit, setAudit] = useState<AuditCategory[]>([])
  const [userCourses, setUserCourses] = useState<UserCourse[]>([])
  const [catalog, setCatalog] = useState<Course[]>([])
  const [semesters, setSemesters] = useState<Semester[]>([])
  const [activeCourse, setActiveCourse] = useState<Course | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [duplicateWarning, setDuplicateWarning] = useState<string | null>(null)
  const warningTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null)

  const showDuplicateWarning = (message: string) => {
    if (warningTimerRef.current) clearTimeout(warningTimerRef.current)
    setDuplicateWarning(message)
    warningTimerRef.current = setTimeout(() => setDuplicateWarning(null), 4000)
  }

  const sensors = useSensors(
    useSensor(MouseSensor, { activationConstraint: { distance: 5 } }),
    useSensor(TouchSensor, { activationConstraint: { delay: 250, tolerance: 5 } }),
  )

  const computeGPA = useCallback((courses: UserCourse[], includePlanned: boolean) => {
    const gradable = courses.filter(c =>
      (includePlanned ? true : !c.is_planned) && c.grade_points != null
    )
    if (gradable.length === 0) return null
    const totalPoints = gradable.reduce((s, c) => s + (c.grade_points! * c.credits), 0)
    const totalCredits = gradable.reduce((s, c) => s + c.credits, 0)
    return totalCredits > 0 ? totalPoints / totalCredits : null
  }, [])

  const computeTotalCredits = useCallback((courses: UserCourse[]) => {
    return courses.filter(c => c.grade !== 'W').reduce((s, c) => s + c.credits, 0)
  }, [])

  const loadAll = useCallback(async () => {
    try {
      const [auditData, coursesData, userCoursesData, semestersData] = await Promise.all([
        api.requirements.audit(),
        api.courses.list(),
        api.planner.all(),
        api.planner.semesters(),
      ])
      setAudit(auditData)
      setCatalog(coursesData)
      setUserCourses(userCoursesData)
      setSemesters(semestersData)
    } catch {
      setError('Could not connect to backend. Make sure the FastAPI server is running on port 8000.')
    } finally {
      setLoading(false)
    }
  }, [])

  const initRef = useRef(false)
  useEffect(() => {
    if (initRef.current) return
    initRef.current = true
    loadAll()
  }, [loadAll])

  const refreshAudit = async () => {
    const auditData = await api.requirements.audit()
    setAudit(auditData)
  }

  const handleDragStart = (event: DragStartEvent) => {
    if (event.active.data.current?.type === 'catalog') {
      setActiveCourse(event.active.data.current.course)
    }
  }

  const handleDragEnd = async (event: DragEndEvent) => {
    const { active, over } = event
    setActiveCourse(null)
    if (!over) return

    const semesterId = Number(String(over.id).replace('semester-', ''))
    const semester = semesters.find(s => s.id === semesterId)
    if (!semester || semester.is_completed) return

    if (active.data.current?.type === 'catalog') {
      const course = active.data.current.course as Course
      const existing = userCourses.find(uc => uc.course_code === course.code)
      if (existing) {
        const status = existing.is_planned
          ? 'already planned'
          : existing.grade
          ? `already completed (grade: ${existing.grade})`
          : 'already in your planner'
        showDuplicateWarning(`You already have ${course.code} — ${status}.`)
        return
      }

      const added = await api.planner.add({
        semester_id: semesterId,
        course_code: course.code,
        course_name: course.name,
        credits: course.credits,
      })
      setUserCourses(prev => [...prev, added])
      await refreshAudit()
    } else if (active.data.current?.type === 'planned') {
      const uc = active.data.current.userCourse as UserCourse
      if (uc.semester_id === semesterId) return
      const updated = await api.planner.move(uc.id, semesterId)
      setUserCourses(prev => prev.map(c => c.id === updated.id ? updated : c))
    }
  }

  const handleRemovePlanned = async (id: number) => {
    await api.planner.remove(id)
    setUserCourses(prev => prev.filter(c => c.id !== id))
    await refreshAudit()
  }

  const handleSetGrade = async (id: number, grade: string | null, gradePoints: number | null) => {
    const updated = await api.planner.setGrade(id, grade, gradePoints)
    setUserCourses(prev => prev.map(c => c.id === updated.id ? updated : c))
  }

  const handleAddAP = async (course: { course_code: string; course_name: string; credits: number }) => {
    const added = await api.planner.addAP(course)
    setUserCourses(prev => [...prev, added])
    await refreshAudit()
  }

  const handleRemoveAP = async (id: number) => {
    await api.planner.removeAP(id)
    setUserCourses(prev => prev.filter(c => c.id !== id))
    await refreshAudit()
  }

  const sortSemesters = (list: Semester[]) =>
    [...list].sort((a, b) =>
      a.year !== b.year ? a.year - b.year : ['Spring','Summer','Fall'].indexOf(a.term) - ['Spring','Summer','Fall'].indexOf(b.term)
    )

  const handleAddSemester = async (term: string, year: number) => {
    const sem = await api.planner.addSemester(term, year)
    setSemesters(prev => sortSemesters([...prev, sem]))
  }

  const handleRemoveSemester = async (id: number) => {
    await api.planner.removeSemester(id)
    setSemesters(prev => prev.filter(s => s.id !== id))
    setUserCourses(prev => prev.filter(c => c.semester_id !== id))
    await refreshAudit()
  }

  const handleGenerateSemesters = async (startTerm: string, startYear: number) => {
    const updated = await api.planner.generateSemesters(startTerm, startYear)
    setSemesters(sortSemesters(updated))
    const refreshed = await api.planner.all()
    setUserCourses(refreshed)
    await refreshAudit()
  }

  if (loading) {
    return (
      <div className="flex flex-col h-full">
        <NavBar onTranscriptImported={loadAll} />
        <div className="flex-1 flex items-center justify-center text-gray-400 text-sm">
          Loading your degree plan...
        </div>
      </div>
    )
  }

  if (error) {
    return (
      <div className="flex flex-col h-full">
        <NavBar onTranscriptImported={loadAll} />
        <div className="flex-1 flex items-center justify-center">
          <div className="text-center max-w-md">
            <div className="text-red-500 font-semibold mb-2">Connection Error</div>
            <div className="text-gray-500 text-sm">{error}</div>
            <button
              onClick={loadAll}
              className="mt-4 px-4 py-2 text-white text-sm rounded-md"
              style={{ backgroundColor: '#A51417' }}
            >
              Retry
            </button>
          </div>
        </div>
      </div>
    )
  }

  const plannedCodes = new Set(
    userCourses.filter(c => c.is_planned).map(c => c.course_code)
  )

  return (
    <DndContext
      sensors={sensors}
      collisionDetection={pointerWithin}
      measuring={{ droppable: { strategy: MeasuringStrategy.Always } }}
      onDragStart={handleDragStart}
      onDragEnd={handleDragEnd}
    >
      <div className="flex flex-col h-full">
        <NavBar onTranscriptImported={loadAll} />

        <div className={styles.tabBar}>
          {([
            { key: 'requirements', label: 'Requirements' },
            { key: 'planner', label: 'Planner' },
            { key: 'catalog', label: 'Catalog' },
          ] as { key: MobilePane; label: string }[]).map(tab => (
            <button
              key={tab.key}
              onClick={() => setMobilePane(tab.key)}
              className={`flex-1 text-sm font-semibold py-3 border-b-2 transition-colors ${
                mobilePane === tab.key
                  ? 'text-[#A51417] border-[#A51417]'
                  : 'text-gray-400 border-transparent'
              }`}
            >
              {tab.label}
            </button>
          ))}
        </div>

        <div className={`flex flex-1 overflow-hidden ${styles.body}`}>
          <div className={`${styles.pane} ${mobilePane === 'requirements' ? styles.paneActive : ''}`}>
            <RequirementsSidebar audit={audit} currentGPA={computeGPA(userCourses, false) ?? 0} />
          </div>
          <div className={`${styles.pane} ${mobilePane === 'planner' ? styles.paneActive : ''}`}>
            <SemesterGrid
              semesters={semesters}
              userCourses={userCourses}
              onRemovePlanned={handleRemovePlanned}
              onSetGrade={handleSetGrade}
              onAddAP={handleAddAP}
              onRemoveAP={handleRemoveAP}
              onAddSemester={handleAddSemester}
              onRemoveSemester={handleRemoveSemester}
              onGenerateSemesters={handleGenerateSemesters}
              currentGPA={computeGPA(userCourses, false) ?? 0}
              projectedGPA={computeGPA(userCourses, true)}
              totalCredits={computeTotalCredits(userCourses)}
            />
          </div>
          <div className={`${styles.pane} ${mobilePane === 'catalog' ? styles.paneActive : ''}`}>
            <CourseCatalog catalog={catalog} plannedCodes={plannedCodes} />
          </div>
        </div>
      </div>

      <DragOverlay dropAnimation={null}>
        {activeCourse && (
          <div
            className="bg-white border-2 rounded-lg px-3 py-2 shadow-2xl text-xs font-semibold text-gray-800 pointer-events-none"
            style={{ borderColor: '#A51417', minWidth: 160 }}
          >
            <div>{activeCourse.code}</div>
            <div className="text-gray-500 font-normal">{activeCourse.name}</div>
          </div>
        )}
      </DragOverlay>

      {duplicateWarning && (
        <div className="fixed top-4 left-1/2 -translate-x-1/2 z-50 flex items-center gap-2 bg-amber-50 border border-amber-300 text-amber-800 text-sm font-medium px-4 py-2.5 rounded-xl shadow-lg">
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className="flex-shrink-0">
            <path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"/>
            <line x1="12" y1="9" x2="12" y2="13"/>
            <line x1="12" y1="17" x2="12.01" y2="17"/>
          </svg>
          {duplicateWarning}
        </div>
      )}

      <Chat />
    </DndContext>
  )
}
