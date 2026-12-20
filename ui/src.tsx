import React, { useState, useEffect } from "react";
import { createRoot } from "react-dom/client";
import "./style.css";

type Job = {
  id: string;
  created: string;
  project: string;
  status: string;
  events: string[];
  error?: string;
  report?: Record<string, any>;
};
const pages = ["Overview", "New analysis", "Reports", "Settings"];
const icons = [
  "M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z",
  "M12 4v16 M4 12h16",
  "M5 2h10l4 4v16H5z M9 11h6 M9 16h6",
  "M3 7h7m4 0h7M3 17h11m4 0h3 M10 5h4v4h-4z M14 15h4v4h-4z",
];
function Icon({ i }: { i: number }) {
  return (
    <svg
      width="18"
      height="18"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.7"
      strokeLinejoin="round"
    >
      <path d={icons[i]} />
    </svg>
  );
}
const name = (j: Job) =>
  j.project === "weak"
    ? "Weak security tests"
    : j.project === "strong"
      ? "Strong security tests"
      : j.project;
const pct = (score?: number) => (score == null ? "—" : score + "%");
function Links({ j }: { j: Job }) {
  return (
    <div className="links">
      {j.report &&
        ["json", "html", ...(j.report.validated ? ["py"] : [])].map((k) => (
          <a key={k} href={"/api/jobs/" + j.id + "/download/" + k}>
            {k === "py" ? "↓ Test.py" : "↓ " + k.toUpperCase()}
          </a>
        ))}
    </div>
  );
}
function App() {
  const [page, go] = useState(0),
    [jobs, set] = useState<Job[]>([]),
    [id, select] = useState(""),
    [err, error] = useState(""),
    [project, pick] = useState("weak"),
    [file, upload] = useState<File>(),
    [online, connect] = useState(false);
  const [opts, change] = useState(() =>
    JSON.parse(
      localStorage.limits ||
        '{"timeout":45,"memory":512,"cpu":1,"generate":true}',
    ),
  );
  const refresh = async () => {
    try {
      let res = await fetch("/api/jobs");
      if (!res.ok) throw Error();
      set(await res.json());
      connect(true);
    } catch {
      connect(false);
    }
  };
  const [llm,provider]=useState(false)
  useEffect(() => {
    fetch("/api/health").then(r=>r.json()).then(x=>provider(x.llm)).catch(()=>provider(false))
    refresh();
    let t = setInterval(refresh, 1500);
    return () => clearInterval(t);
  }, []);
  function open(key: string) {
    select(key);
    go(4);
  }
  async function post(cancel = false) {
    try {
      error("");
      let zip = project === "zip";
      let res = await fetch(
        cancel
          ? "/api/jobs/" + id + "/cancel"
          : zip
            ? "/api/upload"
            : "/api/jobs",
        {
          method: "POST",
          headers: {
            "Content-Type": zip ? "application/zip" : "application/json",
          },
          body: cancel
            ? undefined
            : zip
              ? file
              : JSON.stringify({ ...opts, project }),
        },
      );
      let body = await res.json();
      if (!res.ok) throw Error(JSON.stringify(body.detail));
      await refresh();
      if (!cancel) open(body.id);
    } catch (e) {
      error(String(e));
    }
  }
  const j = jobs.find((x) => x.id === id),
    r = j?.report,
    latest = jobs.find((x) => x.report?.score != null),
    valid = jobs.filter((x) => x.report?.score != null),
    surv = valid.filter((x) => x.report?.classification === "SURVIVED").length;
  const settings = (
    <section>
      <h2>Execution limits</h2>
      <div className="grid">
        {[
          ["timeout", "Timeout (s)", 5, 120],
          ["memory", "Memory (MB)", 320, 1024],
          ["cpu", "CPU cores", 0.5, 2],
        ].map(([key, label, min, max]) => (
          <label key={key}>
            {label}
            <input
              type="number"
              min={min}
              max={max}
              step={key === "cpu" ? 0.5 : 1}
              value={opts[key]}
              onChange={(e) =>
                change({ ...opts, [key]: Number(e.target.value) })
              }
            />
          </label>
        ))}
      </div>
      <label>
        <input
          type="checkbox"
          checked={opts.generate}
          onChange={(e) => change({ ...opts, generate: e.target.checked })}
        />{" "}
        Generate regression tests
      </label>
      <label>Generation mode　<select disabled={!opts.generate} value={opts.mode||"template"} onChange={e=>change({...opts,mode:e.target.value})}>
        <option value="template">Template</option>
        <option value="llm" disabled={!llm}>LLM-assisted template</option>
      </select></label>
      <p>1 mutation per demo · 64 processes · LLM {llm?"configured":"disabled"}</p>
    </section>
  );
  return (
    <>
      <aside>
        <strong>
          <b>◈</b> Tenant Lab
        </strong>
        <small>WORKSPACE</small>
        {pages.map((x, i) => (
          <button
            key={i}
            className={page === i ? "on" : ""}
            onClick={() => {
              go(i);
              error("");
            }}
          >
            <Icon i={i} />
            {x}
          </button>
        ))}
        <footer>
          {online ? "🟢  API connected" : "API offline"}
          <p>Local workspace</p>
        </footer>
      </aside>
      <main>
        <header>
          AI Tenant Isolation Tester　 /　 {pages[page] || "Analysis"}
          <a href="/docs">API docs ↗</a>
        </header>
        <article>
          <div className="row">
            <h1>{page === 4 && j ? name(j) : pages[page]}</h1>
            {page === 0 && (
              <button onClick={() => go(1)}>＋ New analysis</button>
            )}
          </div>
          {err && <pre>{err}</pre>}
          {page === 0 && (
            <>
              <p>Tenant read isolation · Last 100 analyses</p>
              <div className="grid">
                <section className="score">
                  <small>LATEST SCORE</small>
                  <strong>{pct(latest?.report?.score)}</strong>
                  {latest ? name(latest) : "No evaluated runs"}
                  <div className="bar">
                    <div
                      style={{ width: (latest?.report?.score || 0) + "%" }}
                    />
                  </div>
                </section>
                {["Analyses", "Evaluated", "Survived", "Validated tests"].map(
                  (x, i) => (
                    <section key={x}>
                      <small>{x.toUpperCase()}</small>
                      <strong style={{ color: i === 2 ? "#ffc174" : "" }}>
                        {
                          [
                            jobs.length,
                            valid.length,
                            surv,
                            valid.filter((x) => x.report?.validated).length,
                          ][i]
                        }
                      </strong>
                    </section>
                  ),
                )}
              </div>
            </>
          )}
          {(page === 0 || page === 2) && (
            <section>
              <h2>{page === 0 ? "Recent analyses" : "Download reports"}</h2>
              {!jobs.length && (
                <p>Start a demo to see execution evidence here.</p>
              )}
              {jobs.slice(0, page === 0 ? 8 : 100).map((x) => (
                <div className="entry" key={x.id}>
                  <button onClick={() => open(x.id)}>
                    {name(x)}
                    <small>
                      {new Date(x.created).toLocaleString()} ·{" "}
                      {x.id.slice(0, 8)}
                    </small>
                  </button>
                  <span className={x.report?.classification}>
                    {x.report?.classification || x.status}
                  </span>
                  <code>{pct(x.report?.score)}</code>
                  {page === 2 ? (
                    <Links j={x} />
                  ) : (
                    <button onClick={() => open(x.id)}>View →</button>
                  )}
                </div>
              ))}
            </section>
          )}
          {page === 0 && (
            <p>
              Score measures selected test coverage. It does not establish
              application security.
            </p>
          )}
          {page === 1 && (
            <form
              onSubmit={(e) => {
                e.preventDefault();
                post();
              }}
            >
              <section>
                <h2>Project</h2>
                {[
                  "Weak security tests",
                  "Strong security tests",
                  "Authorized ZIP · static inventory only",
                ].map((x, i) => (
                  <label key={x}>
                    <input
                      type="radio"
                      checked={project === ["weak", "strong", "zip"][i]}
                      onChange={() => pick(["weak", "strong", "zip"][i])}
                    />
                    {x}
                  </label>
                ))}
                {project === "zip" && (
                  <input
                    type="file"
                    accept=".zip"
                    required
                    onChange={(e) => upload(e.target.files?.[0])}
                  />
                )}
              </section>
              {project !== "zip" && settings}
              <button>Start analysis →</button>
            </form>
          )}
          {page === 3 && (
            <form
              onSubmit={(e) => {
                e.preventDefault();
                localStorage.limits = JSON.stringify(opts);
                go(0);
              }}
            >
              {settings}
              <button>Save defaults</button>
            </form>
          )}
          {page === 4 && j && (
            <>
              <p>
                {j.id} · {j.status}
              </p>
              <section>
                {j.events.join("　→　 ")}
                {["pending", "running"].includes(j.status) && (
                  <button onClick={() => post(true)}>Cancel</button>
                )}
                {j.error}
              </section>
              {r && (
                <>
                  <section>
                    <Links j={j} />
                    <h2>
                      {r.classification}　{pct(r.score)}
                    </h2>
                    {r.recommendation}
                    <p>
                      {r.scope} ·{" "}
                      {r.validated
                        ? "Regression validated"
                        : r.validation
                          ? "Validation failed"
                          : "No validated test"}
                    </p>
                  </section>
                  {Object.entries(r)
                    .filter(
                      ([k, v]) =>
                        (typeof v === "object" && v) ||
                        ["test", "diff"].includes(k),
                    )
                    .map(([k, v]) => (
                      <section key={k}>
                        <h2>{k}</h2>
                        <pre>
                          {typeof v === "string"
                            ? v
                            : JSON.stringify(v, null, 2).replaceAll(
                                "\\n",
                                "\n",
                              )}
                        </pre>
                      </section>
                    ))}
                </>
              )}
            </>
          )}
        </article>
      </main>
    </>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
