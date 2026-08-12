import { useRef, useState } from "react";
import { streamResearch } from "./api.js";
import TraceRail from "./components/TraceRail.jsx";
import Report from "./components/Report.jsx";
import EvidencePanel from "./components/EvidencePanel.jsx";
import ConflictPanel from "./components/ConflictPanel.jsx";

const EXAMPLES = [
  "What are the real-world efficacy and safety trade-offs of GLP-1 drugs for weight loss?",
  "Is nuclear power cost-competitive with solar and wind in 2025?",
  "How reliable are current estimates of remote work's effect on productivity?",
];

export default function App() {
  const [query, setQuery] = useState("");
  const [status, setStatus] = useState("idle"); // idle | running | done | error
  const [trace, setTrace] = useState([]);
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");
  const [tab, setTab] = useState("report"); // report | evidence | conflicts
  const esRef = useRef(null);

  function run(q) {
    const question = (q ?? query).trim();
    if (!question || status === "running") return;
    setQuery(question);
    setStatus("running");
    setTrace([]);
    setResult(null);
    setError("");
    setTab("report");

    esRef.current = streamResearch(question, {
      onProgress: (evt) =>
        setTrace((t) => [...t, { ...evt, at: Date.now() }]),
      onResult: (res) => {
        setResult(res);
        setStatus("done");
      },
      onError: (detail) => {
        setError(detail);
        setStatus("error");
      },
    });
  }

  return (
    <div className="app">
      <header className="masthead">
        <div className="mark">
          <span className="glyph">¶</span>
          <div>
            <h1>Inquiry</h1>
            <p>Autonomous research agent — decompose, corroborate, cite.</p>
          </div>
        </div>
        <div className="pipeline-note">
          decompose → research → validate → conflicts → synthesize
        </div>
      </header>

      <section className="ask">
        <textarea
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter" && (e.metaKey || e.ctrlKey)) run();
          }}
          placeholder="Pose a complex question worth investigating…"
          rows={3}
        />
        <div className="ask-row">
          <div className="examples">
            {EXAMPLES.map((ex) => (
              <button key={ex} className="chip" onClick={() => run(ex)}>
                {ex.length > 46 ? ex.slice(0, 46) + "…" : ex}
              </button>
            ))}
          </div>
          <button
            className="investigate"
            onClick={() => run()}
            disabled={status === "running"}
          >
            {status === "running" ? "Investigating…" : "Investigate"}
            <span className="kbd">⌘↵</span>
          </button>
        </div>
      </section>

      {(status !== "idle") && (
        <div className="workspace">
          <TraceRail trace={trace} status={status} />

          <main className="findings">
            {error && <div className="banner error">{error}</div>}

            {result && (
              <>
                <div className="tabs">
                  <button
                    className={tab === "report" ? "on" : ""}
                    onClick={() => setTab("report")}
                  >
                    Report
                  </button>
                  <button
                    className={tab === "evidence" ? "on" : ""}
                    onClick={() => setTab("evidence")}
                  >
                    Evidence <span className="count">{result.evidence.length}</span>
                  </button>
                  <button
                    className={tab === "conflicts" ? "on" : ""}
                    onClick={() => setTab("conflicts")}
                  >
                    Conflicts{" "}
                    <span className="count warn">{result.conflicts.length}</span>
                  </button>
                </div>

                {tab === "report" && (
                  <Report report={result.report} citations={result.citations} />
                )}
                {tab === "evidence" && (
                  <EvidencePanel
                    evidence={result.evidence}
                    subQuestions={result.sub_questions}
                  />
                )}
                {tab === "conflicts" && (
                  <ConflictPanel conflicts={result.conflicts} />
                )}
              </>
            )}

            {!result && !error && (
              <div className="working">
                <div className="pulse" />
                <p>
                  Working through the question. Sub-questions are researched
                  across sources, then cross-checked before the report is
                  written.
                </p>
              </div>
            )}
          </main>
        </div>
      )}
    </div>
  );
}
