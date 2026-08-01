import { motion } from 'framer-motion'
import ScreenWrapper from './ScreenWrapper'
import './screens.css'

const itemVariants = {
  hidden: { opacity: 0, scale: 0.8 },
  show: (i) => ({
    opacity: 1,
    scale: 1,
    transition: { delay: 0.3 + i * 0.1 },
  }),
}

export default function Recommendations({ data }) {
  const { recommendations } = data
  const films = recommendations.slice(0, 6)

  if (!films || films.length === 0) {
    return (
      <ScreenWrapper title="Recommended" subtitle="Films you might love">
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          style={{ textAlign: 'center', color: '#94a3b8' }}
        >
          <p>No recommendations available yet. Rate more films to get started!</p>
        </motion.div>
      </ScreenWrapper>
    )
  }

  return (
    <ScreenWrapper title="Recommended" subtitle="Just for you">
      <motion.div className="film-grid" initial="hidden" animate="show">
        {films.map((film, i) => (
          <motion.div key={`${film.title}-${i}`} className="film-card" custom={i} variants={itemVariants}>
            {film.poster_url && (
              <img src={film.poster_url} alt={film.title} onError={(e) => {
                e.target.src = 'data:image/svg+xml,%3Csvg xmlns="http://www.w3.org/2000/svg" width="150" height="225"%3E%3Crect fill="%23334155" width="150" height="225"/%3E%3Ctext x="50%25" y="50%25" font-size="14" fill="%2394a3b8" text-anchor="middle" dy=".3em"%3E{film.title}%3C/text%3E%3C/svg%3E'
              }} />
            )}
            <div className="overlay">
              <div className="title">{film.title}</div>
              <div className="year">{film.year}</div>
            </div>
            {film.match_count && (
              <div className="rating" style={{ color: '#34d399' }}>
                {film.match_count} match
              </div>
            )}
          </motion.div>
        ))}
      </motion.div>
    </ScreenWrapper>
  )
}
