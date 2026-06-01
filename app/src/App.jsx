import { useState, useEffect, useCallback } from 'react'
import { getBooks, searchSongs } from './services/fakebookService'
import SearchBar from './components/SearchBar'
import BookFilter from './components/BookFilter'
import SongList from './components/SongList'
import Logo from './assets/logo.svg?react'

function Header() {
  return <Logo style={{ height: 120 }} />;
}

export default function App() {
  const [books, setBooks] = useState([])
  const [songs, setSongs] = useState([])
  const [query, setQuery] = useState('')
  const [selectedBook, setSelectedBook] = useState(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    getBooks().then(setBooks)
  }, [])

  const runSearch = useCallback(async (q, bookId) => {
    setLoading(true)
    const results = await searchSongs(q, bookId)
    setSongs(results)
    setLoading(false)
  }, [])

  useEffect(() => {
    runSearch(query, selectedBook)
  }, [query, selectedBook, runSearch])

  return (
    <div className="min-h-screen bg-gray-50">
      <div className="mx-auto max-w-4xl px-4 py-10">
        <Header />
        <p className="mb-8 text-gray-500">
          {songs.length.toLocaleString()} songs across {books.length} books
        </p>

        <div className="mb-4">
          <SearchBar value={query} onChange={setQuery} />
        </div>

        <div className="mb-6">
          <BookFilter
            books={books}
            selected={selectedBook}
            onChange={setSelectedBook}
            matchingBookIds={query.trim() ? new Set(songs.map(s => s.book_id)) : null}
          />
        </div>

        <SongList songs={songs} loading={loading} showCovers={selectedBook === null} />
      </div>
    </div>
  )
}
