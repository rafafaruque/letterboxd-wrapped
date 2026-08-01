import { motion } from 'framer-motion'
import './Splash.css'

const container = {
  hidden: { opacity: 0 },
  show: {
    opacity: 1,
    transition: {
      staggerChildren: 0.2,
      delayChildren: 0.3,
    },
  },
}

const item = {
  hidden: { opacity: 0, y: 20 },
  show: { opacity: 1, y: 0, transition: { duration: 0.8 } },
}

export default function Splash() {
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
          Your Letterboxd
          <br />
          Wrapped
        </motion.h1>

        <motion.p variants={item}>
          A year of films, in one story
        </motion.p>

        <motion.div variants={item} className="cta">
          Click "Next" or press → to begin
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
