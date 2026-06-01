import { useRef } from 'react'

export default function BookFilter({ books, selected, onChange, matchingBookIds }) {
  const scrollRef = useRef(null)

  const scroll = (dir) => {
    scrollRef.current?.scrollBy({ left: dir * 200, behavior: 'smooth' })
  }

  return (
    <div className="relative flex items-center gap-1">
      <button
        onClick={() => scroll(-1)}
        className="shrink-0 rounded-full border border-gray-200 bg-white p-1.5 text-gray-400 shadow-sm hover:text-gray-600"
      >
        ‹
      </button>

      <div
        ref={scrollRef}
        className="flex gap-3 overflow-x-auto scroll-smooth py-1 [scrollbar-width:none] [&::-webkit-scrollbar]:hidden"
      >
        <button
          onClick={() => onChange(null)}
          title="All books"
          className={`flex h-24 w-16 shrink-0 items-center justify-center rounded-xl border-2 text-3xl transition-colors ${
            selected === null
              ? 'border-blue-500 bg-blue-50'
              : 'border-gray-200 bg-white hover:border-gray-300'
          }`}
        >
          🎵
        </button>

        {(matchingBookIds ? books.filter(b => matchingBookIds.has(b.id)) : books).map(book => (
          <div key={book.id} className="group relative shrink-0">
            <button
              onClick={() => onChange(book.id)}
              className={`overflow-hidden rounded-xl border-2 transition-colors ${
                selected === book.id
                  ? 'border-blue-500'
                  : 'border-gray-200 bg-white hover:border-gray-300'
              }`}
            >
              {book.image ? (
                <img
                  src={`${import.meta.env.BASE_URL}covers/${book.image}`}
                  alt={book.title}
                  className="h-24 w-16 object-cover"
                />
              ) : (
                <span className="flex h-24 w-16 items-center justify-center bg-gray-100 text-2xl">
                  📖
                </span>
              )}
            </button>

            {/* Hover card */}
            <div className="pointer-events-none absolute bottom-full left-1/2 z-10 mb-2 -translate-x-1/2 opacity-0 transition-opacity group-hover:opacity-100">
              <div className="flex w-32 flex-col items-center gap-1 rounded-xl border border-gray-200 bg-white p-2 shadow-lg">
                {book.image && (
                  <img
                    src={`${import.meta.env.BASE_URL}covers/${book.image}`}
                    alt={book.title}
                    className="w-24 rounded-lg object-cover shadow-sm"
                  />
                )}
                <p className="text-center text-xs font-medium leading-tight text-gray-700">
                  {book.title}
                </p>
              </div>
              <div className="mx-auto h-2 w-2 -translate-y-0.5 rotate-45 border-b border-r border-gray-200 bg-white" style={{ marginLeft: 'calc(50% - 4px)' }} />
            </div>
          </div>
        ))}
      </div>

      <button
        onClick={() => scroll(1)}
        className="shrink-0 rounded-full border border-gray-200 bg-white p-1.5 text-gray-400 shadow-sm hover:text-gray-600"
      >
        ›
      </button>
    </div>
  )
}
