// Data service — fetches from static JSON files.
// Replace these functions with API calls whenever a backend is ready.

const BASE = import.meta.env.BASE_URL

async function fetchJSON(path) {
  const res = await fetch(`${BASE}${path}`)
  if (!res.ok) throw new Error(`Failed to load ${path}: ${res.status}`)
  return res.json()
}

let _cache = null

async function loadData() {
  if (_cache) return _cache
  const [books, songs] = await Promise.all([
    fetchJSON('data/books.json'),
    fetchJSON('data/songs.json'),
  ])
  const bookMap = Object.fromEntries(books.map(b => [b.id, b]))
  _cache = { books, songs, bookMap }
  return _cache
}

export async function getBooks() {
  const { books } = await loadData()
  return books
}

export async function searchSongs(query, bookId = null) {
  const { songs, bookMap } = await loadData()
  const q = query.trim().toLowerCase()

  return songs
    .filter(s => {
      if (bookId && s.book_id !== bookId) return false
      if (!q) return true
      return (
        s.title.toLowerCase().includes(q) ||
        (s.performer && s.performer.toLowerCase().includes(q))
      )
    })
    .map(s => ({ ...s, book: bookMap[s.book_id] }))
}
