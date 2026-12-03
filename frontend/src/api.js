export async function getSchema() {
  const res = await fetch('/api/schema')
  if (!res.ok) {
    const body = await res.json().catch(() => ({}))
    throw new Error(body.detail || 'Something went wrong')
  }
  return res.json()
}