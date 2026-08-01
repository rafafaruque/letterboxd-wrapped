import { motion } from 'framer-motion'

export default function ScreenWrapper({ children, title, subtitle }) {
  return (
    <motion.div
      className="screen"
      initial={{ opacity: 0, x: 100 }}
      animate={{ opacity: 1, x: 0 }}
      exit={{ opacity: 0, x: -100 }}
      transition={{ duration: 0.5 }}
    >
      <div className="screen-content">
        {title && (
          <motion.div
            className="screen-header"
            initial={{ opacity: 0, y: -20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.2 }}
          >
            <h2>{title}</h2>
            {subtitle && <p className="subtitle">{subtitle}</p>}
          </motion.div>
        )}
        <motion.div
          className="screen-body"
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          transition={{ delay: 0.3 }}
        >
          {children}
        </motion.div>
      </div>
    </motion.div>
  )
}
