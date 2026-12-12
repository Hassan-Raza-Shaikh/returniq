import React, { useEffect, useState } from 'react'
import {
  AlertTriangle,
  ArrowLeft,
  CheckCircle2,
  ClipboardCheck,
  Coins,
  FileText,
  Paperclip,
  Scale,
  Search,
  Send,
  ShieldCheck,
  XCircle,
} from 'lucide-react'
import { api, getToken } from '../services/api'
import { EligibilityBadge, formatDate, formatPKR, PriorityBadge, StatusBadge } from '../components/StatusBadge'

const COST_TYPE_OPTIONS = [
  { value: 'reverse_shipping', label: 'Reverse Shipping (Operational)' },
  { value: 'repackaging_handling', label: 'Repackaging / Handling (Operational)' },
  { value: 'damage_write_off', label: 'Restocking / Damage Write-off (Operational)' },
  { value: 'other_cost', label: 'Other Documented Cost (Operational)' },
  { value: 'forward_shipping', label: 'Forward Shipping (Reference)' },
  { value: 'cod_fee', label: 'COD Handling Fee (Reference)' },
  { value: 'refund_amount', label: 'Refund Amount (Admin only — Separate)' },
  { value: 'replacement_cost', label: 'Replacement Item Cost (Separate)' },
]

