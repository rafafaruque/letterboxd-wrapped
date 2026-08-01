import { motion } from 'framer-motion'
import ScreenWrapper from './ScreenWrapper'
import './screens.css'

const itemVariants = {
  hidden: { opacity: 0, x: -20 },
  show: (i) => ({
    opacity: 1,
    x: 0,
    transition: { delay: 0.3 + i * 0.08 },
  }),
}

export default function TopDirectors({ data }) {
  const { stats } = data
  const directors = stats.top_directors.slice(0, 10)

  return (
    <ScreenWrapper title="Top Directors" subtitle="Your favorite filmmakers">
      <motion.div className="list-container" initial="hidden" animate="show">
        {directors.map(([name, count], i) => (
          <motion.div key={name} className="list-item" custom={i} variants={itemVariants}>
            <div className="rank">#{i + 1}</div>
            <div className="name">
              <span className="title">{name}</span>
            </div>
            <div className="count">{count}</div>
          </motion.div>
        ))}
      </motion.div>
    </ScreenWrapper>
  )
}
