import { useState } from "react";
const currentYear = new Date().getFullYear();
export default function Home({ onSubmit, error, initialInput }) {
  const [username, setUsername] = useState(initialInput?.username || "");
  const [year, setYear] = useState(initialInput?.year || currentYear);
  const [validation, setValidation] = useState("");
  function submit(event) {
    event.preventDefault();
    if (!/^[A-Za-z0-9_-]{1,40}$/.test(username.trim())) {
      setValidation("Enter your username, rather than a profile URL.");
      return;
    }
    setValidation("");
    onSubmit(username.trim(), year);
  }
  return (
    <main id="main" className="landing">
      <div className="landing-copy">
        <h1>See your year through the films you watched.</h1>
        <p className="lede">
          Turn your Letterboxd diary into a visual yearly recap.
        </p>
        <form onSubmit={submit} className="entry-form">
          <div className="year-field">
            <label htmlFor="year">Year</label>
            <select
              id="year"
              value={year}
              onChange={(e) => setYear(Number(e.target.value))}
            >
              {Array.from(
                { length: currentYear - 1899 },
                (_, i) => currentYear - i,
              ).map((y) => (
                <option key={y}>{y}</option>
              ))}
            </select>
          </div>
          <label htmlFor="username" className="visually-hidden">
            Letterboxd username
          </label>
          <div className="input-row">
            <span aria-hidden="true">@</span>
            <input
              id="username"
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              placeholder="your_username"
              autoComplete="off"
              autoCapitalize="none"
              spellCheck="false"
              required
              maxLength={40}
              aria-describedby="username-note form-error"
              aria-invalid={Boolean(validation || error)}
            />
            <button type="submit">
              Create my wrapped <span>↗</span>
            </button>
          </div>
          <p id="username-note" className="note">
            Enter a public Letterboxd username.
          </p>
          <div id="form-error" role="alert">
            {(validation || error) && (
              <p className="error-message">{validation || error}</p>
            )}
          </div>
        </form>
      </div>
    </main>
  );
}
