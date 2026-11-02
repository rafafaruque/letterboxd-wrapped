import { useState } from "react";
import { motion } from "framer-motion";
export function Section({ id, title, subtitle, children, className = "" }) {
  return (
    <motion.section
      id={id}
      aria-labelledby={`${id}-title`}
      className={`annual-section ${className}`}
      initial={{ opacity: 0, y: 12 }}
      whileInView={{ opacity: 1, y: 0 }}
      viewport={{ once: true, amount: 0.05 }}
      transition={{ duration: 0.35 }}
    >
      <header className="section-heading">
        <h2 id={`${id}-title`}>{title}</h2>
        {subtitle && <p>{subtitle}</p>}
      </header>
      {children}
    </motion.section>
  );
}
export function Film({ film }) {
  const [failed, setFailed] = useState(false);
  return (
    <figure className="film">
      <div className="poster">
        {film.poster_url && !failed ? (
          <img
            src={film.poster_url}
            alt={`${film.title} poster`}
            loading="lazy"
            onError={() => setFailed(true)}
          />
        ) : (
          <div className="poster-placeholder">
            <span className="missing-poster-mark" aria-hidden="true">
              —
            </span>
            <span>Poster unavailable</span>
            <small>{film.title}</small>
          </div>
        )}
      </div>
      <figcaption>
        <h3>{film.title}</h3>
        <div className="film-meta">
          <span>{film.year || "Year unknown"}</span>
          {film.rating != null && (
            <span className="stars">{film.rating} ★</span>
          )}
        </div>
        {film.reason && <p>{film.reason}</p>}
      </figcaption>
    </figure>
  );
}
export function Films({
  films = [],
  empty = "No rated films in this year’s diary.",
}) {
  return films.length ? (
    <div className="contact-sheet">
      {films.map((film, i) => (
        <Film key={`${film.id || film.title}-${film.year}-${i}`} film={film} />
      ))}
    </div>
  ) : (
    <p className="empty">{empty}</p>
  );
}
export function Ranking({ items = [], denominator, films }) {
  const max = Math.max(...items.map(([, count]) => count), 1);
  return items.length ? (
    <ol className="ranking">
      {items.map(([name, count], i) => (
        <li key={name}>
          <span className="rank-index">{String(i + 1).padStart(2, "0")}</span>
          <div className="rank-body">
            <div className="rank-top">
              <span>{name}</span>
              <small>
                {count}{" "}
                {denominator
                  ? `· ${Math.round((count / denominator) * 100)}%`
                  : count === 1
                    ? "watch"
                    : "watches"}
              </small>
            </div>
            {denominator ? (
              <div className="rank-track">
                <div style={{ width: `${(count / max) * 100}%` }} />
              </div>
            ) : (
              films?.[name] && <p className="note">{films[name].join(" / ")}</p>
            )}
          </div>
        </li>
      ))}
    </ol>
  ) : (
    <p className="empty">No matched film data available for this section.</p>
  );
}
