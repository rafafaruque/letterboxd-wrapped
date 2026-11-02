import { useEffect, useRef, useState } from "react";
import { MotionConfig } from "framer-motion";
import Home from "./screens/Home";
import Annual from "./components/Annual";
import Loading from "./components/Loading";
import { requestJSON } from "./api";
import { APIError } from "./errors";
import "./App.css";

export default function App() {
  const [data, setData] = useState(null);
  const [job, setJob] = useState(null);
  const [error, setError] = useState("");
  const [lastInput, setLastInput] = useState(null);
  const run = useRef(0);
  useEffect(
    () => () => {
      run.current += 1;
    },
    [],
  );
  const reset = () => {
    run.current += 1;
    setData(null);
    setJob(null);
    setError("");
    setLastInput(null);
    window.scrollTo(0, 0);
  };
  async function submit(username, year) {
    const token = ++run.current;
    setLastInput({ username, year });
    setError("");
    setData(null);
    setJob({ stage: "reading your diary", progress: null });
    try {
      const { job_id } = await requestJSON("/api/wrapped", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ username, year }),
      });
      const started = Date.now();
      while (run.current === token) {
        if (Date.now() - started > 20 * 60 * 1000)
          throw new Error("This run took too long. Please try again.");
        const status = await requestJSON(`/api/wrapped/${job_id}/status`);
        if (run.current !== token) return;
        setJob(status);
        if (status.status === "error") throw new APIError(status.error);
        if (status.status === "complete") {
          const result = await requestJSON(`/api/wrapped/${job_id}`);
          if (run.current === token) {
            setData(result);
            setJob(null);
            window.scrollTo(0, 0);
          }
          return;
        }
        await new Promise((resolve) => setTimeout(resolve, 1000));
      }
    } catch (failure) {
      if (run.current === token) {
        setError(failure.message);
        setJob(null);
      }
    }
  }
  return (
    <MotionConfig reducedMotion="user">
      <div className="app">
        <a className="skip-link" href="#main">
          Skip to content
        </a>
        <header className="masthead">
          <button className="wordmark" onClick={reset}>
            LETTERBOXD WRAPPED<span>YOUR YEAR IN FILM</span>
          </button>
          <div className="dots" aria-hidden="true">
            <b />
            <b />
            <b />
          </div>
        </header>
        {data ? (
          <Annual data={data} onReset={reset} />
        ) : job ? (
          <Loading job={job} onCancel={reset} />
        ) : (
          <Home onSubmit={submit} error={error} initialInput={lastInput} />
        )}
      </div>
    </MotionConfig>
  );
}
