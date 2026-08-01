import { useState, useEffect } from 'react'
import { AnimatePresence } from 'framer-motion'
import Home from './screens/Home'
import Splash from './screens/Splash'
import Stats from './screens/Stats'
import TopGenres from './screens/TopGenres'
import TopDirectors from './screens/TopDirectors'
import TopActors from './screens/TopActors'
import HighestRated from './screens/HighestRated'
import LowestRated from './screens/LowestRated'
import DecadeBreakdown from './screens/DecadeBreakdown'
import Recommendations from './screens/Recommendations'
import Credits from './screens/Credits'
import './App.css'

const SCREENS = [
  { id: 'splash', Component: Splash },
  { id: 'stats', Component: Stats },
  { id: 'genres', Component: TopGenres },
  { id: 'directors', Component: TopDirectors },
  { id: 'actors', Component: TopActors },
  { id: 'highest-rated', Component: HighestRated },
  { id: 'lowest-rated', Component: LowestRated },
  { id: 'decades', Component: DecadeBreakdown },
  { id: 'recommendations', Component: Recommendations },
  { id: 'credits', Component: Credits },
]

export default function App() {
  const [screen, setScreen] = useState(0)
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)
  const [showHome, setShowHome] = useState(true)

  useEffect(() => {
    // Try to load pre-generated wrapped.json
    const loadData = async () => {
      try {
        const response = await fetch('/wrapped.json')
        if (response.ok) {
          const json = await response.json()
          console.log('Loaded wrapped.json, skipping home screen')
          setData(json)
          setShowHome(false)
        } else {
          console.log('No wrapped.json found, showing home screen')
        }
      } catch (err) {
        console.log('Error loading wrapped.json:', err)
        // No pre-generated wrapped, show home screen
      }
    }
    loadData()
  }, [])

  const handleHomeSubmit = async (username) => {
    setLoading(true)
    setError(null)

    try {
      const response = await fetch('http://localhost:5000/api/wrapped', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ username }),
      })

      if (!response.ok) {
        const errorData = await response.json()
        throw new Error(errorData.error || `HTTP ${response.status}`)
      }

      const json = await response.json()
      setData(json)
      setShowHome(false)
      setScreen(0)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  if (showHome) {
    return (
      <div className="app">
        <AnimatePresence mode="wait">
          <Home key="home" onSubmit={handleHomeSubmit} loading={loading} />
        </AnimatePresence>
        {error && (
          <div className="error-toast">
            <p>{error}</p>
            <button onClick={() => setError(null)}>Dismiss</button>
          </div>
        )}
      </div>
    )
  }

  if (!data) {
    return <div className="loading">Loading your wrapped...</div>
  }

  const CurrentScreen = SCREENS[screen].Component
  const isLast = screen === SCREENS.length - 1
  const isFirst = screen === 0

  const handleNext = () => {
    if (!isLast) setScreen(screen + 1)
  }

  const handlePrev = () => {
    if (!isFirst) setScreen(screen - 1)
  }

  return (
    <div className="app">
      <AnimatePresence mode="wait">
        <CurrentScreen key={SCREENS[screen].id} data={data} />
      </AnimatePresence>

      <div className="controls">
        <button
          onClick={handlePrev}
          disabled={isFirst}
          className="nav-btn prev-btn"
          aria-label="Previous"
        >
          ← Previous
        </button>

        <div className="progress">
          <span className="current">{screen + 1}</span>
          <span className="slash">/</span>
          <span className="total">{SCREENS.length}</span>
        </div>

        <button
          onClick={handleNext}
          disabled={isLast}
          className="nav-btn next-btn"
          aria-label="Next"
        >
          Next →
        </button>
      </div>

      <div className="keyboard-hint">
        Use ← → or arrow keys to navigate
      </div>
    </div>
  )
}
