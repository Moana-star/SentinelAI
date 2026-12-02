import { useCallback, useEffect, useState } from "react";

const API_BASE = (import.meta.env.VITE_API_BASE_URL || "http://localhost:8000/api").replace(/\/$/, "");
const navigation = [
  { label: "Overview", icon: "◫" },
  { label: "Datasets", icon: "▤" },
  { label: "Detection runs", icon: "⌁" },
  { label: "Threat alerts", icon: "⚑" },
  { label: "Investigations", icon: "⌕" },
  { label: "Audit trail", icon: "≋" },
  { label: "Explainability", icon: "✳" },
  { label: "Model evaluation", icon: "▥" },
];

function readCookie(name) {
  const prefix = `${name}=`;
  const value = document.cookie.split("; ").find((item) => item.startsWith(prefix));
  return value ? decodeURIComponent(value.slice(prefix.length)) : "";
}

async function ensureCsrf() {
  const response = await fetch(`${API_BASE}/auth/csrf/`, { credentials: "include" });
  if (!response.ok) throw new Error("Could not initialise the secure session. Check the API connection.");
  const data = await response.json();
  return data.csrfToken || readCookie("csrftoken");
}

async function apiRequest(path, options = {}) {
  const method = (options.method || "GET").toUpperCase();
  const headers = { ...(options.headers || {}) };
  if (options.body && !(options.body instanceof FormData)) headers["Content-Type"] = "application/json";
  if (!["GET", "HEAD", "OPTIONS"].includes(method)) {
    const token = readCookie("csrftoken") || await ensureCsrf();
    headers["X-CSRFToken"] = token;
  }
  const response = await fetch(`${API_BASE}${path}`, {
    ...options,
    method,
    headers,
    credentials: "include",
  });
  const data = response.status === 204 ? null : await response.json().catch(() => ({}));
  if (!response.ok) {
    const detail = data?.detail || Object.entries(data || {}).map(([key, value]) => `${key}: ${Array.isArray(value) ? value.join(", ") : value}`).join(" · ");
    throw new Error(detail || `Request failed (${response.status})`);
  }
  return data;
}

function LoginScreen({ onLogin }) {
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function submit(event) {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      await ensureCsrf();
      const user = await apiRequest("/auth/login/", {
        method: "POST",
        body: JSON.stringify({ username, password }),
      });
      onLogin(user);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="auth-screen">
      <form className="auth-card" onSubmit={submit}>
        <a className="brand auth-brand" href="/" aria-label="SentinelAI home">
          <span className="brand-mark">S</span>
          <span>sentinel<span className="brand-light">ai</span><small>NETWORK INTELLIGENCE</small></span>
        </a>
        <div className="eyebrow"><span className="eyebrow-line" /> SECURE ANALYST WORKSPACE</div>
        <h1>Welcome back.</h1>
        <p>Sign in with your SentinelAI account to access authorised research workflows.</p>
        {error && <div className="notice error-notice" role="alert">{error}</div>}
        <label>Username<input autoComplete="username" value={username} onChange={(event) => setUsername(event.target.value)} required /></label>
        <label>Password<input type="password" autoComplete="current-password" value={password} onChange={(event) => setPassword(event.target.value)} required /></label>
        <button className="primary-button full-button" disabled={busy} type="submit">{busy ? "Signing in…" : "Sign in securely"} <span>→</span></button>
        <div className="auth-foot">Access is managed by your SentinelAI administrator.</div>
      </form>
    </main>
  );
}

function MetricCard({ label, value, detail, tone = "violet" }) {
  return <article className="status-card">
    <div className="status-card-top"><span className={`status-icon ${tone}`}>◈</span><span className="status-label">{label}</span></div>
    <strong className="status-value">{value ?? "—"}</strong>
    <span className="status-detail">{detail}</span>
  </article>;
}

function EmptyState({ title, detail }) {
  return <div className="table-empty"><div className="empty-graphic">⌁</div><strong>{title}</strong><span>{detail}</span></div>;
}

