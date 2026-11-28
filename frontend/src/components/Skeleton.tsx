import type { ReactNode } from 'react'
import { SLOW_SERVER_MESSAGE } from './StatusMessage'

// Loading placeholders shaped like the content they stand in for, so the page
// doesn't jump when data arrives. Each exported skeleton is one status region:
// screen readers hear its label, and the shapes themselves are hidden from them.

const TITLE_WIDTHS = ['w-3/5', 'w-2/5', 'w-1/2', 'w-2/3', 'w-1/3']
const LINE_WIDTHS = ['w-full', 'w-11/12', 'w-4/5', 'w-5/6']
const CHIP_WIDTHS = ['w-16', 'w-20', 'w-14', 'w-24', 'w-16', 'w-20']

const rows = (count: number) => Array.from({ length: count }, (_, index) => index)
const pick = (widths: string[], index: number) => widths[index % widths.length]

export function Bone({ className = '' }: { className?: string }) {
  return <span aria-hidden="true" className={`block rounded-md bg-gray-200 motion-safe:animate-pulse ${className}`} />
}

interface StatusProps {
  label: string
  slow?: boolean
  className?: string
  children: ReactNode
}

function SkeletonStatus({ label, slow = false, className, children }: StatusProps) {
  return (
    <div role="status" className={className}>
      <span className="sr-only">{label}</span>
      {children}
      {slow && <p className="text-sm text-amber-700">{SLOW_SERVER_MESSAGE}</p>}
    </div>
  )
}

interface SkeletonProps {
  label: string
  slow?: boolean
}

function Field({ tall = false, className = '' }: { tall?: boolean; className?: string }) {
  return (
    <div className={`space-y-1.5 ${className}`}>
      <Bone className="h-4 w-24" />
      <Bone className={`w-full ${tall ? 'h-40' : 'h-9'}`} />
    </div>
  )
}

// Matches the bordered cards on the history and documents pages.
function CardRows({ count, actions = false }: { count: number; actions?: boolean }) {
  return rows(count).map((index) => (
    <div key={index} className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-gray-200 bg-white p-4">
      <div className="min-w-0 flex-1 space-y-2">
        <Bone className={`h-5 ${pick(TITLE_WIDTHS, index)}`} />
        <Bone className="h-4 w-40" />
      </div>
      {actions && (
        <div className="flex gap-2">
          <Bone className="h-9 w-20" />
          <Bone className="h-9 w-32" />
          <Bone className="h-9 w-24" />
        </div>
      )}
    </div>
  ))
}

function JobCardShape() {
  return (
    <div className="flex flex-wrap items-start justify-between gap-4 rounded-xl border border-gray-200 bg-white p-5">
      <div className="min-w-0 flex-1 space-y-2.5">
        <Bone className="h-6 w-2/3" />
        <Bone className="h-4 w-1/3" />
        <Bone className="h-4 w-1/4" />
        <div className="flex gap-2">
          <Bone className="h-5 w-16 rounded-full" />
          <Bone className="h-5 w-20 rounded-full" />
        </div>
        <Bone className="h-3 w-24" />
      </div>
      <div className="flex gap-2">
        <Bone className="h-9 w-16" />
        <Bone className="h-9 w-16" />
      </div>
    </div>
  )
}

function SkillChips() {
  return (
    <>
      <Bone className="h-4 w-56" />
      <div className="flex flex-wrap gap-2">
        {CHIP_WIDTHS.map((width, index) => <Bone key={index} className={`h-7 rounded-full ${width}`} />)}
      </div>
      <div className="flex gap-2">
        <Bone className="h-9 w-36 rounded-lg" />
        <Bone className="h-9 w-44 rounded-lg" />
      </div>
    </>
  )
}

function JobDetailShape() {
  return (
    <>
      <JobCardShape />
      <div className="space-y-3 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
        <Bone className="h-6 w-40" />
        <SkillChips />
      </div>
      <div className="space-y-5 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
        <Bone className="h-6 w-36" />
        <Bone className="h-9 w-48 rounded-lg" />
        {rows(2).map((group) => (
          <div key={group} className="space-y-2">
            <Bone className="h-5 w-32" />
            {rows(3).map((line) => <Bone key={line} className={`h-4 ${pick(LINE_WIDTHS, line + group)}`} />)}
          </div>
        ))}
      </div>
    </>
  )
}

