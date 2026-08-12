import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

function credClass(c) {
  if (c >= 0.8) return "high";
  if (c >= 0.55) return "mod";
  return "low";
}

export default function Report({ report, citations }) {
  // The report already contains a "## References" section; we also render a
  // structured source ledger with credibility badges for quick scanning.
  return (
    <article className="report">
      <div className="prose">
        <ReactMarkdown remarkPlugins={[remarkGfm]}>{report}</ReactMarkdown>
      </div>

      {citations?.length > 0 && (
        <aside className="ledger">
          <h3>Source ledger</h3>
          <ul>
            {citations.map((c) => (
              <li key={c.marker}>
                <span className="marker">{c.marker}</span>
                <a href={c.url} target="_blank" rel="noreferrer">
                  {c.title || c.domain || c.url}
                </a>
                <span className={`cred ${credClass(c.credibility)}`}>
                  {c.credibility.toFixed(2)}
                </span>
              </li>
            ))}
          </ul>
        </aside>
      )}
    </article>
  );
}
