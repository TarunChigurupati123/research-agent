export default function ConflictPanel({ conflicts }) {
  if (!conflicts.length) {
    return (
      <div className="no-conflicts">
        <span className="check">✓</span>
        <p>No contradictions surfaced across the gathered sources.</p>
      </div>
    );
  }

  return (
    <div className="conflicts">
      {conflicts.map((c) => (
        <section key={c.id} className="conflict">
          <h3>{c.topic}</h3>
          {c.description && <p className="desc">{c.description}</p>}
          <div className="positions">
            {c.positions.map((p, i) => (
              <div key={i} className="position">
                <span className="side">{String.fromCharCode(65 + i)}</span>
                <div>
                  <p>{p.claim}</p>
                  <div className="sources">
                    {p.sources.map((s) => (
                      <a key={s} href={s} target="_blank" rel="noreferrer">
                        {new URL(s).hostname.replace(/^www\./, "")}
                      </a>
                    ))}
                  </div>
                </div>
              </div>
            ))}
          </div>
        </section>
      ))}
    </div>
  );
}
