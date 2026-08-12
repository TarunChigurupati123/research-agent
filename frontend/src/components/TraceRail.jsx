const STAGES = [
  ["decompose", "Decompose"],
  ["research", "Research"],
  ["validate", "Validate"],
  ["conflicts", "Conflicts"],
  ["synthesize", "Synthesize"],
];

export default function TraceRail({ trace, status }) {
  const seen = new Set(trace.map((t) => t.node));
  const lastNode = trace.length ? trace[trace.length - 1].node : null;

  return (
    <aside className="trace">
      <h2>Investigation trace</h2>
      <ol className="rail">
        {STAGES.map(([node, label]) => {
          const done =
            seen.has(node) && (status !== "running" || node !== lastNode);
          const active = status === "running" && node === lastNode;
          const state = done ? "done" : active ? "active" : "pending";
          return (
            <li key={node} className={`stage ${state}`}>
              <span className="dot" />
              <span className="label">{label}</span>
            </li>
          );
        })}
      </ol>

      <div className="log">
        {trace.map((t, i) => (
          <div key={i} className="log-line">
            <span className="tick">›</span>
            <span className="msg">{t.label}</span>
            {t.iteration > 0 && <span className="iter">pass {t.iteration}</span>}
            {t.evidence_count > 0 && (
              <span className="ev">{t.evidence_count} claims</span>
            )}
          </div>
        ))}
        {status === "done" && (
          <div className="log-line done-line">
            <span className="tick">✓</span>
            <span className="msg">Investigation complete</span>
          </div>
        )}
      </div>
    </aside>
  );
}