function DataTable({ columns, rows, emptyTitle = "Nothing here yet", emptyDetail = "Records will appear when the workflow has data." }) {
  if (!rows?.length) return <EmptyState title={emptyTitle} detail={emptyDetail} />;
  return <div className="table-wrap"><table><thead><tr>{columns.map((column) => <th key={column.key}>{column.label}</th>)}</tr></thead><tbody>
    {rows.map((row) => <tr key={row.id}>{columns.map((column) => <td key={column.key}>{column.render ? column.render(row) : (row[column.key] ?? "—")}</td>)}</tr>)}
  </tbody></table></div>;
}

function App() {
  const [active, setActive] = useState("Overview");
  const [user, setUser] = useState(null);
  const [authReady, setAuthReady] = useState(false);
  const [apiStatus, setApiStatus] = useState("checking");
  const [overview, setOverview] = useState(null);
  const [datasets, setDatasets] = useState([]);
  const [runs, setRuns] = useState([]);
  const [alerts, setAlerts] = useState([]);
  const [investigations, setInvestigations] = useState([]);
  const [auditEvents, setAuditEvents] = useState([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [datasetForm, setDatasetForm] = useState({ name: "", source: "CICIDS2017", target_column: "Label", notes: "" });
  const [datasetFile, setDatasetFile] = useState(null);
  const [runForm, setRunForm] = useState({ dataset: "", model_version: "baseline-random-forest-v1" });
  const [investigationForm, setInvestigationForm] = useState({ alert: "", notes: "" });

  const loadWorkspace = useCallback(async () => {
    if (!user) return;
    setError("");
    try {
      if (active === "Overview") {
        const data = await apiRequest("/overview/");
        setOverview(data);
      } else if (active === "Datasets") {
        const data = await apiRequest("/datasets/");
        setDatasets(data.results || data);
      } else if (active === "Detection runs") {
        const data = await apiRequest("/runs/");
        setRuns(data.results || data);
        const ds = await apiRequest("/datasets/");
        setDatasets(ds.results || ds);
      } else if (active === "Threat alerts") {
        const data = await apiRequest("/alerts/");
        setAlerts(data.results || data);
      } else if (active === "Investigations") {
        const data = await apiRequest("/investigations/");
        setInvestigations(data.results || data);
        const alertData = await apiRequest("/alerts/");
        setAlerts(alertData.results || alertData);
      } else if (active === "Audit trail") {
        const data = await apiRequest("/audit-events/");
        setAuditEvents(data.results || data);
      }
      setApiStatus("online");
    } catch (err) {
      setError(err.message);
      setApiStatus("offline");
    }
  }, [active, user]);

  useEffect(() => {
    let mounted = true;
    (async () => {
      try {
        await ensureCsrf();
        const session = await apiRequest("/auth/session/");
        if (mounted && session.authenticated) setUser(session);
        setApiStatus("online");
      } catch {
        if (mounted) setApiStatus("offline");
      } finally {
        if (mounted) setAuthReady(true);
      }
    })();
    return () => { mounted = false; };
  }, []);

  useEffect(() => {
    loadWorkspace();
  }, [loadWorkspace]);

  async function submitDataset(event) {
    event.preventDefault();
    setBusy(true); setError(""); setNotice("");
    try {
      if (!datasetFile) throw new Error("Choose a labelled CSV file before uploading.");
      const payload = new FormData();
      payload.append("file", datasetFile);
      payload.append("name", datasetForm.name);
      payload.append("source", datasetForm.source);
      payload.append("target_column", datasetForm.target_column);
      payload.append("notes", datasetForm.notes);
      await apiRequest("/datasets/upload/", { method: "POST", body: payload });
      setDatasetForm({ name: "", source: "CICIDS2017", target_column: "Label", notes: "" });
      setDatasetFile(null);
      setNotice("CSV uploaded and inspected. Structural and target-label checks are complete; feature leakage review is still required.");
      await loadWorkspace();
    } catch (err) { setError(err.message); }
    finally { setBusy(false); }
  }

  async function submitRun(event) {
    event.preventDefault();
    setBusy(true); setError(""); setNotice("");
    try {
      await apiRequest("/runs/", { method: "POST", body: JSON.stringify(runForm) });
      setNotice("Detection run queued as a record. Model execution is not connected yet.");
      await loadWorkspace();
    } catch (err) { setError(err.message); }
    finally { setBusy(false); }
  }

  async function updateAlert(alert, status) {
    setBusy(true); setError(""); setNotice("");
    try {
      await apiRequest(`/alerts/${alert.id}/`, { method: "PATCH", body: JSON.stringify({ status }) });
      setNotice(`Alert status updated to ${status.replace("_", " ")}.`);
      await loadWorkspace();
    } catch (err) { setError(err.message); }
    finally { setBusy(false); }
  }

  async function submitInvestigation(event) {
    event.preventDefault();
    setBusy(true); setError(""); setNotice("");
    try {
      await apiRequest("/investigations/", { method: "POST", body: JSON.stringify(investigationForm) });
      setInvestigationForm({ alert: "", notes: "" });
      setNotice("Investigation opened and recorded in the audit trail.");
      await loadWorkspace();
    } catch (err) { setError(err.message); }
    finally { setBusy(false); }
  }

  async function updateInvestigation(item, status, outcome) {
    setBusy(true); setError(""); setNotice("");
    try {
      await apiRequest(`/investigations/${item.id}/`, { method: "PATCH", body: JSON.stringify({ status, outcome }) });
      setNotice("Investigation updated.");
      await loadWorkspace();
    } catch (err) { setError(err.message); }
    finally { setBusy(false); }
  }

  async function signOut() {
    try {
      await apiRequest("/auth/logout/", { method: "POST", body: "{}" });
    } catch (err) {
      setError(err.message);
      return;
    }
    setUser(null); setOverview(null); setNotice(""); setError("");
  }

  if (!authReady) return <main className="auth-screen"><div className="auth-loading">Connecting to SentinelAI securely…</div></main>;
  if (!user) return <LoginScreen onLogin={setUser} />;

  const isResearchEvaluator = user.roles?.includes("Research Evaluator") && !user.roles?.some((role) => ["Administrator", "Security Analyst"].includes(role)) && !user.is_staff;
  const visibleNavigation = isResearchEvaluator ? navigation.filter((item) => ["Overview", "Audit trail", "Model evaluation"].includes(item.label)) : navigation;
  const pageTitle = active === "Overview" ? "Security overview" : active;

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <a className="brand" href="/" aria-label="SentinelAI home">
          <span className="brand-mark">S</span>
          <span>sentinel<span className="brand-light">ai</span><small>NETWORK INTELLIGENCE</small></span>
        </a>
        <div className="workspace-label">WORKSPACE</div>
        <nav className="navigation" aria-label="Main navigation">
          {visibleNavigation.map((item) => <button className={`nav-item ${active === item.label ? "active" : ""}`} key={item.label} onClick={() => { setActive(item.label); setError(""); setNotice(""); }} type="button">
            <span className="nav-icon">{item.icon}</span>{item.label}
          </button>)}
        </nav>
        <div className="sidebar-bottom">
          <div className="environment-card"><span className="environment-dot" /><div><strong>Research environment</strong><small>Human-reviewed workflow</small></div></div>
          <div className="sidebar-foot">SENTINELAI · RESEARCH BUILD</div>
        </div>
      </aside>

      <main className="main-area">
        <header className="topbar">
          <div className="breadcrumb">Workspace <span>/</span> {active}</div>
          <div className="topbar-right">
            <span className={`api-indicator ${apiStatus}`}><i /> API {apiStatus}</span>
            <div className="user-chip"><span className="user-avatar">{user.username?.slice(0, 1).toUpperCase()}</span><span>{user.username} · {isResearchEvaluator ? "Research evaluator" : "Analyst"}</span></div>
            <button className="signout-button" onClick={signOut} type="button">Sign out</button>
          </div>
        </header>

        <section className="page-content">
          <div className="eyebrow"><span className="eyebrow-line" /> SECURITY OPERATIONS / RESEARCH</div>
          <div className="page-heading"><div><h1>{pageTitle}</h1><p>Explainable network threat detection, built around evidence and analyst review.</p></div><span className="build-tag">RESEARCH PROTOTYPE</span></div>
          {error && <div className="notice error-notice" role="alert">{error}</div>}
          {notice && <div className="notice success-notice" role="status">{notice}</div>}

          {active === "Overview" && <OverviewPage overview={overview} apiStatus={apiStatus} />}
          {active === "Datasets" && <section className="content-panel">
            <div className="panel-heading"><div><h3>Dataset registry</h3><p>Upload a labelled CSV for private storage, structural inspection and provenance recording. An administrator must approve the feature/leakage review before it can be used in a run.</p></div></div>
            {!isResearchEvaluator && <form className="workflow-form" onSubmit={submitDataset}>
              <label>Dataset name<input required value={datasetForm.name} onChange={(e) => setDatasetForm({ ...datasetForm, name: e.target.value })} placeholder="CICIDS2017 selected flows" /></label>
              <label>Source<select value={datasetForm.source} onChange={(e) => setDatasetForm({ ...datasetForm, source: e.target.value })}><option>CICIDS2017</option><option>UNSW-NB15</option><option>Other</option></select></label>
              <label className="wide-field">Labelled CSV file<input key={datasetFile?.name || "no-file"} required type="file" accept=".csv,text/csv" onChange={(e) => setDatasetFile(e.target.files?.[0] || null)} /></label>
              <label>Target column<input required value={datasetForm.target_column} onChange={(e) => setDatasetForm({ ...datasetForm, target_column: e.target.value })} /></label>
              <span className="upload-hint">Maximum upload size: 50 MB. The original file is stored privately and is not publicly downloadable.</span>
              <label className="wide-field">Notes<textarea value={datasetForm.notes} onChange={(e) => setDatasetForm({ ...datasetForm, notes: e.target.value })} rows="2" placeholder="Source URL, acquisition date, provenance…" /></label>
              <button className="primary-button" disabled={busy} type="submit">{busy ? "Uploading…" : "Upload and inspect CSV"} <span>→</span></button>
            </form>}
            <DataTable columns={[
              { key: "name", label: "Dataset" }, { key: "source", label: "Source" },
              { key: "file_name", label: "File name" }, { key: "row_count", label: "Rows" }, { key: "feature_count", label: "Features" }, { key: "status", label: "Review status", render: (r) => <span className="state-pill">{r.status === "validated" ? "basic checks passed" : r.status === "approved" ? "research approved" : r.status}</span> },
              { key: "created_at", label: "Registered", render: (r) => new Date(r.created_at).toLocaleString() },
            ]} rows={datasets} emptyTitle="No dataset records" emptyDetail="Upload a labelled CSV file when you have one. The inspector will report its schema, labels and checksum." />
          </section>}

          {active === "Detection runs" && <section className="content-panel">
            <div className="panel-heading"><div><h3>Detection run queue</h3><p>Run records are persisted; execution is not connected to a trained model yet.</p></div></div>
            {!isResearchEvaluator && <form className="workflow-form compact-form" onSubmit={submitRun}>
              <label>Dataset<select required value={runForm.dataset} onChange={(e) => setRunForm({ ...runForm, dataset: e.target.value })}><option value="">Select a dataset</option>{datasets.map((d) => <option key={d.id} value={d.id} disabled={d.status !== "approved"}>{d.name} · {d.status === "approved" ? "research approved" : d.status === "validated" ? "basic checks passed" : d.status}</option>)}</select></label>
              <label>Model version<input required value={runForm.model_version} onChange={(e) => setRunForm({ ...runForm, model_version: e.target.value })} /></label>
              <button className="primary-button" disabled={busy || !datasets.some((d) => d.status === "approved")} type="submit">Queue run <span>→</span></button>
            </form>}
            <DataTable columns={[
              { key: "model_version", label: "Model version" }, { key: "dataset", label: "Dataset", render: (r) => datasets.find((d) => d.id === r.dataset)?.name || String(r.dataset).slice(0, 8) },
              { key: "status", label: "Status", render: (r) => <span className="state-pill">{r.status}</span> },
              { key: "rows_processed", label: "Rows processed" }, { key: "created_at", label: "Created", render: (r) => new Date(r.created_at).toLocaleString() },
            ]} rows={runs} emptyTitle="No detection runs" emptyDetail="A queued record will appear here after an analyst requests a run." />
          </section>}

          {active === "Threat alerts" && <section className="content-panel">
            <div className="panel-heading"><div><h3>Threat alert queue</h3><p>Predictions are investigation signals, not proof of malicious activity.</p></div></div>
            <DataTable columns={[
              { key: "predicted_label", label: "Predicted label" }, { key: "severity", label: "Severity", render: (r) => <span className={`severity-pill ${r.severity}`}>{r.severity}</span> },
              { key: "confidence", label: "Confidence" }, { key: "status", label: "Status" },
              { key: "created_at", label: "Created", render: (r) => new Date(r.created_at).toLocaleString() },
              { key: "actions", label: "Review", render: (r) => <select aria-label={`Update alert ${r.id}`} value={r.status} disabled={busy} onChange={(e) => updateAlert(r, e.target.value)}><option value="new">New</option><option value="investigating">Investigating</option><option value="resolved">Resolved</option><option value="false_positive">False positive</option></select> },
            ]} rows={alerts} emptyTitle="No alerts recorded" emptyDetail="Alerts will appear here when a verified detection process produces them." />
          </section>}

          {active === "Investigations" && <section className="content-panel">
            <div className="panel-heading"><div><h3>Incident investigations</h3><p>Record analyst notes, status and review outcomes.</p></div></div>
            {!isResearchEvaluator && <form className="workflow-form compact-form" onSubmit={submitInvestigation}>
              <label>Alert<select required value={investigationForm.alert} onChange={(e) => setInvestigationForm({ ...investigationForm, alert: e.target.value })}><option value="">Select an alert</option>{alerts.map((a) => <option key={a.id} value={a.id}>{a.predicted_label} · {a.severity} · {a.id.slice(0, 8)}</option>)}</select></label>
              <label>Initial notes<input value={investigationForm.notes} onChange={(e) => setInvestigationForm({ ...investigationForm, notes: e.target.value })} placeholder="Evidence to review…" /></label>
              <button className="primary-button" disabled={busy || !alerts.length} type="submit">Open investigation <span>→</span></button>
            </form>}
            <DataTable columns={[
              { key: "alert", label: "Alert", render: (r) => alerts.find((a) => a.id === r.alert)?.predicted_label || String(r.alert).slice(0, 8) },
              { key: "status", label: "Status" }, { key: "outcome", label: "Outcome" }, { key: "notes", label: "Analyst notes" },
              { key: "actions", label: "Update", render: (r) => <div className="inline-actions"><select aria-label="Investigation status" value={r.status} disabled={busy || isResearchEvaluator} onChange={(e) => updateInvestigation(r, e.target.value, r.outcome)}><option value="open">Open</option><option value="investigating">Investigating</option><option value="resolved">Resolved</option></select><select aria-label="Investigation outcome" value={r.outcome} disabled={busy || isResearchEvaluator} onChange={(e) => updateInvestigation(r, r.status, e.target.value)}><option value="pending">Pending</option><option value="true_positive">True positive</option><option value="false_positive">False positive</option><option value="inconclusive">Inconclusive</option></select></div> },
            ]} rows={investigations} emptyTitle="No investigations opened" emptyDetail="Open an investigation from an existing alert to record analyst review." />
          </section>}

          {active === "Audit trail" && <section className="content-panel">
            <div className="panel-heading"><div><h3>Read-only audit history</h3><p>System-generated events cannot be edited through the API or Django admin.</p></div></div>
            <DataTable columns={[
              { key: "created_at", label: "Timestamp", render: (r) => new Date(r.created_at).toLocaleString() },
              { key: "actor_username", label: "Actor" }, { key: "action", label: "Action" },
              { key: "entity_type", label: "Record type" }, { key: "summary", label: "Event" },
            ]} rows={auditEvents} emptyTitle="Audit trail is empty" emptyDetail="Dataset, alert and investigation changes will be recorded here." />
          </section>}

          {active === "Explainability" && <PlaceholderPage title="Explainability laboratory" detail="Per-event and global SHAP explanations will be connected after a validated model artifact is available." />}
          {active === "Model evaluation" && <PlaceholderPage title="Model evaluation" detail="Only measured benchmark results will be shown after the experiment pipeline is run against the selected datasets." />}
          <footer className="page-footer"><span>SentinelAI · Research prototype</span><span>NO UNVERIFIED DETECTION METRICS ARE DISPLAYED</span></footer>
        </section>
      </main>
    </div>
  );
}

function OverviewPage({ overview, apiStatus }) {
  return <>
    <div className="welcome-panel">
      <div className="welcome-copy"><div className="welcome-kicker">EVIDENCE-LED NETWORK SECURITY</div><h2>Clarity behind<br />every security signal.</h2><p>Register datasets, track detection runs, review alerts and document investigations with an auditable analyst workflow.</p><div className="welcome-actions"><span className="quiet-label">No live network monitoring or automated blocking enabled</span></div></div>
      <div className="signal-visual" aria-hidden="true"><div className="signal-ring ring-one" /><div className="signal-ring ring-two" /><div className="signal-ring ring-three" /><div className="signal-core"><span>◎</span></div><span className="signal-point point-one" /><span className="signal-point point-two" /><span className="signal-point point-three" /><span className="signal-caption">MODEL INSIGHT<br /><b>AWAITING VERIFIED DATA</b></span></div>
    </div>
    <div className="section-title-row"><div><h3>Operational records</h3><p>Persisted workflow counts from the Django API.</p></div><span className="section-note">DATABASE SUMMARY</span></div>
    <div className="status-grid">
      <MetricCard label="DATASETS" value={overview?.datasets ?? "—"} detail={`${overview?.validated_datasets ?? 0} basic checks passed · {overview?.approved_datasets ?? 0} research approved`} tone="blue" />
      <MetricCard label="DETECTION RUNS" value={overview?.detection_runs ?? "—"} detail={`${overview?.active_runs ?? 0} queued or running`} tone="violet" />
      <MetricCard label="OPEN ALERTS" value={overview?.open_alerts ?? "—"} detail={`${overview?.critical_alerts ?? 0} critical unresolved`} tone="amber" />
      <MetricCard label="INVESTIGATIONS" value={overview?.open_investigations ?? "—"} detail="Unresolved investigations" tone="green" />
    </div>
    <div className="lower-grid">
      <section className="empty-panel"><div className="panel-heading"><div><h3>Research status</h3><p>What is connected today.</p></div><span className="panel-menu">●</span></div><div className="status-list"><div><span>API service</span><b className={apiStatus === "online" ? "text-good" : "text-warn"}>{apiStatus}</b></div><div><span>Dataset metadata registry</span><b>Connected</b></div><div><span>Model inference execution</span><b>Not connected</b></div><div><span>SHAP explanations</span><b>Not connected</b></div><div><span>CSV file storage</span><b>Not connected</b></div></div></section>
      <section className="principle-panel"><div className="principle-top"><span className="principle-icon">✳</span><span>OUR PRINCIPLE</span></div><h3>Evidence first.<br />Explanations always.</h3><p>Model predictions are signals for investigation, not proof of malicious activity. Human review remains central to every decision.</p><div className="principle-rule" /><div className="principle-foot"><span>01</span> HUMAN-IN-THE-LOOP BY DESIGN</div></section>
    </div>
  </>;
}

function PlaceholderPage({ title, detail }) {
  return <section className="content-panel"><div className="placeholder-state"><div className="empty-graphic">✳</div><h3>{title}</h3><p>{detail}</p><span className="state-pill">NOT CONNECTED YET</span></div></section>;
}

export default App;
