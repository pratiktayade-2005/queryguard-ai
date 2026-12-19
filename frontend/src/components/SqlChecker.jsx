
import { useState } from 'react'
import { ShieldCheck, AlertTriangle, Play } from 'lucide-react'
import { validateSql, runSql } from '../api'
import ResultTable from './ResultTable'
import AnswerCard from './components/AnswerCard'
import { askQuestion } from './api'

const SAMPLES = [
  { label: 'Safe query', sql: 'SELECT status, COUNT(*) AS orders FROM orders GROUP BY status' },
  { label: 'Delete attack', sql: 'DELETE FROM orders' },
  { label: 'Hidden table', sql: 'SELECT * FROM users' },
  { label: 'Stacked statements', sql: 'SELECT * FROM orders; DROP TABLE customers' },
  { label: 'Sleep attack', sql: 'SELECT pg_sleep(10)' },
  { label: 'Too heavy (timeout)', sql: 'SELECT COUNT(*) FROM order_items a, order_items b, order_items c' },
]

export default function SqlChecker() {
  const [sql, setSql] = useState('')
  const [result, setResult] = useState(null)
  const [error, setError] = useState('')
  const [runResult, setRunResult] = useState(null)
  const [runError, setRunError] = useState('')
  const [busy, setBusy] = useState(false)

  // AI Question states
  const [answer, setAnswer] = useState(null)
  const [asking, setAsking] = useState(false)
  const [askError, setAskError] = useState('')

  const clearAnswers = () => {
    setResult(null)
    setError('')
    setRunResult(null)
    setRunError('')
  }

  const pick = (text) => {
    setSql(text)
    clearAnswers()
  }

  const check = async () => {
    setBusy(true)
    clearAnswers()

    try {
      setResult(await validateSql(sql))
    } catch (e) {
      setError(e.message)
    } finally {
      setBusy(false)
    }
  }

  const run = async () => {
    setBusy(true)
    clearAnswers()

    try {
      setRunResult(await runSql(sql))
    } catch (e) {
      setRunError(e.message)
    } finally {
      setBusy(false)
    }
  }

  // Ask AI question
  const ask = async (text) => {
    const question = text.trim()
    if (question.length < 3 || asking) return

    setAsking(true)
    setAnswer(null)
    setAskError('')

    try {
      setAnswer(await askQuestion(question))
    } catch (e) {
      setAskError(e.message)
    } finally {
      setAsking(false)
    }
  }

  const disabled = !sql.trim() || busy

  return (
    <section className="mt-12 rounded-2xl border border-slate-800 bg-slate-900/60 p-5">
      <h3 className="text-sm font-semibold">SQL Guard playground</h3>

      <p className="mt-1 text-xs text-slate-400">
        Paste any SQL. Check it with the guard, or run it on the read-only database.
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

      <div className="mt-3 flex gap-2">
        <button
          onClick={check}
          disabled={disabled}
          className="rounded-xl border border-slate-700 px-4 py-2 text-sm font-medium text-slate-200 transition hover:border-indigo-500/60 disabled:cursor-not-allowed disabled:opacity-40"
        >
          Check with guard
        </button>

        <button
          onClick={run}
          disabled={disabled}
          className="flex items-center gap-2 rounded-xl bg-indigo-500 px-4 py-2 text-sm font-medium text-white transition hover:bg-indigo-400 disabled:cursor-not-allowed disabled:opacity-40"
        >
          <Play className="h-3.5 w-3.5" />
          {busy ? 'Working...' : 'Run query'}
        </button>
      </div>

      {(error || runError) && (
        <div className="mt-4 flex items-start gap-2 rounded-xl border border-red-500/30 bg-red-500/10 p-3 text-xs text-red-300">
          <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
          <p>{error || runError}</p>
        </div>
      )}

      {result?.allowed && (
        <div className="mt-4 rounded-xl border border-emerald-500/30 bg-emerald-500/10 p-4">
          <div className="flex items-center gap-2 text-sm font-medium text-emerald-300">
            <ShieldCheck className="h-4 w-4" /> Allowed
          </div>

          <p className="mt-2 text-xs text-slate-400">
            This is the SQL that would run:
          </p>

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

          <p className="mt-2 text-xs text-red-200">
            {result.reason}
          </p>
        </div>
      )}

      {runResult && (
        <div>
          <pre className="mt-4 overflow-x-auto rounded-lg bg-slate-950 p-3 font-mono text-xs text-emerald-200">
            {runResult.sql}
          </pre>

          <ResultTable
            columns={runResult.columns}
            rows={runResult.rows}
            rowCount={runResult.row_count}
            latencyMs={runResult.latency_ms}
          />
        </div>
      )}

      {/* AI Answer Display */}
      {askError && (
        <div className="mt-4 rounded-xl border border-red-500/30 bg-red-500/10 p-3 text-xs text-red-300">
          {askError}
        </div>
      )}

      {answer && (
        <div className="mt-4">
          <AnswerCard answer={answer} />
        </div>
      )}

    </section>
  )
}