// The editor's document is wider than a PDF viewer's page, so it passes its own width.
function PageShape({ width = 'max-w-xl' }: { width?: string }) {
  return (
    <div className={`mx-auto aspect-[8.5/11] w-full ${width} space-y-6 bg-white p-8 shadow-sm ring-1 ring-gray-200`}>
      <div className="flex flex-col items-center gap-2">
        <Bone className="h-6 w-1/3" />
        <Bone className="h-3 w-1/2" />
      </div>
      {rows(3).map((section) => (
        <div key={section} className="space-y-2">
          <Bone className="h-4 w-28" />
          {rows(3).map((line) => <Bone key={line} className={`h-3 ${pick(LINE_WIDTHS, line + section)}`} />)}
        </div>
      ))}
    </div>
  )
}

// A full screen with the app header, for before the layout has rendered.
export function AppSkeleton({ label }: SkeletonProps) {
  return (
    <SkeletonStatus label={label} className="min-h-screen bg-gray-50">
      <div className="border-b border-gray-200 bg-white">
        <div className="mx-auto flex max-w-5xl items-center gap-6 px-4 py-3">
          <Bone className="h-7 w-20" />
          <div className="flex flex-1 gap-4">{rows(5).map((index) => <Bone key={index} className="h-4 w-14" />)}</div>
          <Bone className="size-8 rounded-full" />
        </div>
      </div>
      <div className="mx-auto max-w-5xl space-y-4 px-4 py-8">
        <Bone className="h-8 w-48" />
        <CardRows count={3} />
      </div>
    </SkeletonStatus>
  )
}

export function AuthPageSkeleton({ label }: SkeletonProps) {
  return (
    <SkeletonStatus label={label} className="flex min-h-screen items-center justify-center bg-gray-50 px-4">
      <div className="w-full max-w-sm space-y-4 rounded-xl border border-gray-200 bg-white p-6 shadow-sm">
        <Bone className="h-6 w-32" />
        <Field />
        <Field />
        <Bone className="h-10 w-full" />
      </div>
    </SkeletonStatus>
  )
}

export function PageSkeleton({ label, slow }: SkeletonProps) {
  return (
    <SkeletonStatus label={label} slow={slow} className="space-y-4">
      <Bone className="h-8 w-48" />
      <CardRows count={3} />
    </SkeletonStatus>
  )
}

export function CardListSkeleton({ label, actions = false }: SkeletonProps & { actions?: boolean }) {
  return (
    <SkeletonStatus label={label} className="space-y-4">
      <CardRows count={3} actions={actions} />
    </SkeletonStatus>
  )
}

export function JobCardListSkeleton({ label, slow }: SkeletonProps) {
  return (
    <SkeletonStatus label={label} slow={slow} className="space-y-4">
      {rows(3).map((index) => <JobCardShape key={index} />)}
    </SkeletonStatus>
  )
}

// The job list with the selected posting beside it on large screens.
export function JobBrowserSkeleton({ label, slow }: SkeletonProps) {
  return (
    <SkeletonStatus label={label} slow={slow} className="space-y-4">
      <div className="grid gap-4 lg:grid-cols-[minmax(0,2fr)_minmax(0,3fr)]">
        <div className="space-y-2">
          {rows(6).map((index) => (
            <div key={index} className="space-y-2 rounded-xl border border-slate-200 bg-white px-4 py-3">
              <Bone className={`h-5 ${pick(TITLE_WIDTHS, index)}`} />
              <Bone className="h-4 w-1/3" />
              <Bone className="h-3 w-1/4" />
            </div>
          ))}
        </div>
        <div className="hidden min-w-0 space-y-3 lg:block">
          <JobDetailShape />
        </div>
      </div>
    </SkeletonStatus>
  )
}

export function JobDetailSkeleton({ label }: SkeletonProps) {
  return (
    <SkeletonStatus label={label} className="min-w-0 space-y-3">
      <JobDetailShape />
    </SkeletonStatus>
  )
}

export function SkillOverlapSkeleton({ label }: SkeletonProps) {
  return (
    <SkeletonStatus label={label} className="space-y-3">
      <SkillChips />
    </SkeletonStatus>
  )
}

export function AnalysisSkeleton({ label }: SkeletonProps) {
  return (
    <SkeletonStatus label={label} className="space-y-5">
      <div className="space-y-2.5">
        <Bone className="h-4 w-28" />
        <Bone className="h-8 w-2/3" />
        <Bone className="h-4 w-1/3" />
      </div>
      <div className="space-y-3 rounded-xl border border-indigo-200 bg-indigo-50/50 p-5">
        <div className="flex flex-wrap gap-5">
          <Bone className="h-7 w-40" />
          <Bone className="h-7 w-24" />
        </div>
        <Bone className="h-4 w-2/3" />
      </div>
      {[3, 4].map((lines, card) => (
        <div key={card} className="space-y-3 rounded-xl border border-gray-200 bg-white p-5">
          <Bone className="h-6 w-44" />
          {rows(lines).map((line) => <Bone key={line} className={`h-4 ${pick(LINE_WIDTHS, line + card)}`} />)}
        </div>
      ))}
    </SkeletonStatus>
  )
}

