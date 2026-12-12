import React from 'react'

const STATUS_STYLES = {
  NEW: 'bg-sky-50 text-sky-700 border-sky-200',
  NEEDS_ORDER_MATCH: 'bg-amber-50 text-amber-800 border-amber-200',
  NEEDS_INFORMATION: 'bg-orange-50 text-orange-800 border-orange-200',
  UNDER_REVIEW: 'bg-indigo-50 text-indigo-700 border-indigo-200',
  AWAITING_APPROVAL: 'bg-purple-50 text-purple-700 border-purple-200',
  APPROVED: 'bg-emerald-50 text-emerald-700 border-emerald-200',
  IN_RETURN_TRANSIT: 'bg-cyan-50 text-cyan-700 border-cyan-200',
  ITEM_RECEIVED: 'bg-teal-50 text-teal-700 border-teal-200',
  INSPECTION_REQUIRED: 'bg-amber-50 text-amber-800 border-amber-200',
  RESOLUTION_IN_PROGRESS: 'bg-blue-50 text-blue-700 border-blue-200',
  RESOLVED: 'bg-emerald-100 text-emerald-800 border-emerald-300',
  REJECTED: 'bg-rose-50 text-rose-700 border-rose-200',
  CLOSED: 'bg-slate-100 text-slate-700 border-slate-300',
}

const ELIGIBILITY_STYLES = {
  ELIGIBLE: 'bg-emerald-50 text-emerald-700 border-emerald-200',
  INELIGIBLE: 'bg-rose-50 text-rose-700 border-rose-200',
  NEEDS_REVIEW: 'bg-amber-50 text-amber-800 border-amber-200',
  INSUFFICIENT_INFORMATION: 'bg-orange-50 text-orange-800 border-orange-200',
}

const PRIORITY_STYLES = {
  LOW: 'bg-slate-100 text-slate-600 border-slate-200',
  NORMAL: 'bg-slate-50 text-slate-700 border-slate-200',
  HIGH: 'bg-amber-50 text-amber-700 border-amber-200',
  URGENT: 'bg-rose-50 text-rose-700 border-rose-200',
}

export function StatusBadge({ status }) {
  const cls = STATUS_STYLES[status] || 'bg-slate-100 text-slate-700 border-slate-200'
  return (
    <span className={`inline-flex items-center px-2 py-0.5 text-xs font-medium rounded-full border ${cls}`}>
      {status?.replaceAll('_', ' ')}
    </span>
  )
}

export function EligibilityBadge({ eligibility }) {
  if (!eligibility) return <span className="text-xs text-slate-400">Not evaluated</span>
  const cls = ELIGIBILITY_STYLES[eligibility] || 'bg-slate-100 text-slate-700 border-slate-200'
  return (
    <span className={`inline-flex items-center px-2 py-0.5 text-xs font-semibold rounded-full border ${cls}`}>
      {eligibility.replaceAll('_', ' ')}
    </span>
  )
}

export function PriorityBadge({ priority }) {
  const cls = PRIORITY_STYLES[priority] || PRIORITY_STYLES.NORMAL
  return (
    <span className={`inline-flex items-center px-2 py-0.5 text-xs font-medium rounded border ${cls}`}>
      {priority}
    </span>
  )
}

export function formatPKR(amount) {
  if (amount === null || amount === undefined) return 'Not recorded'
  const num = Number(amount)
  if (Number.isNaN(num)) return 'Not recorded'
  return `PKR ${num.toLocaleString('en-PK', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`
}

export function formatDate(iso) {
  if (!iso) return 'Unknown / Not recorded'
  try {
    return new Date(iso).toLocaleString('en-GB', {
      day: '2-digit',
      month: 'short',
      year: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
    })
  } catch {
    return iso
  }
}
