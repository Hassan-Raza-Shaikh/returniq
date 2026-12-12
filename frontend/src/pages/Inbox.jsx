import React, { useEffect, useState } from 'react'
import { Filter, Plus, Search } from 'lucide-react'
import { api } from '../services/api'
import { EligibilityBadge, formatDate, formatPKR, PriorityBadge, StatusBadge } from '../components/StatusBadge'

const STATUSES = [
  '', 'NEW', 'NEEDS_ORDER_MATCH', 'NEEDS_INFORMATION', 'UNDER_REVIEW',
  'AWAITING_APPROVAL', 'APPROVED', 'IN_RETURN_TRANSIT', 'ITEM_RECEIVED',
  'INSPECTION_REQUIRED', 'RESOLUTION_IN_PROGRESS', 'RESOLVED', 'REJECTED', 'CLOSED',
]

const CATEGORIES = [
  '', 'WRONG_ITEM_OR_VARIANT', 'DAMAGED_ITEM', 'SIZE_EXCHANGE_REQUEST',
  'PRODUCT_NOT_AS_DESCRIBED', 'MISSING_ITEM', 'DELIVERY_DELAY',
  'COD_REFUSAL_OR_CANCELLATION', 'RETURN_REQUEST', 'REFUND_STATUS', 'OTHER',
]

export default function Inbox({ onOpenCase, onNavigate }) {
  const [cases, setCases] = useState([])
  const [staff, setStaff] = useState([])
  const [filters, setFilters] = useState({ status: '', category: '', assignee: '', start_date: '', end_date: '' })
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const loadCases = async (activeFilters = filters) => {
    setLoading(true)
    setError('')
    try {
      const data = await api.listCases(activeFilters)
      setCases(data)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    api.listStaff().then(setStaff).catch(() => {})
    loadCases()
  }, [])

  const handleFilterChange = (key, val) => {
    const next = { ...filters, [key]: val }
    setFilters(next)
    loadCases(next)
  }

  return (
    <div className="space-y-5">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Complaint Inbox</h1>
          <p className="text-sm text-slate-500">All customer complaints scoped to your store, with masked contact info and order-match state.</p>
        </div>
        <button
          onClick={() => onNavigate('new')}
          className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-brand-600 text-white text-sm font-medium hover:bg-brand-700"
        >
          <Plus className="w-4 h-4" /> New Complaint Intake
        </button>
      </div>

      <div className="bg-white rounded-xl border border-slate-200 p-4 shadow-sm">
        <div className="flex items-center gap-2 text-xs font-semibold text-slate-500 uppercase mb-3">
          <Filter className="w-3.5 h-3.5" /> Filters
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3">
          <select
            value={filters.status}
            onChange={(e) => handleFilterChange('status', e.target.value)}
            className="px-3 py-2 text-sm border border-slate-300 rounded-lg bg-white"
          >
            <option value="">All Statuses</option>
            {STATUSES.filter(Boolean).map((s) => (
              <option key={s} value={s}>{s.replaceAll('_', ' ')}</option>
            ))}
          </select>
          <select
            value={filters.category}
            onChange={(e) => handleFilterChange('category', e.target.value)}
            className="px-3 py-2 text-sm border border-slate-300 rounded-lg bg-white"
          >
            <option value="">All Categories</option>
            {CATEGORIES.filter(Boolean).map((c) => (
              <option key={c} value={c}>{c.replaceAll('_', ' ')}</option>
            ))}
          </select>
          <select
            value={filters.assignee}
            onChange={(e) => handleFilterChange('assignee', e.target.value)}
            className="px-3 py-2 text-sm border border-slate-300 rounded-lg bg-white"
          >
            <option value="">All Assignees</option>
            {staff.map((u) => (
              <option key={u.id} value={u.id}>{u.name}</option>
            ))}
          </select>
          <input
            type="date"
            value={filters.start_date}
            onChange={(e) => handleFilterChange('start_date', e.target.value)}
            className="px-3 py-2 text-sm border border-slate-300 rounded-lg bg-white"
          />
          <input
            type="date"
            value={filters.end_date}
            onChange={(e) => handleFilterChange('end_date', e.target.value)}
            className="px-3 py-2 text-sm border border-slate-300 rounded-lg bg-white"
          />
        </div>
      </div>

      {error && <div className="rounded-lg bg-rose-50 border border-rose-200 p-3 text-sm text-rose-700">{error}</div>}

      <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-sm text-left">
            <thead className="bg-slate-50 text-xs text-slate-500 uppercase border-b border-slate-200">
              <tr>
                <th className="py-3 px-4">Case Ref</th>
                <th className="py-3 px-4">Customer / Masked Contact</th>
                <th className="py-3 px-4">Category &amp; Summary</th>
                <th className="py-3 px-4">Linked Order</th>
                <th className="py-3 px-4">Status / Policy</th>
                <th className="py-3 px-4">Assignee</th>
                <th className="py-3 px-4">Priority</th>
                <th className="py-3 px-4">Op. Cost</th>
                <th className="py-3 px-4">Received</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {loading ? (
                <tr><td colSpan={9} className="py-8 text-center text-slate-400">Loading cases...</td></tr>
              ) : cases.length === 0 ? (
                <tr><td colSpan={9} className="py-8 text-center text-slate-400">No cases match these filters.</td></tr>
              ) : (
                cases.map((c) => (
                  <tr
                    key={c.id}
                    onClick={() => onOpenCase(c.id)}
                    className="hover:bg-slate-50 cursor-pointer transition-colors"
                  >
                    <td className="py-3 px-4 font-semibold text-brand-700 whitespace-nowrap">{c.case_reference}</td>
                    <td className="py-3 px-4">
                      <div className="font-medium text-slate-800">{c.customer_name || 'Unidentified'}</div>
                      <div className="text-xs text-slate-500 font-mono">{c.masked_phone || 'N/A'}</div>
                    </td>
                    <td className="py-3 px-4 max-w-xs">
                      <div className="text-xs font-semibold text-slate-700">{c.category.replaceAll('_', ' ')}</div>
                      <div className="text-xs text-slate-500 truncate">{c.summary}</div>
                    </td>
                    <td className="py-3 px-4 font-mono text-xs whitespace-nowrap">
                      {c.order_number ? (
                        <span className="px-2 py-0.5 rounded bg-slate-100 text-slate-800">{c.order_number}</span>
                      ) : (
                        <span className="px-2 py-0.5 rounded bg-amber-50 text-amber-800 border border-amber-200">UNMATCHED</span>
                      )}
                    </td>
                    <td className="py-3 px-4 space-y-1">
                      <div><StatusBadge status={c.status} /></div>
                      <div><EligibilityBadge eligibility={c.eligibility} /></div>
                    </td>
                    <td className="py-3 px-4 text-xs text-slate-600">{c.assignee_name || 'Unassigned'}</td>
                    <td className="py-3 px-4"><PriorityBadge priority={c.priority} /></td>
                    <td className="py-3 px-4 text-xs font-medium text-slate-700 whitespace-nowrap">
                      {c.operational_cost !== null ? formatPKR(c.operational_cost) : <span className="text-slate-400">Not recorded</span>}
                    </td>
                    <td className="py-3 px-4 text-xs text-slate-500 whitespace-nowrap">{formatDate(c.created_at)}</td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  )
}
