import { motion } from 'framer-motion'
import './Splash.css'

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

export default function Credits({ data }) {
  const { stats, username } = data

  return (
    <motion.div
      className="splash"
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      exit={{ opacity: 0 }}
      transition={{ duration: 0.5 }}
    >
      <motion.div className="splash-content" variants={container} initial="hidden" animate="show">
        <motion.div className="splash-icon" variants={item}>
          🎬
        </motion.div>

        <motion.h1 variants={item}>
          That's Your Year
        </motion.h1>

        <motion.div
          variants={item}
          style={{
            marginTop: '2rem',
            display: 'grid',
            gridTemplateColumns: 'repeat(2, 1fr)',
            gap: '1rem',
            maxWidth: '400px',
            margin: '2rem auto 0',
          }}
        >
          <div style={{ textAlign: 'center' }}>
            <div style={{ fontSize: '2rem', fontWeight: '700', color: '#60a5fa' }}>
              {stats.total_films}
            </div>
            <div style={{ fontSize: '0.875rem', color: '#94a3b8' }}>Films</div>
          </div>
          <div style={{ textAlign: 'center' }}>
            <div style={{ fontSize: '2rem', fontWeight: '700', color: '#c084fc' }}>
              {stats.total_hours}h
            </div>
            <div style={{ fontSize: '0.875rem', color: '#94a3b8' }}>Watched</div>
          </div>
        </motion.div>

        <motion.p variants={item} style={{ marginTop: '3rem', fontSize: '1rem' }}>
          Thanks for watching. See you next year.
        </motion.p>

        <motion.div variants={item} style={{ marginTop: '2rem', fontSize: '0.75rem', color: '#64748b' }}>
          <p>@{username} • 2026 Wrapped</p>
          <p style={{ marginTop: '0.5rem' }}>Built with React + Framer Motion</p>
        </motion.div>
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