// Rows inside a profile section: resume choices, scored analyses, or plain rows
// with a trailing action.
export function SectionRowsSkeleton({ label, variant = 'plain' }: SkeletonProps & { variant?: 'choice' | 'score' | 'plain' }) {
  const choice = variant === 'choice'
  return (
    <SkeletonStatus label={label}>
      <div className={choice ? 'space-y-1.5' : 'divide-y divide-gray-100'}>
        {rows(3).map((index) => (
          <div key={index} className={`flex items-center gap-3 ${choice ? 'rounded-lg border border-gray-200 px-3 py-2.5' : 'py-2.5'}`}>
            {choice && <Bone className="size-4 rounded-full" />}
            {variant === 'score' && <Bone className="size-10 rounded-full" />}
            <div className="min-w-0 flex-1 space-y-1.5">
              <Bone className={`h-4 ${pick(TITLE_WIDTHS, index)}`} />
              <Bone className="h-3 w-1/3" />
            </div>
            {variant === 'plain' && <Bone className="size-7" />}
          </div>
        ))}
      </div>
    </SkeletonStatus>
  )
}

export function ProfileFormSkeleton({ label }: SkeletonProps) {
  return (
    <SkeletonStatus label={label} className="space-y-4">
      <div className="grid gap-4 sm:grid-cols-2">
        {rows(7).map((index) => <Field key={index} className={index === 4 ? 'sm:col-span-2' : ''} />)}
      </div>
      <Bone className="h-9 w-32" />
    </SkeletonStatus>
  )
}

export function AnalyzeFormSkeleton({ label }: SkeletonProps) {
  return (
    <SkeletonStatus label={label} className="max-w-2xl space-y-4 rounded-xl border border-gray-200 bg-white p-5">
      <Field />
      <Field />
      <Field tall />
      <Bone className="h-10 w-32" />
    </SkeletonStatus>
  )
}

export function PdfSkeleton({ label, className = '' }: SkeletonProps & { className?: string }) {
  return (
    <SkeletonStatus label={label} className={`overflow-hidden bg-gray-100 p-6 ${className}`}>
      <PageShape />
    </SkeletonStatus>
  )
}

// The editor's toolbar, document, and chat column.
export function EditorSkeleton({ label, slow }: SkeletonProps) {
  return (
    <SkeletonStatus
      label={label}
      className="grid grid-cols-1 lg:h-full lg:grid-cols-[minmax(0,1fr)_460px] lg:grid-rows-[auto_minmax(0,1fr)] xl:grid-cols-[minmax(0,1fr)_520px]"
    >
      <div className="flex flex-wrap items-center gap-x-4 gap-y-2 border-b border-gray-200 bg-white px-4 py-2.5">
        <Bone className="h-4 w-24" />
        <div className="min-w-0 flex-1 space-y-1.5">
          <Bone className="h-6 w-56" />
          <Bone className="h-3 w-40" />
        </div>
        {slow && <p className="text-sm text-amber-700">{SLOW_SERVER_MESSAGE}</p>}
        <div className="flex gap-2">
          <Bone className="h-8 w-36" />
          <Bone className="h-8 w-28" />
          <Bone className="h-8 w-24" />
          <Bone className="h-8 w-28" />
        </div>
      </div>
      <div className="h-[75vh] overflow-hidden bg-gray-100 p-6 lg:col-start-1 lg:row-start-2 lg:h-auto">
        <PageShape width="max-w-2xl" />
      </div>
      <div className="hidden border-l border-gray-200 bg-white lg:col-start-2 lg:row-span-2 lg:row-start-1 lg:flex lg:flex-col">
        <div className="flex items-center justify-between border-b border-gray-200 px-4 py-3">
          <Bone className="h-5 w-24" />
          <Bone className="size-6" />
        </div>
        <div className="flex-1 space-y-4 p-4">
          <Bone className="h-16 w-4/5 rounded-2xl" />
          <Bone className="ml-auto h-10 w-3/5 rounded-2xl" />
          <Bone className="h-24 w-4/5 rounded-2xl" />
        </div>
        <div className="border-t border-gray-200 p-4">
          <Bone className="h-20 w-full rounded-xl" />
        </div>
      </div>
    </SkeletonStatus>
  )
}
