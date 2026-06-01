import { useState, useEffect } from 'react'

const PAGE_SIZE = 25

export default function SongList({ songs, loading, showCovers }) {
  const [page, setPage] = useState(0)
  const totalPages = Math.ceil(songs.length / PAGE_SIZE)
  const visible = songs.slice(page * PAGE_SIZE, (page + 1) * PAGE_SIZE)

  useEffect(() => setPage(0), [songs])

  if (loading) {
    return <p className="py-12 text-center text-gray-400">Loading…</p>
  }

  if (!songs.length) {
    return <p className="py-12 text-center text-gray-400">No songs found.</p>
  }

  return (
    <div>
      <p className="mb-2 text-sm text-gray-400">
        {songs.length.toLocaleString()} result{songs.length !== 1 ? 's' : ''}
        {totalPages > 1 && ` · page ${page + 1} of ${totalPages}`}
      </p>

      <ul className="divide-y divide-gray-100 rounded-xl border border-gray-200 bg-white shadow-sm">
        {visible.map((song, i) => (
          <li key={i} className="flex items-center gap-3 px-4 py-3">
            {showCovers && (
              <div className="group relative shrink-0">
                <img
                  src={`${import.meta.env.BASE_URL}covers/${song.book?.image}`}
                  alt={song.book?.title ?? ''}
                  className="h-10 w-7 rounded object-cover shadow-sm"
                />
                <div className="pointer-events-none absolute bottom-full left-1/2 mb-2 -translate-x-1/2 opacity-0 transition-opacity group-hover:opacity-100 z-10">
                  <div className="flex flex-col items-center gap-1 rounded-xl bg-white p-2 shadow-lg border border-gray-200 w-32">
                    <img
                      src={`${import.meta.env.BASE_URL}covers/${song.book?.image}`}
                      alt={song.book?.title ?? ''}
                      className="w-24 rounded-lg object-cover shadow-sm"
                    />
                    <p className="text-center text-xs font-medium text-gray-700 leading-tight">
                      {song.book?.title}
                    </p>
                  </div>
                  <div className="mx-auto h-2 w-2 -translate-y-0.5 rotate-45 bg-white border-r border-b border-gray-200" style={{marginLeft: 'calc(50% - 4px)'}} />
                </div>
              </div>
            )}
            <div className="min-w-0 flex-1">
              <p className="truncate font-medium text-gray-900">{song.title}</p>
              {song.performer && (
                <p className="truncate text-sm text-gray-500">{song.performer}</p>
              )}
            </div>
            <div className="shrink-0 text-right">
              <span className="text-sm font-medium text-blue-600">
                {song.book?.short_name ?? ''}
              </span>
              <span className="ml-2 text-sm text-gray-400">p.{song.page}</span>
            </div>
          </li>
        ))}
      </ul>

      {totalPages > 1 && (
        <div className="mt-4 flex items-center justify-center gap-2">
          <button
            onClick={() => setPage(p => Math.max(0, p - 1))}
            disabled={page === 0}
            className="rounded-lg border border-gray-200 px-3 py-1.5 text-sm text-gray-600 hover:bg-gray-50 disabled:opacity-30"
          >
            ← Prev
          </button>
          <span className="text-sm text-gray-400">{page + 1} / {totalPages}</span>
          <button
            onClick={() => setPage(p => Math.min(totalPages - 1, p + 1))}
            disabled={page === totalPages - 1}
            className="rounded-lg border border-gray-200 px-3 py-1.5 text-sm text-gray-600 hover:bg-gray-50 disabled:opacity-30"
          >
            Next →
          </button>
        </div>
      )}
    </div>
  )
}