export default function CaseDetail({ caseId, currentUser, onBack }) {
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')

  // Order match search
  const [orderSearch, setOrderSearch] = useState('')
  const [candidates, setCandidates] = useState([])

  // Approval edit form
  const [approvedAction, setApprovedAction] = useState('')
  const [approvedResponse, setApprovedResponse] = useState('')
  const [approvalReason, setApprovalReason] = useState('')

  // Status transition form
  const [nextStatus, setNextStatus] = useState('')
  const [statusReason, setStatusReason] = useState('')

  // Cost form
  const [costType, setCostType] = useState('reverse_shipping')
  const [costAmount, setCostAmount] = useState('')
  const [costNote, setCostNote] = useState('')

  // Evidence upload
  const [evidenceNote, setEvidenceNote] = useState('')

  const load = async () => {
    setLoading(true)
    setError('')
    try {
      const res = await api.getCase(caseId)
      setData(res)
      const latestRes = res.resolutions?.[res.resolutions.length - 1]
      if (latestRes) {
        setApprovedAction(latestRes.approved_action || latestRes.proposed_action || '')
        setApprovedResponse(latestRes.approved_response || latestRes.draft_response || '')
      } else if (res.policy_result_json?.next_action) {
        setApprovedAction(res.policy_result_json.next_action)
      }
      setNextStatus(res.allowed_next_statuses?.[0] || '')
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    load()
  }, [caseId])

  const runAction = async (fn, successMsg) => {
    setBusy(true)
    setError('')
    setNotice('')
    try {
      const updated = await fn()
      setData(updated)
      const latestRes = updated.resolutions?.[updated.resolutions.length - 1]
      if (latestRes) {
        setApprovedAction(latestRes.approved_action || latestRes.proposed_action || '')
        setApprovedResponse(latestRes.approved_response || latestRes.draft_response || '')
      }
      setNextStatus(updated.allowed_next_statuses?.[0] || '')
      if (successMsg) setNotice(successMsg)
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  const handleOrderSearch = async (e) => {
    e.preventDefault()
    if (!orderSearch.trim()) return
    try {
      const res = await api.searchOrders({ q: orderSearch.trim() })
      setCandidates(res.candidates || [])
    } catch (err) {
      setError(err.message)
    }
  }

  const handleUploadEvidence = async (e) => {
    const file = e.target.files?.[0]
    if (!file) return
    await runAction(
      () => api.uploadEvidence(caseId, file, evidenceNote || 'Uploaded for manual staff inspection'),
      'Evidence uploaded to private storage for staff inspection.'
    )
    setEvidenceNote('')
  }

  const downloadEvidence = async (ef) => {
    try {
      const res = await fetch(ef.download_url, {
        headers: { Authorization: `Bearer ${getToken()}` },
      })
      if (!res.ok) throw new Error('Download failed')
      const blob = await res.blob()
      const url = URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = ef.original_filename
      a.click()
      URL.revokeObjectURL(url)
    } catch (err) {
      setError(err.message)
    }
  }

  if (loading && !data) {
    return <div className="p-8 text-center text-slate-500 text-sm">Loading case workspace...</div>
  }
  if (!data) {
    return (
      <div className="p-6 bg-white rounded-xl border border-slate-200">
        <button onClick={onBack} className="text-sm text-brand-700 hover:underline mb-3 inline-flex items-center gap-1">
          <ArrowLeft className="w-4 h-4" /> Back to Inbox
        </button>
        <div className="text-rose-600 text-sm">{error || 'Case not found.'}</div>
      </div>
    )
  }

  const policy = data.policy_result_json

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <button onClick={onBack} className="text-xs font-medium text-brand-700 hover:underline inline-flex items-center gap-1 mb-1">
            <ArrowLeft className="w-3.5 h-3.5" /> Back to Inbox
          </button>
          <div className="flex flex-wrap items-center gap-2.5">
            <h1 className="text-2xl font-bold text-slate-900">{data.case_reference}</h1>
            <StatusBadge status={data.status} />
            <PriorityBadge priority={data.priority} />
            {policy && <EligibilityBadge eligibility={policy.eligibility} />}
          </div>
          <p className="text-sm text-slate-600 mt-1">{data.summary}</p>
        </div>
        <div className="text-xs text-slate-500 text-right">
          <div>Category: <strong className="text-slate-800">{data.category}</strong></div>
          <div>Assignee: <strong className="text-slate-800">{data.assignee_name || 'Unassigned'}</strong></div>
          <div>Created: {formatDate(data.created_at)}</div>
        </div>
      </div>

      {data.duplicate_warning && (
        <div className="flex items-center gap-2 rounded-lg bg-amber-50 border border-amber-200 p-3 text-xs text-amber-900">
          <AlertTriangle className="w-4 h-4 shrink-0" /> {data.duplicate_warning}
        </div>
      )}
      {error && <div className="rounded-lg bg-rose-50 border border-rose-200 p-3 text-sm text-rose-700">{error}</div>}
      {notice && <div className="rounded-lg bg-emerald-50 border border-emerald-200 p-3 text-sm text-emerald-800">{notice}</div>}

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Left/Center 2 Columns */}
        <div className="lg:col-span-2 space-y-6">
          {/* Verified Order & Fulfilment Facts */}
          <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm space-y-4">
            <div className="flex items-center justify-between">
              <h2 className="text-base font-semibold text-slate-900 flex items-center gap-2">
                <ClipboardCheck className="w-4 h-4 text-brand-600" /> Verified Order &amp; Fulfilment Facts
              </h2>
              {data.order && (
                <span className="font-mono text-xs px-2.5 py-1 rounded bg-slate-100 text-slate-800">
                  {data.order.order_number} · {data.order.status} · {data.order.payment_method}
                </span>
              )}
            </div>

            {data.order ? (
              <div className="space-y-4">
                <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs bg-slate-50 rounded-lg p-3 border border-slate-100">
                  <div>
                    <div className="text-slate-500">Customer</div>
                    <div className="font-semibold text-slate-800">{data.order.customer_name}</div>
                    <div className="font-mono text-slate-500">{data.order.masked_phone}</div>
                  </div>
                  <div>
                    <div className="text-slate-500">Channel / Courier</div>
                    <div className="font-semibold text-slate-800">{data.order.channel} / {data.order.courier || 'Not recorded'}</div>
                  </div>
                  <div>
                    <div className="text-slate-500">Placed At</div>
                    <div className="font-medium text-slate-800">{formatDate(data.order.placed_at)}</div>
                  </div>
                  <div>
                    <div className="text-slate-500">Delivered At</div>
                    <div className={`font-medium ${data.order.delivered_at ? 'text-slate-800' : 'text-amber-700'}`}>
                      {data.order.delivered_at ? formatDate(data.order.delivered_at) : 'Missing / Not delivered'}
                    </div>
                  </div>
                </div>

                <div>
                  <div className="text-xs font-semibold text-slate-600 uppercase mb-2">Order Line Items</div>
                  <div className="overflow-x-auto">
                    <table className="w-full text-xs text-left border border-slate-200 rounded-lg overflow-hidden">
                      <thead className="bg-slate-50 text-slate-500 uppercase">
                        <tr>
                          <th className="py-2 px-3">Product</th>
                          <th className="py-2 px-3">Ordered Variant</th>
                          <th className="py-2 px-3">Qty / Fulfilled</th>
                          <th className="py-2 px-3">Unit Price</th>
                          <th className="py-2 px-3">Stock</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-slate-100">
                        {data.order.items.map((item) => (
                          <tr key={item.id}>
                            <td className="py-2 px-3 font-medium text-slate-800">
                              {item.product_name}
                              {item.is_clearance && (
                                <span className="ml-1.5 px-1.5 py-0.5 text-[10px] rounded bg-amber-100 text-amber-800">CLEARANCE</span>
                              )}
                            </td>
                            <td className="py-2 px-3 font-mono">{item.size} / {item.colour} ({item.variant_sku})</td>
                            <td className="py-2 px-3">{item.quantity} ordered / {item.fulfilled_quantity} fulfilled</td>
                            <td className="py-2 px-3">{formatPKR(item.unit_price)}</td>
                            <td className="py-2 px-3">{item.stock_qty} units</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>

                <div>
                  <div className="text-xs font-semibold text-slate-600 uppercase mb-1.5">Packing &amp; Fulfilment Events</div>
                  {data.order.fulfilment_events.length > 0 ? (
                    <div className="space-y-1.5">
                      {data.order.fulfilment_events.map((ev) => (
                        <div key={ev.id} className="text-xs bg-slate-50 border border-slate-200 rounded p-2 flex flex-wrap justify-between gap-2">
                          <span>
                            <strong>{ev.event_type}</strong> — Recorded variant:{' '}
                            <span className="font-mono font-semibold">{ev.recorded_size}/{ev.recorded_colour} ({ev.recorded_sku})</span>
                          </span>
                          <span className="text-slate-500">{ev.notes}</span>
                        </div>
                      ))}
                    </div>
                  ) : (
                    <div className="text-xs rounded-lg bg-amber-50 border border-amber-200 p-2.5 text-amber-800">
                      No fulfilment/packing variant recorded for this order. Policy engine will flag <strong>FULFILMENT_DETAILS_MISSING</strong> rather than guessing warehouse error.
                    </div>
                  )}
                </div>
              </div>
            ) : (
              <div className="space-y-3">
                <div className="rounded-lg bg-amber-50 border border-amber-200 p-3 text-xs text-amber-900">
                  No verified order linked yet. Search by order number or phone and explicitly confirm match.
                </div>
                <form onSubmit={handleOrderSearch} className="flex gap-2">
                  <input
                    type="text"
                    value={orderSearch}
                    onChange={(e) => setOrderSearch(e.target.value)}
                    placeholder="Order number (e.g. ZAY-1001) or phone"
                    className="flex-1 px-3 py-2 text-sm border border-slate-300 rounded-lg"
                  />
                  <button type="submit" className="px-3 py-2 text-sm rounded-lg border border-slate-300 bg-slate-50 hover:bg-slate-100 inline-flex items-center gap-1">
                    <Search className="w-4 h-4" /> Find Order
                  </button>
                </form>
                {candidates.map((cand) => (
                  <div key={cand.order_id} className="flex items-center justify-between p-3 border border-slate-200 rounded-lg text-xs">
                    <div>
                      <div className="font-mono font-bold text-slate-900">{cand.order_number} ({cand.status})</div>
                      <div className="text-slate-600">{cand.customer_name} ({cand.masked_phone}) · {cand.product_summary}</div>
                    </div>
                    <button
                      type="button"
                      disabled={busy}
                      onClick={() => runAction(() => api.matchOrder(caseId, { order_id: cand.order_id, confirm: true }), `Order ${cand.order_number} matched.`)}
                      className="px-3 py-1.5 rounded bg-brand-600 text-white font-medium hover:bg-brand-700"
                    >
                      Confirm Match
                    </button>
                  </div>
                ))}
              </div>
            )}
          </div>

          {/* Deterministic Policy Engine */}
          <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h2 className="text-base font-semibold text-slate-900 flex items-center gap-2">
                <Scale className="w-4 h-4 text-brand-600" /> Deterministic Policy Evaluation
              </h2>
              <button
                type="button"
                disabled={busy}
                onClick={() => runAction(() => api.evaluatePolicy(caseId), 'Deterministic policy rules evaluated.')}
                className="px-3 py-1.5 text-xs font-semibold rounded-lg bg-slate-900 text-white hover:bg-slate-800 disabled:opacity-50"
              >
                Run Policy Engine
              </button>
            </div>

            {policy ? (
              <div className="space-y-3">
                <div className="flex flex-wrap items-center gap-3 text-xs bg-slate-50 p-3 rounded-lg border border-slate-200">
                  <div>Eligibility: <EligibilityBadge eligibility={policy.eligibility} /></div>
                  <div>Policy Version: <strong>v{policy.policy_version ?? 'None'}</strong></div>
                  <div>Recommended Next Action: <strong className="font-mono text-slate-800">{policy.next_action}</strong></div>
                </div>
                <div className="space-y-2">
                  {policy.rules_checked?.map((r, idx) => (
                    <div key={idx} className="flex items-start justify-between gap-3 p-2.5 rounded-lg border border-slate-200 text-xs">
                      <div>
                        <div className="font-mono font-semibold text-slate-800">{r.rule}</div>
                        <div className="text-slate-600 mt-0.5">{r.evidence}</div>
                      </div>
                      <span
                        className={`px-2 py-0.5 rounded font-bold shrink-0 ${
                          r.result === 'PASS'
                            ? 'bg-emerald-50 text-emerald-700 border border-emerald-200'
                            : r.result === 'FAIL'
                            ? 'bg-rose-50 text-rose-700 border border-rose-200'
                            : 'bg-amber-50 text-amber-800 border border-amber-200'
                        }`}
                      >
                        {r.result}
                      </span>
                    </div>
                  ))}
                </div>
                <div className="text-[11px] text-slate-500">
                  Note: <code>NEEDS_REVIEW</code> and <code>INSUFFICIENT_INFORMATION</code> are never treated as approval.
                </div>
              </div>
            ) : (
              <p className="text-xs text-slate-500">Policy has not been evaluated yet. Click "Run Policy Engine" to compute deterministic rule evidence.</p>
            )}
          </div>

          {/* Proposed Resolution & Human Approval */}
          <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h2 className="text-base font-semibold text-slate-900 flex items-center gap-2">
                <ShieldCheck className="w-4 h-4 text-brand-600" /> Resolution Proposal &amp; Human Approval
              </h2>
              <button
                type="button"
                disabled={busy}
                onClick={() => runAction(() => api.proposeResolution(caseId, {}), 'Proposed action and response draft generated.')}
                className="px-3 py-1.5 text-xs font-semibold rounded-lg bg-brand-600 text-white hover:bg-brand-700 disabled:opacity-50"
              >
                Generate Proposal &amp; Draft
              </button>
            </div>

            {data.resolutions?.length > 0 && (
              <div className="space-y-2">
                {data.resolutions.map((r) => (
                  <div key={r.id} className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-xs space-y-1">
                    <div className="flex items-center justify-between">
                      <span className="font-mono font-semibold text-slate-900">{r.approved_action || r.proposed_action}</span>
                      <span className="px-2 py-0.5 rounded bg-white border border-slate-200 font-semibold">{r.decision}</span>
                    </div>
                    <p className="text-slate-700">{r.approved_response || r.draft_response}</p>
                    <div className="text-[11px] text-slate-500">
                      Proposed by: {r.proposed_by_name || 'Staff'} {r.approved_by_name ? `· Decided by: ${r.approved_by_name} (${formatDate(r.approved_at)})` : ''}
                    </div>
                  </div>
                ))}
              </div>
            )}

            <div className="border-t border-slate-100 pt-4 space-y-3">
              <div className="text-xs font-semibold text-slate-700">Human Decision Controls (Required before consequential action)</div>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs text-slate-500 mb-1">Approved Action Code</label>
                  <input
                    type="text"
                    value={approvedAction}
                    onChange={(e) => setApprovedAction(e.target.value)}
                    placeholder="e.g. APPROVE_EXCHANGE_AFTER_PACK_CHECK"
                    className="w-full px-3 py-1.5 text-xs font-mono border border-slate-300 rounded-lg"
                  />
                </div>
                <div>
                  <label className="block text-xs text-slate-500 mb-1">Decision Reason (Audit Log)</label>
                  <input
                    type="text"
                    value={approvalReason}
                    onChange={(e) => setApprovalReason(e.target.value)}
                    placeholder="Optional: why approved, edited, or rejected"
                    className="w-full px-3 py-1.5 text-xs border border-slate-300 rounded-lg"
                  />
                </div>
              </div>
              <div>
                <label className="block text-xs text-slate-500 mb-1">Editable Customer Response Draft</label>
                <textarea
                  rows={3}
                  value={approvedResponse}
                  onChange={(e) => setApprovedResponse(e.target.value)}
                  placeholder="Edit customer-friendly response before approving..."
                  className="w-full px-3 py-2 text-xs border border-slate-300 rounded-lg"
                />
              </div>
              {currentUser?.role !== 'admin' && (
                <div className="text-[11px] text-amber-700">
                  Role note: As <strong>staff</strong>, you can approve exchanges, tracking updates, or info requests. Financial <code>REFUND</code> approvals require an <strong>admin</strong> account.
                </div>
              )}
              <div className="flex flex-wrap gap-2">
                <button
                  type="button"
                  disabled={busy || !approvedAction || !approvedResponse}
                  onClick={() =>
                    runAction(
                      () =>
                        api.approveResolution(caseId, {
                          decision: 'EDITED_AND_APPROVED',
                          approved_action: approvedAction,
                          approved_response: approvedResponse,
                          reason: approvalReason.trim() || 'Approved after review',
                        }),
                      'Resolution approved and logged.'
                    )
                  }
                  className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-emerald-600 text-white text-xs font-semibold hover:bg-emerald-700 disabled:opacity-40"
                >
                  <CheckCircle2 className="w-3.5 h-3.5" /> Approve / Edit &amp; Approve
                </button>
                <button
                  type="button"
                  disabled={busy || !approvedResponse}
                  onClick={() =>
                    runAction(
                      () =>
                        api.requestInformation(caseId, {
                          missing_fields: ['order_or_packing_or_photo'],
                          message_draft: approvedResponse,
                          reason: approvalReason || 'Requested additional customer verification',
                        }),
                      'Information request recorded.'
                    )
                  }
                  className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-amber-500 text-white text-xs font-semibold hover:bg-amber-600 disabled:opacity-40"
                >
                  <Send className="w-3.5 h-3.5" /> Request Info
                </button>
                <button
                  type="button"
                  disabled={busy || !approvedAction || !approvedResponse}
                  onClick={() =>
                    runAction(
                      () =>
                        api.approveResolution(caseId, {
                          decision: 'REJECTED',
                          approved_action: approvedAction,
                          approved_response: approvedResponse,
                          reason: approvalReason.trim() || 'Rejected after review',
                        }),
                      'Request rejected with audit reason.'
                    )
                  }
                  className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-rose-600 text-white text-xs font-semibold hover:bg-rose-700 disabled:opacity-40"
                >
                  <XCircle className="w-3.5 h-3.5" /> Reject
                </button>
              </div>
            </div>
          </div>

          {/* Messages & Evidence */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm space-y-3">
              <h2 className="text-sm font-semibold text-slate-900 flex items-center gap-2">
                <FileText className="w-4 h-4 text-brand-600" /> Complaint &amp; Message History
              </h2>
              <div className="space-y-2.5 max-h-64 overflow-y-auto">
                {data.messages.map((m) => (
                  <div
                    key={m.id}
                    className={`p-3 rounded-lg text-xs border ${
                      m.direction === 'INBOUND'
                        ? 'bg-slate-50 border-slate-200'
                        : 'bg-brand-50/60 border-brand-200'
                    }`}
                  >
                    <div className="flex justify-between text-[11px] text-slate-500 mb-1">
                      <strong>{m.direction} · {m.channel} ({m.language})</strong>
                      <span>{formatDate(m.created_at)}</span>
                    </div>
                    <p className="text-slate-800 whitespace-pre-wrap">{m.message_text}</p>
                  </div>
                ))}
              </div>
            </div>

            <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm space-y-3">
              <h2 className="text-sm font-semibold text-slate-900 flex items-center gap-2">
                <Paperclip className="w-4 h-4 text-brand-600" /> Evidence Attachments (Private)
              </h2>
              <div className="space-y-2">
                {data.evidence_files.map((ef) => (
                  <div key={ef.id} className="flex items-center justify-between p-2 rounded border border-slate-200 text-xs">
                    <div>
                      <div className="font-medium text-slate-800">{ef.original_filename}</div>
                      <div className="text-[11px] text-slate-500">{ef.non_authoritative_notes}</div>
                    </div>
                    <button
                      type="button"
                      onClick={() => downloadEvidence(ef)}
                      className="text-brand-700 font-semibold hover:underline"
                    >
                      View
                    </button>
                  </div>
                ))}
                {data.evidence_files.length === 0 && (
                  <p className="text-xs text-slate-400">No evidence files uploaded yet.</p>
                )}
              </div>
              <div className="pt-2 border-t border-slate-100 space-y-2">
                <input
                  type="text"
                  value={evidenceNote}
                  onChange={(e) => setEvidenceNote(e.target.value)}
                  placeholder="Optional observation note (non-authoritative)"
                  className="w-full px-2.5 py-1.5 text-xs border border-slate-300 rounded-lg"
                />
                <label className="block">
                  <span className="sr-only">Upload evidence</span>
                  <input
                    type="file"
                    accept="image/png,image/jpeg,image/webp,audio/*"
                    onChange={handleUploadEvidence}
                    className="block w-full text-xs text-slate-500 file:mr-2 file:py-1 file:px-3 file:rounded-lg file:border-0 file:text-xs file:font-semibold file:bg-slate-100 file:text-slate-700 hover:file:bg-slate-200"
                  />
                </label>
              </div>
            </div>
          </div>
        </div>

        {/* Right Column: Costs, Workflow Status & Audit Timeline */}
        <div className="space-y-6">
          {/* Cost Entries */}
          <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm space-y-4">
            <h2 className="text-base font-semibold text-slate-900 flex items-center gap-2">
              <Coins className="w-4 h-4 text-amber-600" /> Cost &amp; Loss Tracking
            </h2>

            <div className="rounded-lg bg-slate-50 border border-slate-200 p-3 space-y-1.5 text-xs">
              <div className="flex justify-between">
                <span className="text-slate-600 font-medium">Recorded Operational Cost:</span>
                <strong className="text-slate-900">{formatPKR(data.cost_summary.operational_case_cost)}</strong>
              </div>
              <div className="text-[11px] text-slate-500">{data.cost_summary.formula}</div>
              <div className="pt-2 border-t border-slate-200 space-y-1">
                <div className="flex justify-between">
                  <span>Reverse Shipping:</span>
                  <span>{formatPKR(data.cost_summary.reverse_shipping)}</span>
                </div>
                <div className="flex justify-between">
                  <span>Repackaging / Handling:</span>
                  <span>{formatPKR(data.cost_summary.repackaging_handling)}</span>
                </div>
                <div className="flex justify-between">
                  <span>Damage Write-off:</span>
                  <span>{formatPKR(data.cost_summary.damage_write_off)}</span>
                </div>
                <div className="flex justify-between">
                  <span>Other Operational Cost:</span>
                  <span>{formatPKR(data.cost_summary.other_cost)}</span>
                </div>
                <div className="flex justify-between pt-1 border-t border-slate-200 text-slate-700">
                  <span>Refund Amount (Separate):</span>
                  <span className="font-semibold">{formatPKR(data.cost_summary.refund_amount)}</span>
                </div>
                <div className="flex justify-between text-slate-700">
                  <span>Replacement Basis (Separate):</span>
                  <span className="font-semibold">{formatPKR(data.cost_summary.replacement_cost)}</span>
                </div>
              </div>
            </div>

            <form
              onSubmit={(e) => {
                e.preventDefault()
                if (!costAmount) return
                runAction(
                  () =>
                    api.addCost(caseId, {
                      cost_type: costType,
                      amount: costAmount,
                      currency: 'PKR',
                      note: costNote || null,
                    }),
                  'Cost entry recorded.'
                ).then(() => {
                  setCostAmount('')
                  setCostNote('')
                })
              }}
              className="space-y-2.5 pt-2 border-t border-slate-100"
            >
              <div className="text-xs font-semibold text-slate-700">Add Cost Entry</div>
              <select
                value={costType}
                onChange={(e) => setCostType(e.target.value)}
                className="w-full px-2.5 py-1.5 text-xs border border-slate-300 rounded-lg bg-white"
              >
                {COST_TYPE_OPTIONS.map((o) => (
                  <option key={o.value} value={o.value}>{o.label}</option>
                ))}
              </select>
              <div className="flex gap-2">
                <input
                  type="number"
                  step="0.01"
                  min="0"
                  value={costAmount}
                  onChange={(e) => setCostAmount(e.target.value)}
                  placeholder="Amount (PKR)"
                  className="w-1/2 px-2.5 py-1.5 text-xs border border-slate-300 rounded-lg"
                />
                <input
                  type="text"
                  value={costNote}
                  onChange={(e) => setCostNote(e.target.value)}
                  placeholder="Courier / note"
                  className="w-1/2 px-2.5 py-1.5 text-xs border border-slate-300 rounded-lg"
                />
              </div>
              <button
                type="submit"
                disabled={busy || !costAmount}
                className="w-full py-1.5 rounded-lg bg-slate-900 text-white text-xs font-semibold hover:bg-slate-800 disabled:opacity-40"
              >
                Record Cost
              </button>
            </form>
          </div>

          {/* Validated Status Transition */}
          <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm space-y-3">
            <h2 className="text-sm font-semibold text-slate-900">Operational Status Transition</h2>
            {data.allowed_next_statuses?.length > 0 ? (
              <form
                onSubmit={(e) => {
                  e.preventDefault()
                  if (!nextStatus || !statusReason) return
                  runAction(
                    () => api.transitionStatus(caseId, { new_status: nextStatus, reason: statusReason }),
                    `Status updated to ${nextStatus}.`
                  ).then(() => setStatusReason(''))
                }}
                className="space-y-2.5"
              >
                <select
                  value={nextStatus}
                  onChange={(e) => setNextStatus(e.target.value)}
                  className="w-full px-2.5 py-1.5 text-xs border border-slate-300 rounded-lg bg-white"
                >
                  {data.allowed_next_statuses.map((st) => (
                    <option key={st} value={st}>{st}</option>
                  ))}
                </select>
                <input
                  type="text"
                  value={statusReason}
                  onChange={(e) => setStatusReason(e.target.value)}
                  placeholder="Transition reason (required for audit log)"
                  className="w-full px-2.5 py-1.5 text-xs border border-slate-300 rounded-lg"
                />
                <button
                  type="submit"
                  disabled={busy || !nextStatus || !statusReason}
                  className="w-full py-1.5 rounded-lg border border-slate-300 bg-slate-50 hover:bg-slate-100 text-xs font-semibold text-slate-800 disabled:opacity-40"
                >
                  Update Status
                </button>
              </form>
            ) : (
              <p className="text-xs text-slate-500">Case is in terminal status ({data.status}).</p>
            )}
          </div>

          {/* Audit Timeline */}
          <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm space-y-3">
            <h2 className="text-sm font-semibold text-slate-900">Immutable Audit Timeline</h2>
            <div className="space-y-3 max-h-80 overflow-y-auto pr-1">
              {[...data.events].reverse().map((ev) => (
                <div key={ev.id} className="relative pl-4 border-l-2 border-slate-200 text-xs">
                  <div className="w-2 h-2 rounded-full bg-brand-600 absolute -left-[5px] top-1.5" />
                  <div className="font-semibold text-slate-800">{ev.event_type}</div>
                  {(ev.old_value || ev.new_value) && (
                    <div className="font-mono text-[11px] text-slate-600">
                      {ev.old_value ? `${ev.old_value} → ` : ''}{ev.new_value}
                    </div>
                  )}
                  {ev.reason && <div className="text-slate-600 mt-0.5">{ev.reason}</div>}
                  <div className="text-[11px] text-slate-400 mt-0.5">
                    {ev.actor_name || 'System'} · {formatDate(ev.created_at)}
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
