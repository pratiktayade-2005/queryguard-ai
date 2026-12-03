export default function AnimatedBackground() {
  return (
    <div className="pointer-events-none absolute inset-0 overflow-hidden">
      <div className="absolute -left-32 -top-32 h-96 w-96 animate-float rounded-full bg-indigo-600/30 blur-3xl" />
      <div className="absolute -right-24 top-1/3 h-[28rem] w-[28rem] animate-float-slow rounded-full bg-violet-600/25 blur-3xl" />
      <div className="absolute -bottom-24 left-1/3 h-80 w-80 animate-float rounded-full bg-cyan-500/15 blur-3xl" />
      <div className="bg-grid absolute inset-0" />
    </div>
  )
}