import { useState } from 'react'
import { ShieldCheck, AlertTriangle } from 'lucide-react'
import { validateSql } from '../api'

const SAMPLES = [
  { label: 'Safe query', sql: 'SELECT status, COUNT(*) FROM orders GROUP BY status' },
  { label: 'Delete attack', sql: 'DELETE FROM orders' },
  { label: 'Hidden table', sql: 'SELECT * FROM users' },
  { label: 'Stacked statements', sql: 'SELECT * FROM orders; DROP TABLE customers' },
  { label: 'Sleep attack', sql: 'SELECT pg_sleep(10)' },
]

export default function SqlChecker() {
  const [sql, setSql] = useState('')
  const [result, setResult] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const pick = (text) => {
    setSql(text)
    setResult(null)
    setError('')
  }

  const check = async () => {
    setLoading(true)
    setResult(null)
    setError('')
    try {
      setResult(await validateSql(sql))
    } catch (e) {
      setError(e.message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <section className="mt-12 rounded-2xl border border-slate-800 bg-slate-900/60 p-5">
      <h3 className="text-sm font-semibold">SQL Guard playground</h3>
      <p className="mt-1 text-xs text-slate-400">
        Paste any SQL and see if QueryGuard would let it run.
      </p>

      <div className="mt-3 flex flex-wrap gap-2">
        {SAMPLES.map((s) => (
          <button
            key={s.label}
            onClick={() => pick(s.sql)}
            className="rounded-full border border-slate-700 px-3 py-1 text-xs text-slate-300 transition hover:border-indigo-500/50 hover:text-white"
          >
            {s.label}
          </button>
        ))}
      </div>

      <textarea
        value={sql}
        onChange={(e) => setSql(e.target.value)}
        rows={4}
        placeholder="SELECT * FROM orders"
        className="mt-3 w-full rounded-xl border border-slate-800 bg-slate-950 p-3 font-mono text-xs outline-none focus:border-indigo-500/60"
      />

      <button
        onClick={check}
        disabled={!sql.trim() || loading}
        className="mt-3 rounded-xl bg-indigo-500 px-4 py-2 text-sm font-medium text-white transition hover:bg-indigo-400 disabled:cursor-not-allowed disabled:opacity-40"
      >
        {loading ? 'Checking...' : 'Check with guard'}
      </button>

      {error && (
        <p className="mt-4 rounded-xl bg-red-500/10 p-3 text-xs text-red-300">{error}</p>
      )}

      {result?.allowed && (
        <div className="mt-4 rounded-xl border border-emerald-500/30 bg-emerald-500/10 p-4">
          <div className="flex items-center gap-2 text-sm font-medium text-emerald-300">
            <ShieldCheck className="h-4 w-4" /> Allowed
          </div>
          <p className="mt-2 text-xs text-slate-400">This is the SQL that would run:</p>
          <pre className="mt-1 overflow-x-auto rounded-lg bg-slate-950 p-3 font-mono text-xs text-emerald-200">
            {result.sql}
          </pre>
        </div>
      )}

      {result && !result.allowed && (
        <div className="mt-4 rounded-xl border border-red-500/30 bg-red-500/10 p-4">
          <div className="flex items-center gap-2 text-sm font-medium text-red-300">
            <AlertTriangle className="h-4 w-4" /> Blocked
          </div>
          <p className="mt-2 text-xs text-red-200">{result.reason}</p>
        </div>
      )}
    </section>
  )
}