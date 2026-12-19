export async function getSchema() {
  const res = await fetch('/api/schema')
  if (!res.ok) {
    const body = await res.json().catch(() => ({}))
    throw new Error(body.detail || 'Something went wrong')
  }
  return res.json()
}

export async function validateSql(sql) {
  const res = await fetch('/api/validate-sql', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ sql }),
  })
  if (!res.ok) {
    throw new Error('Could not reach the SQL guard')
  }
  return res.json()
}

export async function runSql(sql) {
  const res = await fetch('/api/run-sql', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ sql }),
  })
  const body = await res.json().catch(() => ({}))
  if (!res.ok) {
    throw new Error(typeof body.detail === 'string' ? body.detail : 'Invalid request')
  }
  return body
}

export async function askQuestion(question) {
  const res = await fetch('/api/ask', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ question }),
  })
  const body = await res.json().catch(() => ({}))
  if (!res.ok) {
    throw new Error(
      typeof body.detail === 'string' ? body.detail : 'Please type a question of 3 to 500 characters'
    )
  }
  return body
}