export default function ResultTable({ columns, rows, rowCount, latencyMs }) {
  return (
    <div className="mt-4">
      <p className="mb-2 text-xs text-slate-400">
        {rowCount} {rowCount === 1 ? 'row' : 'rows'} in {latencyMs} ms
      </p>
      <div className="max-h-80 overflow-auto rounded-xl border border-slate-800">
        <table className="w-full text-left text-xs">
          <thead>
            <tr>
              {columns.map((col) => (
                <th key={col} className="sticky top-0 bg-slate-900 px-3 py-2 font-medium text-slate-400">
                  {col}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.map((row, i) => (
              <tr key={i} className="border-t border-slate-800/80 hover:bg-slate-800/40">
                {row.map((cell, j) => (
                  <td key={j} className="whitespace-nowrap px-3 py-2 text-slate-300">
                    {cell === null ? '—' : String(cell)}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}