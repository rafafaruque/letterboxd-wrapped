import { useState } from 'react'
import { motion } from 'framer-motion'
import './Home.css'

const container = {
  hidden: { opacity: 0 },
  show: {
    opacity: 1,
    transition: {
      staggerChildren: 0.1,
      delayChildren: 0.2,
    },
  },
}

const item = {
  hidden: { opacity: 0, y: 20 },
  show: { opacity: 1, y: 0, transition: { duration: 0.8 } },
}

export default function Home({ onSubmit, loading }) {
  const [username, setUsername] = useState('')
  const [error, setError] = useState('')

  const handleSubmit = (e) => {
    e.preventDefault()
    setError('')

    if (!username.trim()) {
      setError('Please enter your Letterboxd username')
      return
    }

    onSubmit(username.trim())
  }

  return (
    <motion.div
      className="home"
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      exit={{ opacity: 0 }}
      transition={{ duration: 0.5 }}
    >
      <motion.div className="home-content" variants={container} initial="hidden" animate="show">
        <motion.div className="home-icon" variants={item}>
          🎬
        </motion.div>

        <motion.h1 variants={item}>
          Your Letterboxd<br />Wrapped
        </motion.h1>

        <motion.p className="home-subtitle" variants={item}>
          See your movie year in one beautiful story
        </motion.p>

        <motion.form onSubmit={handleSubmit} className="home-form" variants={item}>
          <div className="form-group">
            <label htmlFor="username">Letterboxd Username</label>
            <input
              id="username"
              type="text"
              placeholder="your_username"
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              disabled={loading}
              autoFocus
            />
            <span className="hint">Your profile must be public</span>
          </div>

          {error && <div className="error-message">{error}</div>}

          <button type="submit" disabled={loading} className="submit-btn">
            {loading ? 'Generating...' : 'Generate My Wrapped'}
          </button>
        </motion.form>

        <motion.p className="home-note" variants={item}>
          This may take a minute or two depending on your diary size.
        </motion.p>
      </motion.div>

      <motion.div
        className="floating-orb orb-1"
        animate={{
          y: [0, -20, 0],
          x: [-10, 10, -10],
        }}
        transition={{ duration: 6, repeat: Infinity, ease: 'easeInOut' }}
      />
      <motion.div
        className="floating-orb orb-2"
        animate={{
          y: [0, 20, 0],
          x: [10, -10, 10],
        }}
        transition={{ duration: 8, repeat: Infinity, ease: 'easeInOut', delay: 1 }}
      />
    </motion.div>
  )
}
