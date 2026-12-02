import { useEffect, useState } from "react";

const navigation = [
  { label: "Overview", icon: "◫" },
  { label: "Traffic analysis", icon: "⌁" },
  { label: "Threat alerts", icon: "⚑" },
  { label: "Investigations", icon: "⌕" },
  { label: "Explainability", icon: "✳" },
  { label: "Model evaluation", icon: "▥" },
];

function App() {
  const [active, setActive] = useState("Overview");
  const [apiStatus, setApiStatus] = useState("checking");

  useEffect(() => {
    const baseUrl = import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000/api";
    fetch(`${baseUrl}/health/`)
      .then((response) => {
        if (!response.ok) throw new Error("API unavailable");
        return response.json();
      })
      .then(() => setApiStatus("online"))
      .catch(() => setApiStatus("offline"));
  }, []);

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <a className="brand" href="/" aria-label="SentinelAI home">
          <span className="brand-mark">S</span>
          <span>sentinel<span className="brand-light">ai</span><small>NETWORK INTELLIGENCE</small></span>
        </a>

        <div className="workspace-label">WORKSPACE</div>
        <nav className="navigation" aria-label="Main navigation">
          {navigation.map((item) => (
            <button
              className={`nav-item ${active === item.label ? "active" : ""}`}
              key={item.label}
              onClick={() => setActive(item.label)}
              type="button"
            >
              <span className="nav-icon">{item.icon}</span>
              {item.label}
              {item.label === "Threat alerts" && <span className="nav-soon">—</span>}
            </button>
          ))}
        </nav>

        <div className="sidebar-bottom">
          <div className="environment-card">
            <span className="environment-dot" />
            <div><strong>Research environment</strong><small>Benchmark mode</small></div>
          </div>
          <div className="sidebar-foot">SENTINELAI · RESEARCH BUILD</div>
        </div>
      </aside>

      <main className="main-area">
        <header className="topbar">
          <div className="breadcrumb">Workspace <span>/</span> {active}</div>
          <div className="topbar-right">
            <span className={`api-indicator ${apiStatus}`}>
              <i /> API {apiStatus === "checking" ? "checking" : apiStatus}
            </span>
            <div className="user-chip"><span className="user-avatar">R</span><span>Research analyst</span></div>
          </div>
        </header>

        <section className="page-content">
          <div className="eyebrow"><span className="eyebrow-line" /> SECURITY OPERATIONS / RESEARCH</div>
          <div className="page-heading">
            <div>
              <h1>{active === "Overview" ? "Security overview" : active}</h1>
              <p>Explainable network threat detection, built around evidence and analyst review.</p>
            </div>
            <span className="build-tag">EARLY DEVELOPMENT</span>
          </div>

          <div className="welcome-panel">
            <div className="welcome-copy">
              <div className="welcome-kicker">WELCOME TO SENTINELAI</div>
              <h2>Clarity behind<br />every security signal.</h2>
              <p>Analyse network-flow datasets, understand model decisions, and focus investigations on the events that matter.</p>
              <div className="welcome-actions">
                <button className="primary-button" onClick={() => setActive("Traffic analysis")} type="button">Explore traffic analysis <span>↗</span></button>
                <span className="quiet-label">No live network monitoring enabled</span>
              </div>
            </div>
            <div className="signal-visual" aria-hidden="true">
              <div className="signal-ring ring-one" />
              <div className="signal-ring ring-two" />
              <div className="signal-ring ring-three" />
              <div className="signal-core"><span>◎</span></div>
              <span className="signal-point point-one" />
              <span className="signal-point point-two" />
              <span className="signal-point point-three" />
              <span className="signal-caption">MODEL INSIGHT<br /><b>AWAITING DATA</b></span>
            </div>
          </div>

          <div className="section-title-row">
            <div><h3>Platform status</h3><p>Live application readiness, not detection results.</p></div>
            <span className="section-note">SYSTEM CHECK</span>
          </div>

          <div className="status-grid">
            <article className="status-card">
              <div className="status-card-top"><span className="status-icon violet">⌘</span><span className="status-label">API SERVICE</span></div>
              <strong className="status-value">{apiStatus === "online" ? "Connected" : apiStatus === "checking" ? "Checking" : "Offline"}</strong>
              <span className="status-detail">{apiStatus === "online" ? "Django health endpoint responded" : apiStatus === "checking" ? "Contacting local Django service" : "Start the Django backend to connect"}</span>
            </article>
            <article className="status-card">
              <div className="status-card-top"><span className="status-icon blue">▤</span><span className="status-label">DATASETS</span></div>
              <strong className="status-value">Not configured</strong>
              <span className="status-detail">Benchmark data has not been imported</span>
            </article>
            <article className="status-card">
              <div className="status-card-top"><span className="status-icon green">✳</span><span className="status-label">ML MODEL</span></div>
              <strong className="status-value">Not trained</strong>
              <span className="status-detail">No model artefact is registered</span>
            </article>
            <article className="status-card">
              <div className="status-card-top"><span className="status-icon amber">⚑</span><span className="status-label">THREAT ALERTS</span></div>
              <strong className="status-value">No data</strong>
              <span className="status-detail">Alerts appear after a detection run</span>
            </article>
          </div>

          <div className="lower-grid">
            <section className="empty-panel">
              <div className="panel-heading"><div><h3>Detection activity</h3><p>Model activity will appear here after the first run.</p></div><span className="panel-menu">···</span></div>
              <div className="empty-state"><div className="empty-graphic">⌁</div><strong>Waiting for your first dataset</strong><span>Import a supported, labelled CSV dataset to begin the research workflow.</span><button type="button" onClick={() => setActive("Traffic analysis")}>Go to traffic analysis <span>→</span></button></div>
            </section>
            <section className="principle-panel">
              <div className="principle-top"><span className="principle-icon">✳</span><span>OUR PRINCIPLE</span></div>
              <h3>Evidence first.<br />Explanations always.</h3>
              <p>Model predictions are signals for investigation, not proof of malicious activity. Human review remains central to every decision.</p>
              <div className="principle-rule" />
              <div className="principle-foot"><span>01</span> HUMAN-IN-THE-LOOP BY DESIGN</div>
            </section>
          </div>
          <footer className="page-footer"><span>SentinelAI · Research prototype</span><span>DETECTION METRICS WILL BE SHOWN ONLY AFTER VERIFIED EXPERIMENTS</span></footer>
        </section>
      </main>
    </div>
  );
}

export default App;
