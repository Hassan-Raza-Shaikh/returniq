import React, { useEffect, useState } from 'react'
import { AlertTriangle, CheckCircle2, Clock, Coins, FileWarning, FolderOpen, RefreshCw } from 'lucide-react'
import { api } from '../services/api'
import { EligibilityBadge, formatDate, formatPKR, PriorityBadge, StatusBadge } from '../components/StatusBadge'

export default function Dashboard({ onOpenCase, onNavigate }) {
  const [summary, setSummary] = useState(null)
  const [startDate, setStartDate] = useState('')
  const [endDate, setEndDate] = useState('')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const load = async () => {
    setLoading(true)
    setError('')
    try {
      const data = await api.analyticsSummary({ start_date: startDate, end_date: endDate })
      setSummary(data)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    load()
  }, [])

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Operations Dashboard</h1>
          <p className="text-sm text-slate-500">
            Live database metrics — AI interprets &amp; drafts; humans approve consequential decisions.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <input
            type="date"
            value={startDate}
            onChange={(e) => setStartDate(e.target.value)}
            className="px-2.5 py-1.5 text-sm border border-slate-300 rounded-lg bg-white"
            aria-label="Start date"
          />
          <span className="text-slate-400 text-sm">to</span>
          <input
            type="date"
            value={endDate}
            onChange={(e) => setEndDate(e.target.value)}
            className="px-2.5 py-1.5 text-sm border border-slate-300 rounded-lg bg-white"
            aria-label="End date"
          />
          <button
            onClick={load}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 text-sm font-medium rounded-lg bg-brand-600 text-white hover:bg-brand-700"
          >
            <RefreshCw className="w-4 h-4" /> Apply
          </button>
        </div>
      </div>

      {summary?.is_synthetic_demo && (
        <div className="rounded-lg border border-teal-200 bg-teal-50/70 px-4 py-2.5 text-xs text-teal-900 flex flex-wrap items-center justify-between gap-2">
          <span>
            <strong>Synthetic Demo Scope:</strong> {summary.date_range_label}. {summary.disclaimer}
          </span>
          <button
            onClick={() => onNavigate('new')}
            className="font-semibold text-brand-700 underline hover:text-brand-800"
          >
            + Log New Complaint
          </button>
        </div>
      )}

      {error && (
        <div className="rounded-lg border border-rose-200 bg-rose-50 p-3 text-sm text-rose-700">{error}</div>
      )}

      {loading && !summary ? (
        <div className="p-8 text-center text-slate-500 text-sm">Loading operations metrics...</div>
      ) : summary ? (
        <>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4">
            <KpiCard
              icon={<FolderOpen className="w-5 h-5 text-brand-600" />}
              label="Open Cases"
              value={summary.open_cases}
              sub={`${summary.total_cases_in_range} total in range`}
            />
            <KpiCard
              icon={<Clock className="w-5 h-5 text-purple-600" />}
              label="Awaiting Approval"
              value={summary.awaiting_approval_cases}
              sub="Human sign-off required"
            />
            <KpiCard
              icon={<FileWarning className="w-5 h-5 text-orange-600" />}
              label="Awaiting Customer Info"
              value={summary.awaiting_info_cases}
              sub="Missing order/details"
            />
            <KpiCard
              icon={<CheckCircle2 className="w-5 h-5 text-emerald-600" />}
              label="Resolved / Closed"
              value={summary.resolved_cases_in_range}
              sub={`${summary.return_request_rate_pct}% return-request rate (${summary.orders_with_return_request}/${summary.delivered_orders_in_cohort} delivered)`}
            />
            <KpiCard
              icon={<Coins className="w-5 h-5 text-amber-600" />}
              label="Operational Costs"
              value={formatPKR(summary.total_operational_cost)}
              sub="Reverse ship + handling + write-off"
            />
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
              <h2 className="text-base font-semibold text-slate-900 mb-3">Common Complaint Categories</h2>
              <div className="space-y-3">
                {summary.cases_by_category.map((item) => (
                  <div key={item.category} className="flex items-center justify-between text-sm border-b border-slate-100 pb-2 last:border-0">
                    <div>
                      <div className="font-medium text-slate-800">{item.category.replaceAll('_', ' ')}</div>
                      <div className="text-xs text-slate-500">Op. cost: {formatPKR(item.operational_cost)}</div>
                    </div>
                    <span className="px-2.5 py-0.5 rounded-full bg-slate-100 text-slate-800 font-semibold text-xs">
                      {item.count}
                    </span>
                  </div>
                ))}
                {summary.cases_by_category.length === 0 && (
                  <p className="text-sm text-slate-400">No cases in selected date range.</p>
                )}
              </div>
              <div className="mt-4 pt-3 border-t border-slate-100 text-xs text-slate-500">
                <p><strong>Formula:</strong> {summary.cost_formula}</p>
                <p className="mt-1">
                  Separate totals — Refunds: <strong>{formatPKR(summary.total_refund_amount)}</strong> | Replacement basis: <strong>{formatPKR(summary.total_replacement_cost)}</strong>
                </p>
              </div>
            </div>

            <div className="lg:col-span-2 bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
              <div className="flex items-center justify-between mb-3">
                <h2 className="text-base font-semibold text-slate-900">Recent Cases</h2>
                <button
                  onClick={() => onNavigate('inbox')}
                  className="text-xs font-medium text-brand-700 hover:underline"
                >
                  View Full Inbox &rarr;
                </button>
              </div>
              <div className="overflow-x-auto">
                <table className="w-full text-sm text-left">
                  <thead className="text-xs text-slate-500 uppercase border-b border-slate-200">
                    <tr>
                      <th className="py-2 pr-3">Case</th>
                      <th className="py-2 pr-3">Order</th>
                      <th className="py-2 pr-3">Category</th>
                      <th className="py-2 pr-3">Status</th>
                      <th className="py-2 pr-3">Policy</th>
                      <th className="py-2">Received</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {summary.recent_cases.map((c) => (
                      <tr
                        key={c.id}
                        onClick={() => onOpenCase(c.id)}
                        className="hover:bg-slate-50 cursor-pointer transition-colors"
                      >
                        <td className="py-2.5 pr-3">
                          <div className="font-semibold text-brand-700">{c.case_reference}</div>
                          <div className="text-xs text-slate-500">{c.customer_name || 'Unmatched'}</div>
                        </td>
                        <td className="py-2.5 pr-3 font-mono text-xs">
                          {c.order_number || <span className="text-amber-700">UNMATCHED</span>}
                        </td>
                        <td className="py-2.5 pr-3 text-xs">{c.category.replaceAll('_', ' ')}</td>
                        <td className="py-2.5 pr-3"><StatusBadge status={c.status} /></td>
                        <td className="py-2.5 pr-3"><EligibilityBadge eligibility={c.eligibility} /></td>
                        <td className="py-2.5 text-xs text-slate-500">{formatDate(c.created_at)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          </div>
        </>
      ) : null}
    </div>
  )
}

function KpiCard({ icon, label, value, sub }) {
  return (
    <div className="bg-white rounded-xl border border-slate-200 p-4 shadow-sm">
      <div className="flex items-center justify-between mb-2">
        <span className="text-xs font-medium text-slate-500 uppercase tracking-wide">{label}</span>
        {icon}
      </div>
      <div className="text-2xl font-bold text-slate-900">{value}</div>
      <div className="text-xs text-slate-500 mt-1">{sub}</div>
    </div>
  )
}
