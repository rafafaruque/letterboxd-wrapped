import { motion } from 'framer-motion'
import ScreenWrapper from './ScreenWrapper'
import './screens.css'

const itemVariants = {
  hidden: { opacity: 0, y: 20 },
  show: (i) => ({
    opacity: 1,
    y: 0,
    transition: { delay: 0.3 + i * 0.1 },
  }),
}

export default function Stats({ data }) {
  const { stats, username } = data
  const cards = [
    { label: 'Total Films', value: stats.total_films },
    { label: 'Hours Watched', value: stats.total_hours },
    { label: 'Rewatches', value: stats.rewatches },
    { label: 'Average Rating', value: stats.average_rating ? `${stats.average_rating}★` : 'N/A' },
  ]

  return (
    <ScreenWrapper title="Your 2026" subtitle={`@${username}'s movie year`}>
      <motion.div className="stat-grid" initial="hidden" animate="show">
        {cards.map((card, i) => (
          <motion.div
            key={card.label}
            className="stat-card"
            custom={i}
            variants={itemVariants}
          >
            <div className="value">{card.value}</div>
            <div className="label">{card.label}</div>
          </motion.div>
        ))}
      </motion.div>
    </ScreenWrapper>
  )
}
