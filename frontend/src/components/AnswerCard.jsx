import { ShieldCheck, AlertTriangle, Info } from 'lucide-react'
import ResultTable from './ResultTable'

const OUTCOME_STYLES = {
  ok: 'bg-emerald-500/10 text-emerald-300',
  error: 'bg-amber-500/10 text-amber-300',
  timeout: 'bg-amber-500/10 text-amber-300',
  blocked: 'bg-red-500/10 text-red-300',
  database_down: 'bg-red-500/10 text-red-300',
}

function Notice({ tone, icon: Icon, title, children }) {
  const tones = {
    amber: 'border-amber-500/30 bg-amber-500/10 text-amber-200',
    red: 'border-red-500/30 bg-red-500/10 text-red-200',
  }
  return (
    <div className={`rounded-xl border p-4 ${tones[tone]}`}>
      <div className="flex items-center gap-2 text-sm font-medium">
        <Icon className="h-4 w-4" />
        {title}
      </div>
      <div className="mt-2 text-xs opacity-90">{children}</div>
    </div>
  )
}

function SqlBox({ sql, label }) {
  return (
    <details className="mt-3 rounded-xl border border-slate-800 bg-slate-950/60">
      <summary className="cursor-pointer px-3 py-2 text-xs text-slate-400 hover:text-slate-200">
        {label}
      </summary>
      <pre className="overflow-x-auto border-t border-slate-800 p-3 font-mono text-xs text-emerald-200">
        {sql}
      </pre>
    </details>
  )
}

function Trace({ steps }) {
  return (
    <div className="mt-4">
      <p className="mb-2 text-xs font-medium uppercase tracking-wider text-slate-500">
        What the agent did
      </p>
      <ol className="space-y-2">
        {steps.map((step) => (
          <li key={step.attempt} className="rounded-xl border border-slate-800 bg-slate-950/60 p-3">
            <div className="flex flex-wrap items-center gap-2 text-xs">
              <span className="text-slate-400">Attempt {step.attempt}</span>
              <span
                className={`rounded px-1.5 py-0.5 font-medium ${
                  OUTCOME_STYLES[step.outcome] || OUTCOME_STYLES.error
                }`}
              >
                {step.outcome}
              </span>
              {step.message && <span className="text-slate-300">{step.message}</span>}
            </div>
            <pre className="mt-2 overflow-x-auto font-mono text-[11px] text-slate-400">{step.sql}</pre>
          </li>
        ))}
      </ol>
    </div>
  )
}

export default function AnswerCard({ answer }) {
  const { status, summary, sql, error, attempts, trace, columns, rows, row_count, latency_ms } = answer

  if (status === 'unanswerable') {
    return (
      <Notice tone="amber" icon={Info} title="This question cannot be answered from the data">
        {summary}
      </Notice>
    )
  }

  if (status === 'blocked') {
    return (
      <div>
        <Notice tone="red" icon={AlertTriangle} title="Blocked by the SQL guard">
          {error}
        </Notice>
        <Trace steps={trace} />
      </div>
    )
  }

  if (status === 'failed') {
    return (
      <div>
        <Notice
          tone="red"
          icon={AlertTriangle}
          title={`No answer after ${attempts} ${attempts === 1 ? 'attempt' : 'attempts'}`}
        >
          {error}
        </Notice>
        <Trace steps={trace} />
      </div>
    )
  }

  if (status !== 'ok') {
    return (
      <Notice tone="red" icon={AlertTriangle} title="Unexpected answer">
        Status: {status}
      </Notice>
    )
  }

  return (
    <div className="rounded-2xl border border-emerald-500/20 bg-slate-900/60 p-5">
      <div className="flex items-center gap-2 text-sm font-medium text-emerald-300">
        <ShieldCheck className="h-4 w-4" /> Answer
      </div>
      <p className="mt-2 text-sm text-slate-200">{summary}</p>
      <SqlBox sql={sql} label="Show the SQL that ran" />
      <ResultTable columns={columns} rows={rows} rowCount={row_count} latencyMs={latency_ms} />
      {attempts > 1 && <Trace steps={trace} />}
    </div>
  )
}