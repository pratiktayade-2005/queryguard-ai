import { useRef } from 'react'

export default function SpotlightCard({ children, className = '' }) {
  const ref = useRef(null)

  const handleMove = (e) => {
    const box = ref.current.getBoundingClientRect()
    ref.current.style.setProperty('--x', `${e.clientX - box.left}px`)
    ref.current.style.setProperty('--y', `${e.clientY - box.top}px`)
  }

  return (
    <div
      ref={ref}
      onMouseMove={handleMove}
      className={`group relative overflow-hidden ${className}`}
    >
      <div
        className="pointer-events-none absolute -inset-px opacity-0 transition-opacity duration-300 group-hover:opacity-100"
        style={{
          background:
            'radial-gradient(260px circle at var(--x) var(--y), rgba(129, 140, 248, 0.18), transparent 65%)',
        }}
      />
      <div className="relative">{children}</div>
    </div>
  )
}