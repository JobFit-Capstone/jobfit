import type { ReactNode } from 'react'
import { container } from './PageHeader'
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
      <Bone className={`w-full rounded-xl ${tall ? 'h-40' : 'h-[46px]'}`} />
    </div>
  )
}

// Matches the bordered cards on the history and documents pages.
function CardRows({ count, actions = false }: { count: number; actions?: boolean }) {
  return rows(count).map((index) => (
    <div key={index} className="flex flex-wrap items-center justify-between gap-3 rounded-[20px] border border-line bg-white p-5">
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
    <div className="flex flex-wrap items-start justify-between gap-4 rounded-3xl border border-line bg-white p-6">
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
      <div className="space-y-3 rounded-3xl border border-line bg-white p-6">
        <Bone className="h-6 w-40" />
        <SkillChips />
      </div>
      <div className="space-y-5 rounded-3xl border border-line bg-white p-6">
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
    <SkeletonStatus label={label} className="min-h-screen bg-surface">
      <div className="border-b border-gray-200 bg-white">
        <div className={`${container} flex items-center gap-7 py-3`}>
          <Bone className="h-10 w-32 rounded-xl" />
          <div className="flex flex-1 gap-2">{rows(5).map((index) => <Bone key={index} className="h-9 w-24 rounded-full" />)}</div>
          <Bone className="size-11 rounded-full" />
        </div>
      </div>
      <div className={`${container} space-y-4 py-10`}>
        <Bone className="h-12 w-72" />
        <CardRows count={3} />
      </div>
    </SkeletonStatus>
  )
}

export function AuthPageSkeleton({ label }: SkeletonProps) {
  return (
    <SkeletonStatus label={label} className="min-h-screen bg-surface">
      <div className="border-b border-line bg-white">
        <div className={`${container} flex items-center justify-between py-3`}>
          <Bone className="h-10 w-32 rounded-xl" />
          <Bone className="h-11 w-40 rounded-full" />
        </div>
      </div>
      <div className="border-b border-line bg-white">
        <div className={`${container} flex flex-wrap items-center gap-x-16 gap-y-10 pt-10 pb-14 sm:pt-16 sm:pb-20`}>
          <div className="min-w-0 flex-[1_1_460px] space-y-5">
            <Bone className="h-9 w-64 rounded-full" />
            <Bone className="h-14 w-full max-w-xl" />
            <Bone className="h-14 w-3/4 max-w-md" />
            <Bone className="h-5 w-full max-w-lg" />
          </div>
          <div className="w-full flex-[0_1_440px] space-y-4 rounded-3xl border border-line bg-white p-8 max-lg:order-first">
            <Bone className="h-8 w-40" />
            <Field />
            <Field />
            <Bone className="h-12 w-full rounded-full" />
          </div>
        </div>
      </div>
    </SkeletonStatus>
  )
}

// The white band at the top of a page, while the page loads.
export function PageHeaderSkeleton() {
  return (
    <div className="border-b border-line bg-white">
      <div className={`${container} space-y-2.5 pt-10 pb-9 sm:pt-14 sm:pb-12`}>
        <Bone className="h-4 w-32" />
        <Bone className="h-10 w-72 sm:h-14 sm:w-[26rem]" />
      </div>
    </div>
  )
}

export function PageSkeleton({ label, slow }: SkeletonProps) {
  return (
    <SkeletonStatus label={label} slow={slow}>
      <PageHeaderSkeleton />
      <div className={`${container} space-y-4 pt-8 pb-16 sm:pt-10 sm:pb-24`}>
        <CardRows count={3} />
      </div>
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
      <div className="grid gap-5 lg:grid-cols-[minmax(0,3fr)_minmax(0,2fr)]">
        <div className="space-y-3">
          {rows(6).map((index) => (
            <div key={index} className="space-y-2 rounded-[20px] border-2 border-white bg-white px-5 py-4.5">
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
      <div className="space-y-3 rounded-[22px] bg-mist p-6">
        <div className="flex flex-wrap gap-5">
          <Bone className="h-7 w-40" />
          <Bone className="h-7 w-24" />
        </div>
        <Bone className="h-4 w-2/3" />
      </div>
      {[3, 4].map((lines, card) => (
        <div key={card} className="space-y-3 rounded-3xl border border-line bg-white p-6">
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
    <SkeletonStatus label={label} className="max-w-2xl space-y-5 rounded-3xl border border-line bg-white p-7">
      <Field />
      <Field />
      <Field tall />
      <Bone className="h-11 w-32 rounded-full" />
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
    <SkeletonStatus label={label} className="flex flex-col lg:h-full">
      <div className="shrink-0 border-b border-line bg-white">
        <div className={`${container} space-y-4 pt-10 pb-9 sm:pt-14 sm:pb-12`}>
          <div className="flex flex-wrap items-end justify-between gap-4">
            <div className="min-w-0 space-y-2.5">
              <Bone className="h-4 w-36" />
              <Bone className="h-10 w-72 sm:h-14 sm:w-[28rem]" />
            </div>
            <div className="flex flex-wrap gap-3">
              <Bone className="h-11 w-36 rounded-full" />
              <Bone className="h-11 w-32 rounded-full" />
              <Bone className="h-11 w-36 rounded-full" />
            </div>
          </div>
          {slow && <p className="text-sm text-amber-700">{SLOW_SERVER_MESSAGE}</p>}
        </div>
      </div>
      <div className="grid min-h-0 flex-1 grid-cols-1 lg:grid-cols-[minmax(0,1fr)_460px] xl:grid-cols-[minmax(0,1fr)_520px]">
      <div className="h-[75vh] overflow-hidden bg-gray-100 p-6 lg:h-auto">
        <PageShape width="max-w-2xl" />
      </div>
      <div className="hidden border-l border-line bg-white lg:flex lg:flex-col">
        <div className="flex items-center justify-between border-b border-line px-5 py-4">
          <div className="flex items-center gap-3.5">
            <Bone className="size-11 rounded-xl" />
            <Bone className="h-6 w-28" />
          </div>
          <Bone className="size-10 rounded-full" />
        </div>
        <div className="flex-1 space-y-4 p-4">
          <Bone className="h-16 w-4/5 rounded-2xl" />
          <Bone className="ml-auto h-10 w-3/5 rounded-2xl" />
          <Bone className="h-24 w-4/5 rounded-2xl" />
        </div>
        <div className="border-t border-line p-4">
          <Bone className="h-20 w-full rounded-xl" />
        </div>
      </div>
      </div>
    </SkeletonStatus>
  )
}
