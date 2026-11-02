export default function Loading({ job, onCancel }) {
  const stats = job.preview?.stats;
  return (
    <main id="main" className="developing">
      <h1>
        Developing
        <br />
        <em>your year.</em>
      </h1>
      <div className="progress-heading" aria-hidden="true">
        <span>{job.stage}</span>
        <strong>
          {job.progress == null ? "Reading diary" : `${job.progress}%`}
        </strong>
      </div>
      <progress
        max="100"
        {...(job.progress == null ? {} : { value: job.progress })}
        aria-label="Annual generation progress"
      />
      <div className="progress-detail" role="status" aria-live="polite">
        <span className="visually-hidden">{job.stage}. </span>
        <span>{job.message || "Opening your public diary"}</span>
        {job.total && (
          <span>
            {job.completed || 0} / {job.total} films
          </span>
        )}
      </div>
      <ol className="stages" aria-label="Generation stages">
        {["Reading your diary", "Matching films", "Assembling your year"].map(
          (label, index) => {
            const active =
              job.stage === "matching films"
                ? 1
                : job.stage === "assembling your cut"
                  ? 2
                  : 0;
            return (
              <li
                key={label}
                className={
                  index < active
                    ? "complete"
                    : index === active
                      ? "current"
                      : ""
                }
                aria-current={index === active ? "step" : undefined}
              >
                <span className="stage-marker" aria-hidden="true">
                  {index < active ? "✓" : index + 1}
                </span>
                {label}
              </li>
            );
          },
        )}
      </ol>
      {stats && (
        <div className="preview">
          <span className="eyebrow">Diary statistics · {job.preview.year}</span>
          <p>
            <strong>{stats.total_films}</strong>{" "}
            {stats.total_films === 1 ? "watch" : "watches"}.{" "}
            <strong>{stats.rewatches}</strong>{" "}
            {stats.rewatches === 1 ? "rewatch" : "rewatches"}.{" "}
            <strong>{stats.average_rating ?? "—"}</strong> average stars.
          </p>
          <small>Film details are still being matched.</small>
        </div>
      )}
      <button className="text-button" onClick={onCancel}>
        ← Back to the start
      </button>
      <p className="note">
        You can return to the form while this server run finishes.
      </p>
    </main>
  );
}
