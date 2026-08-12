const BADGE = {
  corroborated: { label: "corroborated", cls: "ok" },
  "single-source": { label: "single source", cls: "warn" },
  disputed: { label: "disputed", cls: "bad" },
  unverified: { label: "unverified", cls: "muted" },
};

export default function EvidencePanel({ evidence, subQuestions }) {
  const byId = Object.fromEntries(subQuestions.map((s) => [s.id, s]));
  const groups = {};
  for (const e of evidence) {
    (groups[e.sub_question_id] ||= []).push(e);
  }

  return (
    <div className="evidence">
      {Object.entries(groups).map(([sqId, items]) => (
        <section key={sqId} className="ev-group">
          <h3>
            {byId[sqId]?.question || "Evidence"}
            {byId[sqId]?.origin === "gap-analysis" && (
              <span className="origin">follow-up</span>
            )}
          </h3>
          <ul>
            {items.map((e) => {
              const b = BADGE[e.verification] || BADGE.unverified;
              return (
                <li key={e.id} className="ev-item">
                  <div className="ev-claim">{e.claim}</div>
                  <div className="ev-meta">
                    <span className={`badge ${b.cls}`}>{b.label}</span>
                    <span className="conf">conf {e.confidence.toFixed(2)}</span>
                    <a
                      className="src"
                      href={e.source.url}
                      target="_blank"
                      rel="noreferrer"
                    >
                      {e.source.domain || "source"}
                    </a>
                  </div>
                </li>
              );
            })}
          </ul>
        </section>
      ))}
    </div>
  );
}
