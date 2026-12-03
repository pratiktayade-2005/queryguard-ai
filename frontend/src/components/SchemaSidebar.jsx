import { useEffect, useState } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { Table2, ChevronRight, Link2, AlertTriangle, Database } from 'lucide-react'
import { getSchema } from '../api'
import SpotlightCard from './SpotlightCard'

const TYPE_BADGES = {
  integer: { label: 'INT', style: 'bg-sky-500/10 text-sky-300' },
  'character varying': { label: 'TEXT', style: 'bg-amber-500/10 text-amber-300' },
  date: { label: 'DATE', style: 'bg-violet-500/10 text-violet-300' },
  numeric: { label: 'NUM', style: 'bg-emerald-500/10 text-emerald-300' },
}

function TypeBadge({ type }) {
  const badge = TYPE_BADGES[type] || {
    label: type.toUpperCase(),
    style: 'bg-slate-500/10 text-slate-300',
  }
  return (
    <span className={`rounded px-1.5 py-0.5 font-mono text-[10px] font-medium ${badge.style}`}>
      {badge.label}
    </span>
  )
}



const PANEL =
  'w-80 shrink-0 overflow-y-auto border-r border-slate-800/80 bg-slate-950/40 p-4 backdrop-blur-xl'

export default function SchemaSidebar() {
  const [schema, setSchema] = useState(null)
  const [error, setError] = useState('')
  const [openTable, setOpenTable] = useState(null)

  useEffect(() => {
    getSchema()
      .then(setSchema)
      .catch((e) => setError(e.message))
  }, [])




    if (error) {
    return (
      <aside className={PANEL}>
        <div className="flex items-start gap-3 rounded-xl border border-red-500/30 bg-red-500/10 p-3">
          <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-red-400" />
          <div>
            <p className="text-sm font-medium text-red-300">Could not load tables</p>
            <p className="mt-0.5 text-xs text-red-300/80">{error}</p>
          </div>
        </div>
      </aside>
    )
  }

  if (!schema) {
    return (
      <aside className={PANEL}>
        <div className="space-y-2">
          {[0, 1, 2, 3].map((i) => (
            <div key={i} className="shimmer h-12 rounded-xl" />
          ))}
        </div>
      </aside>
    )
  }





    const entries = Object.entries(schema)

  return (
    <aside className={PANEL}>
      <div className="mb-3 flex items-center justify-between px-1">
        <div className="flex items-center gap-2">
          <Database className="h-3.5 w-3.5 text-slate-500" />
          <h2 className="text-xs font-semibold uppercase tracking-wider text-slate-500">
            Tables
          </h2>
        </div>
        <span className="rounded-full bg-slate-800 px-2 py-0.5 text-[10px] text-slate-400">
          {entries.length}
        </span>
      </div>

      {entries.map(([table, info], index) => {
        const isOpen = openTable === table
        return (
          <motion.div
            key={table}
            initial={{ opacity: 0, x: -20 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ delay: index * 0.08, duration: 0.4, ease: 'easeOut' }}
            className="mb-2"
          >
            <SpotlightCard className="rounded-xl border border-slate-800 bg-slate-900/60 transition duration-300 hover:-translate-y-0.5 hover:border-indigo-500/40 hover:shadow-lg hover:shadow-indigo-500/10">
              <button
                onClick={() => setOpenTable(isOpen ? null : table)}
                className="flex w-full items-center gap-3 px-3 py-2.5 text-left"
              >
                <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-indigo-500/10 text-indigo-300 transition duration-300 group-hover:scale-110 group-hover:bg-indigo-500/20">
                  <Table2 className="h-4 w-4" />
                </span>
                <span className="flex-1 text-sm font-medium">{table}</span>
                <span className="rounded-full bg-slate-800 px-2 py-0.5 text-[10px] text-slate-400">
                  {info.columns.length}
                </span>
                <ChevronRight
                  className={`h-4 w-4 text-slate-500 transition-transform duration-300 ${
                    isOpen ? 'rotate-90 text-indigo-300' : ''
                  }`}
                />
              </button>

              <AnimatePresence initial={false}>
                {isOpen && (
                  <motion.div
                    initial={{ height: 0, opacity: 0 }}
                    animate={{ height: 'auto', opacity: 1 }}
                    exit={{ height: 0, opacity: 0 }}
                    transition={{ duration: 0.25, ease: 'easeInOut' }}
                    className="overflow-hidden"
                  >
                    <div className="border-t border-slate-800 px-3 py-2">
                      {info.columns.map((col) => (
                        <div
                          key={col.name}
                          className="flex items-center justify-between rounded-md px-1.5 py-1 transition hover:bg-slate-800/60"
                        >
                          <span className="text-xs text-slate-300">{col.name}</span>
                          <TypeBadge type={col.type} />
                        </div>
                      ))}
                      {info.foreign_keys.map((fk) => (
                        <div
                          key={fk}
                          className="mt-2 flex items-start gap-2 rounded-lg bg-indigo-500/10 p-2"
                        >
                          <Link2 className="mt-0.5 h-3 w-3 shrink-0 text-indigo-300" />
                          <p className="break-words text-[11px] text-indigo-200">{fk}</p>
                        </div>
                      ))}
                    </div>
                  </motion.div>
                )}
              </AnimatePresence>
            </SpotlightCard>
          </motion.div>
        )
      })}
    </aside>
  )
}