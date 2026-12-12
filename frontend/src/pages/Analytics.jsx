import React, { useEffect, useState } from 'react'
import { BarChart3, RefreshCw } from 'lucide-react'
import { api } from '../services/api'
import { formatPKR, StatusBadge } from '../components/StatusBadge'

export default function Analytics() {
  const [summary, setSummary] = useState(null)
  const [returnsData, setReturnsData] = useState(null)
  const [startDate, setStartDate] = useState('')
  const [endDate, setEndDate] = useState('')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const load = async () => {
    setLoading(true)
    setError('')
    try {
      const [s, r] = await Promise.all([
        api.analyticsSummary({ start_date: startDate, end_date: endDate }),
        api.analyticsReturns({ start_date: startDate, end_date: endDate }),
      ])
      setSummary(s)
      setReturnsData(r)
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
          <h1 className="text-2xl font-bold text-slate-900 flex items-center gap-2">
            <BarChart3 className="w-6 h-6 text-brand-600" /> Return &amp; Loss Analytics
          </h1>
          <p className="text-sm text-slate-500">
            Measured historical patterns from database records — explicit cohorts, denominators, and operational cost formulas.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <input
            type="date"
            value={startDate}
            onChange={(e) => setStartDate(e.target.value)}
            className="px-2.5 py-1.5 text-sm border border-slate-300 rounded-lg bg-white"
          />
          <input
            type="date"
            value={endDate}
            onChange={(e) => setEndDate(e.target.value)}
            className="px-2.5 py-1.5 text-sm border border-slate-300 rounded-lg bg-white"
          />
          <button
            onClick={load}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 text-sm font-medium rounded-lg bg-brand-600 text-white hover:bg-brand-700"
          >
            <RefreshCw className="w-4 h-4" /> Refresh
          </button>
        </div>
      </div>

      {error && <div className="rounded-lg bg-rose-50 border border-rose-200 p-3 text-sm text-rose-700">{error}</div>}

      {loading && !summary ? (
        <div className="p-8 text-center text-slate-500 text-sm">Computing analytics...</div>
      ) : summary && returnsData ? (
        <>
          <div className="rounded-lg border border-teal-200 bg-teal-50/70 px-4 py-3 text-xs text-teal-900 space-y-1">
            <div><strong>Illustrative Synthetic Demo Scope:</strong> {summary.date_range_label}</div>
            <div>{summary.disclaimer}</div>
          </div>

          {/* Key Metric Definitions */}
          <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
            <div className="bg-white rounded-xl border border-slate-200 p-4 shadow-sm">
              <div className="text-xs font-medium text-slate-500 uppercase">Return-Request Rate</div>
              <div className="text-2xl font-bold text-slate-900 mt-1">{summary.return_request_rate_pct}%</div>
              <div className="text-xs text-slate-600 mt-1">
                {summary.orders_with_return_request} orders with &ge;1 return/exchange case / {summary.delivered_orders_in_cohort} delivered orders
              </div>
              <div className="text-[11px] text-slate-400 mt-1">{summary.return_rate_formula}</div>
            </div>

            <div className="bg-white rounded-xl border border-slate-200 p-4 shadow-sm">
              <div className="text-xs font-medium text-slate-500 uppercase">Avg Complaint-to-Resolution</div>
              <div className="text-2xl font-bold text-slate-900 mt-1">
                {summary.avg_resolution_hours !== null ? `${summary.avg_resolution_hours} hrs` : 'No closed cases'}
              </div>
              <div className="text-xs text-slate-500 mt-1">Measured across resolved/rejected/closed timestamps</div>
            </div>

            <div className="bg-white rounded-xl border border-slate-200 p-4 shadow-sm">
              <div className="text-xs font-medium text-slate-500 uppercase">Manual Review Rate</div>
              <div className="text-2xl font-bold text-slate-900 mt-1">{summary.manual_review_percentage}%</div>
              <div className="text-xs text-slate-500 mt-1">Cases flagged NEEDS_REVIEW or INSUFFICIENT_INFORMATION</div>
            </div>

            <div className="bg-white rounded-xl border border-slate-200 p-4 shadow-sm">
              <div className="text-xs font-medium text-slate-500 uppercase">Operational Case Costs</div>
              <div className="text-2xl font-bold text-slate-900 mt-1">{formatPKR(summary.total_operational_cost)}</div>
              <div className="text-xs text-slate-600 mt-1">
                Separate: Refunds {formatPKR(summary.total_refund_amount)} · Replacements {formatPKR(summary.total_replacement_cost)}
              </div>
            </div>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {/* By Category */}
            <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
              <h2 className="text-base font-semibold text-slate-900 mb-3">Cases &amp; Operational Costs by Category</h2>
              <table className="w-full text-xs text-left">
                <thead className="text-slate-500 uppercase border-b border-slate-200">
                  <tr>
                    <th className="py-2">Issue Category</th>
                    <th className="py-2">Cases</th>
                    <th className="py-2 text-right">Recorded Operational Cost</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {returnsData.cases_by_category.map((c) => (
                    <tr key={c.category}>
                      <td className="py-2 font-medium text-slate-800">{c.category}</td>
                      <td className="py-2">{c.count}</td>
                      <td className="py-2 text-right font-mono">{formatPKR(c.operational_cost)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            {/* By Product & Variant */}
            <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
              <h2 className="text-base font-semibold text-slate-900 mb-3">Cases by Product &amp; Variant</h2>
              <table className="w-full text-xs text-left">
                <thead className="text-slate-500 uppercase border-b border-slate-200">
                  <tr>
                    <th className="py-2">Product</th>
                    <th className="py-2">Variant</th>
                    <th className="py-2 text-right">Cases</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {returnsData.by_product_variant.map((pv) => (
                    <tr key={pv.sku}>
                      <td className="py-2 font-medium text-slate-800">{pv.product_name}</td>
                      <td className="py-2 font-mono">{pv.size} / {pv.colour}</td>
                      <td className="py-2 text-right font-semibold">{pv.case_count}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            {/* By Order Channel */}
            <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
              <h2 className="text-sm font-semibold text-slate-900 mb-3">Cases by Order Channel</h2>
              <div className="space-y-2 text-xs">
                {returnsData.by_channel.map((ch) => (
                  <div key={ch.channel} className="flex justify-between border-b border-slate-100 pb-1.5">
                    <span>{ch.channel}</span>
                    <strong>{ch.count}</strong>
                  </div>
                ))}
              </div>
            </div>

            {/* By Courier */}
            <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
              <h2 className="text-sm font-semibold text-slate-900 mb-3">Cases by Courier (Where Recorded)</h2>
              <div className="space-y-2 text-xs">
                {returnsData.by_courier.map((cr) => (
                  <div key={cr.courier} className="flex justify-between border-b border-slate-100 pb-1.5">
                    <span>{cr.courier}</span>
                    <strong>{cr.count}</strong>
                  </div>
                ))}
                {returnsData.by_courier.length === 0 && (
                  <p className="text-slate-400">No courier records attached.</p>
                )}
              </div>
            </div>

            {/* Outcome Distribution & Repeat Patterns */}
            <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm space-y-4">
              <div>
                <h2 className="text-sm font-semibold text-slate-900 mb-2">Outcome Distribution</h2>
                <div className="space-y-1.5 text-xs">
                  {returnsData.outcome_distribution.map((o) => (
                    <div key={o.status} className="flex justify-between items-center">
                      <StatusBadge status={o.status} />
                      <strong>{o.count}</strong>
                    </div>
                  ))}
                </div>
              </div>
              <div className="pt-3 border-t border-slate-100">
                <h3 className="text-xs font-semibold text-slate-700 mb-1">Repeat Complaint Customers (&ge;2 cases)</h3>
                {returnsData.repeat_complaint_customers.length > 0 ? (
                  returnsData.repeat_complaint_customers.map((rc, i) => (
                    <div key={i} className="text-xs flex justify-between text-slate-600">
                      <span>{rc.customer_name} ({rc.masked_phone})</span>
                      <strong>{rc.case_count} cases</strong>
                    </div>
                  ))
                ) : (
                  <p className="text-xs text-slate-400">No repeat patterns in current cohort.</p>
                )}
              </div>
            </div>
          </div>
        </>
      ) : null}
    </div>
  )
}
