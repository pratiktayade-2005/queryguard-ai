import { useEffect, useState } from 'react'
import { motion } from 'framer-motion'
import { ShieldCheck, Sparkles, Send, ArrowUpRight } from 'lucide-react'
import AnimatedBackground from './components/AnimatedBackground'
import SchemaSidebar from './components/SchemaSidebar'
import SpotlightCard from './components/SpotlightCard'
import SqlChecker from './components/SqlChecker'
import AnswerCard from './components/AnswerCard'
import { askQuestion } from './api'

const EXAMPLES = [
  'Top 5 customers by revenue',
  'Monthly sales for 2026',
  'How many orders are in each status?',
  'Which product category sells the most?',
]

function useTypewriter(phrases, speed = 45, pause = 1600) {
  const [text, setText] = useState('')

  useEffect(() => {
    let phrase = 0
    let letters = 0
    let deleting = false
    let timer

    const tick = () => {
      const full = phrases[phrase]
      if (!deleting) {
        letters += 1
        setText(full.slice(0, letters))
        if (letters === full.length) {
          deleting = true
          timer = setTimeout(tick, pause)
          return
        }
      } else {
        letters -= 1
        setText(full.slice(0, letters))
        if (letters === 0) {
          deleting = false
          phrase = (phrase + 1) % phrases.length
        }
      }
      timer = setTimeout(tick, deleting ? 25 : speed)
    }

    timer = setTimeout(tick, speed)
    return () => clearTimeout(timer)
  }, [phrases, speed, pause])

  return text
}

export default function App() {
  const [value, setValue] = useState('')
  const typed = useTypewriter(EXAMPLES)
  const [answer, setAnswer] = useState(null)
  const [asking, setAsking] = useState(false)
  const [askError, setAskError] = useState('')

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

  return (
    <div className="relative flex h-screen flex-col overflow-hidden bg-slate-950 font-sans text-slate-100">
      <AnimatedBackground />

      <motion.header
        initial={{ opacity: 0, y: -16 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.5 }}
        className="relative z-10 flex items-center justify-between border-b border-slate-800/80 bg-slate-950/40 px-6 py-3 backdrop-blur-xl"
      >
        <div className="flex items-center gap-3">
          <div className="relative">
            <div className="absolute inset-0 animate-pulse rounded-lg bg-indigo-500 opacity-50 blur-md" />
            <div className="relative flex h-9 w-9 items-center justify-center rounded-lg bg-linear-to-br from-indigo-500 to-violet-500">
              <Sparkles className="h-5 w-5 text-white" />
            </div>
          </div>
          <div>
            <h1 className="text-sm font-semibold leading-tight">QueryGuard AI</h1>
            <p className="text-xs text-slate-400">Ask your data in plain English</p>
          </div>
        </div>

        <div className="flex items-center gap-2 rounded-full border border-emerald-500/30 bg-emerald-500/10 px-3 py-1 text-xs font-medium text-emerald-300">
          <span className="relative flex h-2 w-2">
            <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-emerald-400 opacity-75" />
            <span className="relative inline-flex h-2 w-2 rounded-full bg-emerald-400" />
          </span>
          <ShieldCheck className="h-3.5 w-3.5" />
          Read-only protected
        </div>
      </motion.header>

      <div className="relative z-10 flex min-h-0 flex-1">
        <SchemaSidebar />

        <main className="flex-1 overflow-y-auto p-10">
          <motion.div
            initial={{ opacity: 0, y: 24 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.6, ease: 'easeOut' }}
            className="mx-auto max-w-3xl"
          >
            <h2 className="text-gradient text-4xl font-bold tracking-tight">
              What do you want to know?
            </h2>
            <p className="mt-3 text-slate-400">
              Type a question about your business data. QueryGuard writes safe SQL, runs it, and shows the answer.
            </p>

            <div className="group/ask relative mt-8">
              <div className="absolute -inset-0.5 rounded-2xl bg-linear-to-r from-indigo-500 via-violet-500 to-cyan-400 opacity-40 blur transition duration-500 group-hover/ask:opacity-80 group-focus-within/ask:opacity-100" />
              <div className="relative flex items-center gap-3 rounded-2xl bg-slate-900 p-2 pl-5">
                <div className="relative flex-1">
                  <input
                    value={value}
                    onChange={(e) => setValue(e.target.value)}
                    onKeyDown={(e) => e.key === 'Enter' && ask(value)}
                    className="w-full bg-transparent py-3 text-sm outline-none"
                  />
                  {!value && (
                    <span className="pointer-events-none absolute left-0 top-1/2 -translate-y-1/2 text-sm text-slate-500">
                      {typed}
                      <span className="ml-0.5 inline-block h-4 w-px animate-pulse bg-indigo-400 align-middle" />
                    </span>
                  )}
                </div>
                <button
                  onClick={() => ask(value)}
                  disabled={asking || value.trim().length < 3}
                  className="group/btn flex items-center gap-2 rounded-xl bg-linear-to-r from-indigo-500 to-violet-500 px-5 py-2.5 text-sm font-medium text-white shadow-lg shadow-indigo-500/30 transition duration-300 hover:scale-105 hover:shadow-indigo-500/50 active:scale-95 disabled:cursor-not-allowed disabled:opacity-50"
                >
                  {asking ? 'Thinking...' : 'Ask'}
                  <Send className="h-4 w-4 transition duration-300 group-hover/btn:translate-x-1" />
                </button>
              </div>
            </div>

            {asking && (
              <div className="mt-4 flex items-center gap-3 rounded-xl border border-indigo-500/20 bg-indigo-500/5 px-4 py-3 text-sm text-indigo-200">
                <span className="h-4 w-4 animate-spin rounded-full border-2 border-indigo-400 border-t-transparent" />
                Working on it: writing the SQL, checking it, running it...
              </div>
            )}

            {askError && (
              <div className="mt-4 rounded-xl border border-red-500/30 bg-red-500/10 px-4 py-3 text-sm text-red-300">
                {askError}
              </div>
            )}

            {answer && (
              <div className="mt-6">
                <AnswerCard answer={answer} />
              </div>
            )}

            <p className="mt-10 text-xs font-medium uppercase tracking-wider text-slate-500">
              Try asking
            </p>
            <div className="mt-3 grid grid-cols-1 gap-3 sm:grid-cols-2">
              {EXAMPLES.map((q, i) => (
                <motion.div
                  key={q}
                  initial={{ opacity: 0, y: 16 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ delay: 0.3 + i * 0.08, duration: 0.4 }}
                >
                  <SpotlightCard className="rounded-xl border border-slate-800 bg-slate-900/60 transition duration-300 hover:-translate-y-1 hover:border-indigo-500/40 hover:shadow-lg hover:shadow-indigo-500/10">
                    <button
                      onClick={() => {
                        setValue(q)
                        ask(q)
                      }}
                      className="flex w-full items-center justify-between gap-3 px-4 py-3.5 text-left text-sm text-slate-300 transition group-hover:text-white"
                    >
                      <span>{q}</span>
                      <ArrowUpRight className="h-4 w-4 shrink-0 text-slate-600 transition duration-300 group-hover:-translate-y-0.5 group-hover:translate-x-0.5 group-hover:text-indigo-300" />
                    </button>
                  </SpotlightCard>
                </motion.div>
              ))}
            </div>

            <SqlChecker />
          </motion.div>
        </main>
      </div>
    </div>
  )
}