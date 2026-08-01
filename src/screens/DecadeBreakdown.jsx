import { motion } from 'framer-motion'
import ScreenWrapper from './ScreenWrapper'
import './screens.css'

const barVariants = {
  hidden: { scaleY: 0 },
  show: (i) => ({
    scaleY: 1,
    transition: { delay: 0.3 + i * 0.1, duration: 0.6 },
  }),
}

export default function DecadeBreakdown({ data }) {
  const { stats } = data
  const decades = Object.entries(stats.decade_breakdown).map(([decade, count]) => ({
    decade: `${decade}s`,
    count,
  }))

  const maxCount = Math.max(...decades.map((d) => d.count), 1)

  return (
    <ScreenWrapper title="By Decade" subtitle="When your movies came from">
      <motion.div
        className="decade-chart"
        initial="hidden"
        animate="show"
        style={{ display: 'flex', alignItems: 'flex-end', justifyContent: 'center', gap: '1.5rem', height: '300px' }}
      >
        {decades.map((item, i) => (
          <motion.div
            key={item.decade}
            custom={i}
            variants={barVariants}
            className="decade-bar"
            style={{
              flex: 1,
              maxWidth: '80px',
              height: `${(item.count / maxCount) * 100}%`,
              background: 'linear-gradient(180deg, #60a5fa 0%, #c084fc 100%)',
              borderRadius: '0.5rem 0.5rem 0 0',
              position: 'relative',
              minHeight: '20px',
            }}
          >
            <motion.div
              className="decade-label"
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              transition={{ delay: 0.3 + i * 0.1 + 0.4 }}
              style={{
                position: 'absolute',
                bottom: '-2rem',
                left: '50%',
                transform: 'translateX(-50%)',
                fontSize: '0.875rem',
                fontWeight: 600,
                whiteSpace: 'nowrap',
              }}
            >
              {item.decade}
            </motion.div>
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              transition={{ delay: 0.3 + i * 0.1 + 0.5 }}
              style={{
                position: 'absolute',
                top: '-2rem',
                left: '50%',
                transform: 'translateX(-50%)',
                fontSize: '1rem',
                fontWeight: 700,
                color: '#60a5fa',
              }}
            >
              {item.count}
            </motion.div>
          </motion.div>
        ))}
      </motion.div>
    </ScreenWrapper>
  )
}
