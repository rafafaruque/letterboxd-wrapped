import { useState } from "react";
import { Films, Ranking, Section } from "./Editorial";
export default function Annual({ data, onReset }) {
  const {
    stats: s,
    username,
    year,
    warnings = [],
    recommendations = [],
  } = data;
  const [copyMessage, setCopyMessage] = useState("");
  const hours = s.runtime_coverage ? s.total_hours : "—";
  const summary = `@${username}’s ${year} in film\n${s.total_films} watches · ${hours} known hours · ${s.average_rating ?? "unrated"} average stars\nGenres: ${
    (s.top_genres || [])
      .slice(0, 3)
      .map(([name]) => name)
      .join(", ") || "unavailable"
  }\nFavorites: ${(s.highest_rated || []).map((f) => f.title).join(", ") || "unrated"}\nLetterboxd Wrapped · by rafa`;
  async function copy() {
    try {
      await navigator.clipboard.writeText(summary);
      setCopyMessage("Summary copied.");
    } catch {
      setCopyMessage(
        "Clipboard unavailable. Select and copy the summary below.",
      );
    }
  }
  const distribution = Object.entries(s.rating_distribution || {});
  const max = Math.max(...distribution.map(([, n]) => n), 1);
  return (
    <main id="main" className="annual">
      <nav className="contents" aria-label="Annual sections">
        <span className="eyebrow">{year} in film</span>
        <a href="#favorites">Favorites</a>
        <a href="#genres">Genres</a>
        <a href="#credits">People</a>
        <a href="#discoveries">Discoveries</a>
        <a href="#wrap">Your summary ↗</a>
      </nav>
      <section className="annual-opening" aria-label="Your year in film">
        <div className="opening-copy">
          <h1>
            <span className="username">{username}’s</span>
            <br />
            <em>year in film.</em>
          </h1>
          <p className="opening-summary">
            {s.total_films} watches in {year}.
          </p>
        </div>
        {s.highest_rated?.length > 0 && (
          <div
            className="opening-posters"
            aria-label="A selection of your highest-rated films"
          >
            <Films films={s.highest_rated.slice(0, 3)} />
          </div>
        )}
      </section>
      {warnings.length > 0 && (
        <aside className="data-note" aria-label="Data coverage">
          {warnings.map((w) => (
            <p key={w}>{w}</p>
          ))}
        </aside>
      )}
      <Section
        id="numbers"
        title="Your year in numbers"
        subtitle="Each diary entry counts as one watch."
      >
        <dl className="numbers">
          {[
            [s.total_films, "Films watched"],
            [hours, "Known hours"],
            [
              s.average_rating == null ? (
                "—"
              ) : (
                <>
                  {s.average_rating}
                  <span className="stat-unit">★</span>
                </>
              ),
              "Average rating",
            ],
            [s.rewatches, "Rewatches"],
          ].map(([value, label]) => (
            <div key={label}>
              <dt>{label}</dt>
              <dd>{value}</dd>
            </div>
          ))}
        </dl>
        <p className="note">
          {s.unique_films} unique films · {s.rated_films} rated watches ·
          runtime known for {s.runtime_coverage} / {s.total_films} watches.
        </p>
      </Section>
      <Section
        id="favorites"
        title="Highest-rated films"
        subtitle="Each film appears once, with its latest rating this year."
      >
        <Films films={s.highest_rated} />
      </Section>
      <Section
        id="lowest-rated"
        title="Lowest-rated films"
        subtitle="Each film appears once, with its latest rating this year."
      >
        <Films films={s.lowest_rated} />
      </Section>
      <Section
        id="genres"
        title="Genres"
        subtitle="Genres as a share of watches with known genres. A film can belong to more than one."
      >
        <div className="genre-layout">
          <div className="genre-pull">
            <span className="eyebrow">Most watched</span>
            <p>{s.top_genres?.[0]?.[0] || "Not available"}</p>
            <small>
              Genre data for {s.genre_coverage} / {s.total_films} watches.
            </small>
          </div>
          <Ranking items={s.top_genres} denominator={s.genre_coverage || 1} />
        </div>
      </Section>
      <Section
        id="credits"
        title="Directors & cast"
        subtitle="Your most-watched filmmakers and cast. Counts include repeat watches."
      >
        <div className="people-columns">
          <div>
            <h3 className="column-title">Directors</h3>
            <Ranking items={s.top_directors} films={s.director_films} />
          </div>
          <div>
            <h3 className="column-title">Top-billed cast</h3>
            <Ranking items={s.top_actors} />
          </div>
        </div>
      </Section>
      <Section
        id="decades"
        title="Release decades"
        subtitle="The release years of the films you watched."
      >
        <Ranking
          items={Object.entries(s.decade_breakdown || {}).map(
            ([decade, count]) => [`${decade}s`, count],
          )}
          denominator={
            Object.values(s.decade_breakdown || {}).reduce(
              (a, b) => a + b,
              0,
            ) || 1
          }
        />
      </Section>
      <Section
        id="ratings"
        title="Your ratings"
        subtitle={`${s.rated_films} rated watches. Unrated films are excluded.`}
      >
        {s.rated_films ? (
          <div className="rating-chart">
            {distribution.map(([rating, count]) => (
              <div
                className="rating-column"
                key={rating}
                role="img"
                aria-label={`${rating} stars: ${count} ${count === 1 ? "watch" : "watches"}`}
              >
                <span>{count}</span>
                <div className="rating-track">
                  <div style={{ height: `${(count / max) * 100}%` }} />
                </div>
                <strong>{rating}</strong>
              </div>
            ))}
          </div>
        ) : (
          <p className="empty">No ratings logged in this year’s diary.</p>
        )}
      </Section>
      <Section
        id="taste"
        title="Recurring themes"
        subtitle="Keywords from matched films, counted across your watches."
      >
        {s.top_themes?.length ? (
          <ul className="keywords">
            {s.top_themes.map(([name, count]) => (
              <li key={name}>
                {name}
                <sup>{count}</sup>
              </li>
            ))}
          </ul>
        ) : (
          <p className="empty">No keywords available for your matched films.</p>
        )}
      </Section>
      <Section
        id="discoveries"
        title="Watch next"
        subtitle="Recommendations from your highly rated films. Titles already in your diary are excluded."
      >
        <Films
          films={recommendations}
          empty="No recommendations available from your rated, matched films."
        />
      </Section>
      <Section id="wrap" title="Your summary" className="share-section">
        <div className="share-card">
          <span className="eyebrow">Letterboxd Wrapped · {year}</span>
          <h3>
            @{username}
            <br />
            <em>A year in film.</em>
          </h3>
          <p className="share-stat">
            {s.total_films}
            <span>Watches</span>
            <b> / </b>
            {hours}
            <span>Known hours</span>
          </p>
          <p>
            {(s.top_genres || [])
              .slice(0, 3)
              .map(([name]) => name)
              .join(" · ") || ""}
          </p>
          <p className="share-favorites">
            {(s.highest_rated || [])
              .slice(0, 3)
              .map((f) => f.title)
              .join(" / ")}
          </p>
        </div>
        <div className="share-actions">
          <button onClick={copy}>Copy summary ↗</button>
          <button className="secondary" onClick={onReset}>
            Start over ←
          </button>
        </div>
        <p role="status">{copyMessage}</p>
        {copyMessage.startsWith("Clipboard") && (
          <textarea
            aria-label="Summary to copy"
            readOnly
            value={summary}
            rows={7}
          />
        )}
      </Section>
    </main>
  );
}
