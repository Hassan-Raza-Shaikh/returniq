import React, { useEffect, useState } from 'react'
import { Shield, X } from 'lucide-react'
import { api } from '../services/api'

export default function PolicyModal({ currentUser, onClose }) {
  const [policies, setPolicies] = useState([])
  const [form, setForm] = useState(null)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')

  useEffect(() => {
    api.listPolicies().then((list) => {
      setPolicies(list)
      const active = list.find((p) => p.is_active) || list[0]
      if (active) setForm({ ...active.policy_json })
    }).catch((e) => setError(e.message))
  }, [])

  const handleSave = async (e) => {
    e.preventDefault()
    setSaving(true)
    setError('')
    setNotice('')
    try {
      const created = await api.createPolicy(form)
      setPolicies([created, ...policies.map((p) => ({ ...p, is_active: false }))])
      setNotice(`Saved new merchant policy version v${created.version}. Historical decisions retain their original version.`)
    } catch (err) {
      setError(err.message)
    } finally {
      setSaving(false)
    }
  }

  return (
    <div className="fixed inset-0 z-50 bg-slate-900/50 flex items-center justify-center p-4">
      <div className="bg-white rounded-2xl max-w-2xl w-full max-h-[90vh] overflow-y-auto shadow-xl border border-slate-200 p-6 space-y-4">
        <div className="flex items-center justify-between">
          <h2 className="text-lg font-bold text-slate-900 flex items-center gap-2">
            <Shield className="w-5 h-5 text-brand-600" /> Versioned Merchant Return Policy
          </h2>
          <button onClick={onClose} className="p-1 rounded hover:bg-slate-100"><X className="w-5 h-5" /></button>
        </div>

        {error && <div className="rounded-lg bg-rose-50 border border-rose-200 p-2.5 text-xs text-rose-700">{error}</div>}
        {notice && <div className="rounded-lg bg-emerald-50 border border-emerald-200 p-2.5 text-xs text-emerald-800">{notice}</div>}

        {form && (
          <form onSubmit={handleSave} className="space-y-3 text-xs">
            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block font-medium text-slate-700 mb-1">Return Window (Days)</label>
                <input
                  type="number"
                  min="0"
                  max="90"
                  disabled={currentUser.role !== 'admin'}
                  value={form.return_window_days}
                  onChange={(e) => setForm({ ...form, return_window_days: Number(e.target.value) })}
                  className="w-full px-3 py-1.5 border border-slate-300 rounded-lg"
                />
              </div>
              <div>
                <label className="block font-medium text-slate-700 mb-1">Exchange Window (Days)</label>
                <input
                  type="number"
                  min="0"
                  max="90"
                  disabled={currentUser.role !== 'admin'}
                  value={form.exchange_window_days}
                  onChange={(e) => setForm({ ...form, exchange_window_days: Number(e.target.value) })}
                  className="w-full px-3 py-1.5 border border-slate-300 rounded-lg"
                />
              </div>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5 pt-1">
              {[
                ['sale_clearance_eligible', 'Clearance / Sale Items Eligible'],
                ['damaged_item_requires_evidence', 'Damaged Item Requires Photo Evidence'],
                ['wrong_item_requires_fulfilment_verification', 'Wrong Item Requires Fulfilment Verification'],
                ['manual_inspection_required_for_damage', 'Manual Inspection Required for Damage'],
                ['shipping_charge_refundable_on_merchant_fault', 'Shipping Refundable on Merchant Fault'],
                ['used_or_opened_item_eligible', 'Used / Opened Items Eligible'],
              ].map(([key, label]) => (
                <label key={key} className="flex items-center gap-2 p-2 rounded border border-slate-200 bg-slate-50">
                  <input
                    type="checkbox"
                    disabled={currentUser.role !== 'admin'}
                    checked={Boolean(form[key])}
                    onChange={(e) => setForm({ ...form, [key]: e.target.checked })}
                  />
                  <span className="text-slate-700">{label}</span>
                </label>
              ))}
            </div>

            <div>
              <label className="block font-medium text-slate-700 mb-1">COD Refund Method</label>
              <input
                type="text"
                disabled={currentUser.role !== 'admin'}
                value={form.cod_refund_method}
                onChange={(e) => setForm({ ...form, cod_refund_method: e.target.value })}
                className="w-full px-3 py-1.5 border border-slate-300 rounded-lg"
              />
            </div>

            {currentUser.role === 'admin' ? (
              <button
                type="submit"
                disabled={saving}
                className="px-4 py-2 rounded-lg bg-brand-600 text-white font-semibold hover:bg-brand-700 disabled:opacity-50"
              >
                {saving ? 'Publishing...' : 'Publish New Policy Version'}
              </button>
            ) : (
              <div className="text-amber-700 bg-amber-50 border border-amber-200 rounded p-2">
                Read-only view: Only store owner/admin can publish new policy versions.
              </div>
            )}
          </form>
        )}

        <div className="border-t border-slate-200 pt-3">
          <div className="text-xs font-semibold text-slate-600 uppercase mb-2">Policy Version History</div>
          <div className="space-y-1.5">
            {policies.map((p) => (
              <div key={p.id} className="flex items-center justify-between text-xs p-2 rounded bg-slate-50 border border-slate-200">
                <span>
                  <strong>v{p.version}</strong> — Return: {p.policy_json.return_window_days}d · Exchange: {p.policy_json.exchange_window_days}d
                </span>
                {p.is_active && <span className="px-2 py-0.5 rounded bg-emerald-100 text-emerald-800 font-semibold">ACTIVE</span>}
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  )
}
