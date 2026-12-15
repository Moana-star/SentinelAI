import { upload } from "@vercel/blob/client";
import { useCallback, useEffect, useState } from "react";
import { researchBenchmarks } from "./researchBenchmarks.js";
import DemoDataPanel from "./DemoDataPanel.jsx";

const API_BASE = (import.meta.env.VITE_API_BASE_URL || "/api").replace(/\/$/, "");
const navigation = [
  { section: "PRESENTATION", label: "Demo walkthrough", icon: "▷" },
  { section: "SECURITY OPERATIONS", label: "Overview", icon: "◫" },
  { section: "SECURITY OPERATIONS", label: "Datasets", icon: "▤" },
  { section: "SECURITY OPERATIONS", label: "Detection runs", icon: "⌁" },
  { section: "SECURITY OPERATIONS", label: "Threat alerts", icon: "⚑" },
  { section: "SECURITY OPERATIONS", label: "Live sensor findings", icon: "⌁" },
  { section: "SECURITY OPERATIONS", label: "Network sensors", icon: "⌖" },
  { section: "SECURITY OPERATIONS", label: "Investigations", icon: "⌕" },
  { section: "SECURITY OPERATIONS", label: "Threat analytics", icon: "◒" },
  { section: "RESEARCH & EVALUATION", label: "Dataset Research Audit", icon: "⌗" },
  { section: "RESEARCH & EVALUATION", label: "Model evaluation", icon: "▥" },
  { section: "RESEARCH & EVALUATION", label: "Model comparison", icon: "⇄" },
  { section: "RESEARCH & EVALUATION", label: "Explainability", icon: "✳" },
  { section: "RESEARCH & EVALUATION", label: "Research reports", icon: "▧" },
  { section: "GOVERNANCE", label: "Audit trail", icon: "≋" },
  { section: "GOVERNANCE", label: "System health", icon: "⌁" },
  { section: "ACCOUNT", label: "Billing", icon: "KSh" },
];

const pageDescriptions = {
  "Demo walkthrough": "A short, guided route through SentinelAI with presenter notes and honest evidence boundaries.",
  Overview: "A live summary of registered datasets, experiments and analyst workload.",
  Datasets: "Register private network-flow datasets and track validation, provenance and approval.",
  "Detection runs": "Queue and monitor reproducible experiments using administrator-approved datasets.",
  "Threat alerts": "Review model-generated signals and record their triage status.",
  "Live sensor findings": "Review explicit IDS alerts from authorised network sensors and open auditable investigations.",
  "Network sensors": "Register authorised Suricata sensors, rotate access by revoking old registrations, and configure secure telemetry forwarding.",
  Investigations: "Document analyst decisions, evidence and outcomes for individual alerts.",
  "Threat analytics": "Explore trends calculated from persisted workspace alerts and investigations.",
  "Dataset Research Audit": "Inspect dataset quality, duplicate patterns and potential scenario-related risks.",
  "Model evaluation": "Review held-out test metrics from recorded production runs and clearly labelled CI benchmarks.",
  "Model comparison": "Compare documented experiments while keeping dataset and split differences visible.",
  Explainability: "Inspect bounded SHAP explanations for recorded experiments and alerts.",
  "Research reports": "Export recorded workspace evidence and access reproducible benchmark reports.",
  "Audit trail": "Review append-only records of workspace actions and approval decisions.",
  "System health": "Check API and database availability and inspect the latest recorded worker activity.",
  Billing: "Manage your SentinelAI plan, M-Pesa payments and subscription history.",
  "User management": "Manage workspace accounts and role assignments using protected administration.",
};


const pageDemoGuides = {
  "Demo walkthrough": {
    purpose: "A four-minute guided tour that connects the pages into one evidence-led workflow.",
    show: "Follow the short sequence below. Use the live workspace values; do not create records just to make the dashboard look busy.",
    say: "SentinelAI connects dataset governance, model evaluation and human-led security review. It reports what has actually been recorded.",
    next: "Start with Overview, then follow the sequence in this guide."
  },
  Overview: {
    purpose: "The workspace control centre. It summarises registered datasets, approval stages, experiments, alerts and worker health.",
    show: "Point to the operational counts and the worker health indicator. Click a metric to open its underlying records.",
    say: "This page gives an evidence-based snapshot of the workspace. A registered dataset is not the same as an approved dataset, and a worker check-in is not proof that a job completed.",
    next: "Open Datasets to show where the research evidence begins."
  },
  Datasets: {
    purpose: "The dataset registry stores the source, file identity, schema, checksum, label field and validation state.",
    show: "Use the existing TON_IoT and CICIDS2017 records. Show the file name, row and feature counts, target field, checksum and approval status. Do not upload duplicates.",
    say: "The registry makes the data source traceable. Passing structural checks only means the file can be inspected; it does not mean the data is safe from research leakage or approved for training.",
    next: "Open Dataset Research Audit and explain the review findings."
  },
  "Detection runs": {
    purpose: "This is the controlled experiment queue. It accepts only a dataset that has passed the separate human research-approval gate.",
    show: "Show the run configuration fields and the worker status. If no dataset is approved, explain why the queue is correctly unavailable.",
    say: "Before training, SentinelAI requires an exact benign label, provenance and a documented keep-or-exclude decision for flagged features. We do not guess these values or train an unapproved dataset.",
    next: "Explain how a completed run would produce evaluation results and alerts."
  },
  "Threat alerts": {
    purpose: "This queue contains persisted alerts created by completed workspace detection runs.",
    show: "If there are no alerts, show the empty state and the link back to Detection runs. Do not add invented alerts.",
    say: "An alert is a model-generated signal for analyst review, not proof of an attack. Repository benchmark examples do not automatically become production workspace alerts.",
    next: "For the separate IDS pipeline, open Live sensor findings."
  },
  "Live sensor findings": {
    purpose: "This page displays explicit IDS alert events received from registered Suricata sensors.",
    show: "Only show findings that were actually accepted and persisted. If empty, explain that no live sensor finding has yet been verified in this workspace.",
    say: "This is separate from the offline machine-learning experiment. A valid Suricata signature alert can create a finding; ordinary flow telemetry is not automatically called malicious.",
    next: "Open Network sensors to show how an authorised sensor is registered."
  },
  "Network sensors": {
    purpose: "This page registers and revokes authorised Suricata sensor credentials and shows sensor check-in activity.",
    show: "Show sensor name, active state and last-seen time. Never reveal or regenerate a token during the presentation.",
    say: "The token is displayed once and must stay secret. Sensor integration requires an authorised host running Suricata and the forwarder; this dashboard does not capture packets or block traffic.",
    next: "Open Live sensor findings only if an accepted event exists."
  },
  Investigations: {
    purpose: "Investigations let an analyst document notes, status and an explicit outcome for a persisted alert.",
    show: "Open an existing case if one exists. Otherwise show the empty state and explain that a case must be linked to a real alert.",
    say: "The analyst records whether the signal is a true positive, false positive or inconclusive. This preserves human judgement instead of treating every alert as confirmed compromise.",
    next: "Open Audit trail to show how actions are recorded."
  },
  "Threat analytics": {
    purpose: "Analytics summarise persisted runs, alerts and investigations from this workspace.",
    show: "Point out that charts are driven by saved records. If there is no alert activity, the empty chart is the truthful result.",
    say: "The platform does not manufacture activity to fill a chart. Trends become meaningful only after real, recorded workflow activity exists.",
    next: "Open Model evaluation to discuss measured model performance."
  },
  "Dataset Research Audit": {
    purpose: "This page checks dataset quality and highlights risks that can make an intrusion-detection benchmark misleading.",
    show: "Select TON_IoT. Explain the recorded audit: 211,043 rows examined; 20,569 exact duplicate rows and repeated feature vectors; zero conflicting-label groups; 16 numeric columns reviewed with no missing or infinite values in those columns.",
    say: "These are audit findings, not model results. Duplicate patterns and identifier-like fields need human review. The audit does not prove that temporal, host, capture or scenario leakage is absent, and it does not approve or train the dataset.",
    next: "Open Detection runs to show the approval gate and experiment inputs."
  },
  "Model evaluation": {
    purpose: "Evaluation reports held-out metrics from completed workspace runs and separates them from exploratory CI benchmarks.",
    show: "If no production run is complete, show that state. You may reference the historical CI report only with its dataset, split and limitations clearly stated.",
    say: "Accuracy alone is not enough. We look at class-level precision and recall, macro-F1, false-positive behaviour and throughput on a defined test partition.",
    next: "Open Model comparison to explain when two results can and cannot be compared."
  },
  "Model comparison": {
    purpose: "This page compares completed experiments and provides clearly labelled cross-dataset benchmark context.",
    show: "Explain that CICIDS2017 and UNSW-NB15 use different datasets and evaluation protocols. Do not rank their scores as a direct head-to-head contest.",
    say: "A fair comparison needs the same data, split design, feature policy and evaluation method. Results from different captures answer different questions.",
    next: "Open Explainability to show how a model's output can be inspected."
  },
  Explainability: {
    purpose: "Explainability presents bounded SHAP explanations for selected predictions from completed experiments.",
    show: "Only show an explanation linked to a real completed run. If none exists, show the page's empty state rather than a fabricated feature ranking.",
    say: "SHAP helps describe which features influenced a model output. It does not prove causation, validate the dataset or replace an analyst's investigation.",
    next: "Open Research reports to show how recorded evidence can be exported."
  },
  "Research reports": {
    purpose: "Reports export persisted workspace metrics, alerts, audit events and dataset findings, while linking to repository CI evidence.",
    show: "Point out which export buttons are enabled. Distinguish workspace records from historical CI benchmark summaries.",
    say: "The report keeps the evidence and its context together. Historical benchmark figures are exploratory results, not live production detections.",
    next: "Open System health and close with the current operational limits."
  },
  "Audit trail": {
    purpose: "The audit trail provides a read-only history of recorded workspace actions and decisions.",
    show: "Show timestamps, actor, action and affected record. Do not imply an event exists if the list is empty.",
    say: "The audit history helps reviewers trace who changed a record and when. It supports accountability across the research and analyst workflow.",
    next: "Open System health to verify which services are currently available."
  },
  "System health": {
    purpose: "System health checks the API, database and background worker using current health responses.",
    show: "Read the live status exactly as displayed. In particular, distinguish a stale heartbeat from an online worker and a successful job.",
    say: "The API and database can be reachable while the ML worker is not verified. A heartbeat is a check-in, not proof of successful model training.",
    next: "Return to Overview for the final summary."
  },
  Billing: {
    purpose: "Billing displays plan options and payment history for the signed-in workspace.",
    show: "For a short public demo, skip this page. If asked, show plan names only and keep payment references and phone numbers private.",
    say: "Billing is separate from the core research workflow. I am not demonstrating a payment transaction as part of this security-system walkthrough.",
    next: "Return to Overview."
  },
  "User management": {
    purpose: "Administrators use this page to review workspace accounts and role assignments.",
    show: "Show role-based access only if the signed-in account is authorised. Do not expose personal account details.",
    say: "Access is role-controlled. Research approval and operational administration are restricted actions, not open to every user.",
    next: "Return to Overview."
  }
};

function PageDemoGuide({ page }) {
  const guide = pageDemoGuides[page];
  if (!guide) return null;
  return <section className="content-panel demo-guide-panel" aria-label={`${page} presentation guide`}>
    <div className="panel-heading">
      <div><h3>How to present this page</h3><p>Presenter notes · use the live records currently shown below.</p></div>
      <span className="section-note">DEMO GUIDE</span>
    </div>
    <div className="demo-guide-grid">
      <article><small>WHAT THIS PAGE DOES</small><p>{guide.purpose}</p></article>
      <article><small>WHAT TO SHOW</small><p>{guide.show}</p></article>
      <article><small>WHAT TO SAY</small><p>{guide.say}</p></article>
      <article><small>NEXT STEP</small><p>{guide.next}</p></article>
    </div>
    <p className="upload-hint">Demo integrity: sample or historical benchmark evidence must remain labelled as such. Empty states and unavailable services are not to be replaced with invented records.</p>
  </section>;
}

function DemoWalkthroughPage({ onNavigate }) {
  const steps = [
    ["00:00–00:30", "Overview", "Introduce SentinelAI as an evidence-led network-intrusion research and analyst-review platform. Show the real workspace counts and current worker status."],
    ["00:30–01:00", "Datasets", "Show the existing TON_IoT and CICIDS2017 entries, their provenance, file details and review status. Do not upload them again."],
    ["01:00–01:50", "Dataset Research Audit", "Use the TON_IoT audit to explain duplicates, feature checks and why human leakage review is required before approval."],
    ["01:50–02:30", "Detection runs + Model evaluation", "Show the approval gate and run configuration. If no approved dataset or completed run exists, explain that training is intentionally blocked."],
    ["02:30–03:10", "Explainability + Research reports", "Explain SHAP's role and show only real run outputs. Separate historical CI benchmark evidence from workspace records."],
    ["03:10–03:40", "Threat alerts + Investigations", "Explain that alerts require persisted detections and analyst review. Do not create fake alerts or cases."],
    ["03:40–04:10", "Network sensors + Live sensor findings", "Explain the optional Suricata path. Show only accepted events; hide credentials and be clear that traffic is not blocked."],
    ["04:10–04:30", "Audit trail + System health", "Close with traceability and the exact current API, database and worker status. Return to Overview."]
  ];
  return <section className="content-panel">
    <div className="panel-heading"><div><h3>Your four-and-a-half-minute presentation</h3><p>Follow this sequence. Each step opens the page and gives you one simple thing to explain.</p></div><span className="section-note">4:30 MINUTES</span></div>
    <div className="demo-walkthrough-list">
      {steps.map(([time, page, detail], index) => <article className="demo-walkthrough-step" key={page}>
        <span className="demo-step-number">{String(index + 1).padStart(2, "0")}</span>
        <div className="demo-step-copy"><small>{time}</small><h3>{page}</h3><p>{detail}</p></div>
        <button className="secondary-button" type="button" onClick={() => onNavigate(page.split(" + ")[0])}>Open page →</button>
      </article>)}
    </div>
    <div className="analytics-card demo-closing"><h3>Closing statement</h3><p>“SentinelAI brings dataset governance, explainable model evaluation and analyst review into one traceable workflow. It is designed to make security signals easier to question and investigate, while keeping the limits of the evidence visible. It supports human decisions; it does not automatically block network traffic.”</p></div>
  </section>;
}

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
  const resetParams = new URLSearchParams(window.location.search);
  const resetUid = resetParams.get("uid") || "";
  const resetToken = resetParams.get("token") || "";
  const [mode, setMode] = useState(resetUid && resetToken ? "reset" : "login");
  const [username, setUsername] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  function changeMode(nextMode) {
    setMode(nextMode);
    setError("");
    setNotice("");
    setPassword("");
    setConfirmPassword("");
  }

  async function submit(event) {
    event.preventDefault();
    setBusy(true);
    setError("");
    setNotice("");
    try {
      await ensureCsrf();
      if (mode === "login") {
        const user = await apiRequest("/auth/login/", {
          method: "POST",
          body: JSON.stringify({ username, password }),
        });
        onLogin(user);
      } else if (mode === "register") {
        const result = await apiRequest("/auth/register/", {
          method: "POST",
          body: JSON.stringify({ username, email, password }),
        });
        setNotice(result.detail || "Your account has been created. Sign in to continue.");
        setPassword("");
        setConfirmPassword("");
        setMode("login");
      } else if (mode === "forgot") {
        const result = await apiRequest("/auth/password-reset/request/", {
          method: "POST",
          body: JSON.stringify({ email }),
        });
        setNotice(result.detail || "If an active account uses that email, a reset link will be sent.");
      } else {
        if (password !== confirmPassword) throw new Error("The passwords do not match.");
        const result = await apiRequest("/auth/password-reset/confirm/", {
          method: "POST",
          body: JSON.stringify({ uid: resetUid, token: resetToken, password }),
        });
        setNotice(result.detail || "Your password has been updated. You can now sign in.");
        setPassword("");
        setConfirmPassword("");
        window.history.replaceState({}, "", window.location.pathname);
        setMode("login");
      }
    } catch (err) {
      setError(err.message || "Something went wrong. Please try again.");
    } finally {
      setBusy(false);
    }
  }

  const titles = {
    login: ["Welcome back.", "Sign in to your secure SentinelAI workspace."],
    register: ["Create your account.", "Register for controlled access to SentinelAI research tools."],
    forgot: ["Reset your password.", "Enter the email address associated with your SentinelAI account."],
    reset: ["Choose a new password.", "Create a strong password to secure your account."],
  };

  return (
    <main className="auth-screen">
      <form className="auth-card" onSubmit={submit}>
        <a className="brand auth-brand" href="/" aria-label="SentinelAI home">
          <span className="brand-mark">S</span>
          <span>sentinel<span className="brand-light">ai</span><small>NETWORK INTELLIGENCE</small></span>
        </a>
        <div className="eyebrow"><span className="eyebrow-line" /> SECURE ANALYST WORKSPACE</div>
        <h1>{titles[mode][0]}</h1>
        <p>{titles[mode][1]}</p>
        {error && <div className="notice error-notice" role="alert">{error}</div>}
        {notice && <div className="notice success-notice" role="status">{notice}</div>}

        {mode === "login" && <>
          <label>Username<input autoComplete="username" value={username} onChange={(event) => setUsername(event.target.value)} required /></label>
          <label>Password<input type="password" autoComplete="current-password" value={password} onChange={(event) => setPassword(event.target.value)} required /></label>
          <div className="auth-link-row"><button type="button" className="text-link" onClick={() => changeMode("forgot")}>Forgot password?</button></div>
          <button className="primary-button full-button" disabled={busy} type="submit">{busy ? "Signing in…" : "Sign in securely"} <span>→</span></button>
          <div className="auth-switch">New to SentinelAI? <button type="button" className="text-link" onClick={() => changeMode("register")}>Create an account</button></div>
        </>}

        {mode === "register" && <>
          <label>Username<input autoComplete="username" maxLength="150" value={username} onChange={(event) => setUsername(event.target.value)} required /></label>
          <label>Email address<input type="email" autoComplete="email" maxLength="254" value={email} onChange={(event) => setEmail(event.target.value)} required /></label>
          <label>Password<input type="password" autoComplete="new-password" minLength="8" value={password} onChange={(event) => setPassword(event.target.value)} required /></label>
          <label>Confirm password<input type="password" autoComplete="new-password" minLength="8" value={confirmPassword} onChange={(event) => setConfirmPassword(event.target.value)} required /></label>
          <button className="primary-button full-button" disabled={busy} type="submit">{busy ? "Creating account…" : "Create secure account"} <span>→</span></button>
          <div className="auth-switch">Already registered? <button type="button" className="text-link" onClick={() => changeMode("login")}>Sign in</button></div>
          <div className="auth-foot">New accounts receive the limited Research Evaluator role. Elevated permissions require administrator approval.</div>
        </>}

        {mode === "forgot" && <>
          <label>Email address<input type="email" autoComplete="email" value={email} onChange={(event) => setEmail(event.target.value)} required /></label>
          <button className="primary-button full-button" disabled={busy} type="submit">{busy ? "Sending…" : "Send password reset link"} <span>→</span></button>
          <div className="auth-switch"><button type="button" className="text-link" onClick={() => changeMode("login")}>Back to sign in</button></div>
        </>}

        {mode === "reset" && <>
          <label>New password<input type="password" autoComplete="new-password" minLength="8" value={password} onChange={(event) => setPassword(event.target.value)} required /></label>
          <label>Confirm new password<input type="password" autoComplete="new-password" minLength="8" value={confirmPassword} onChange={(event) => setConfirmPassword(event.target.value)} required /></label>
          <button className="primary-button full-button" disabled={busy} type="submit">{busy ? "Updating password…" : "Update password"} <span>→</span></button>
          <div className="auth-switch"><button type="button" className="text-link" onClick={() => changeMode("login")}>Back to sign in</button></div>
        </>}

        {mode !== "register" && <div className="auth-foot">Protected access · Passwords are securely hashed · Administrator-managed roles</div>}
      </form>
    </main>
  );
}

function MetricCard({ label, value, detail, tone = "violet", onClick }) {
  return <button className="status-card status-card-button" type="button" onClick={onClick} aria-label={`Open ${label.toLowerCase()} page`}>
    <div className="status-card-top"><span className={`status-icon ${tone}`}>◈</span><span className="status-label">{label}</span><span className="metric-open" aria-hidden="true">↗</span></div>
    <strong className="status-value">{value ?? "—"}</strong>
    <span className="status-detail">{detail}</span>
  </button>;
}

function EmptyState({ title, detail, actionLabel, onAction }) {
  return <div className="table-empty"><div className="empty-graphic">⌁</div><strong>{title}</strong><span>{detail}</span>{actionLabel && onAction && <button className="empty-action" type="button" onClick={onAction}>{actionLabel} <span>→</span></button>}</div>;
}

function DataTable({ columns, rows, emptyTitle = "Nothing here yet", emptyDetail = "Records will appear when the workflow has data.", actionLabel, onAction }) {
  if (!rows?.length) return <EmptyState title={emptyTitle} detail={emptyDetail} actionLabel={actionLabel} onAction={onAction} />;
  return <div className="table-wrap"><table><thead><tr>{columns.map((column) => <th key={column.key}>{column.label}</th>)}</tr></thead><tbody>
    {rows.map((row) => <tr key={row.id}>{columns.map((column) => <td key={column.key}>{column.render ? column.render(row) : (row[column.key] ?? "—")}</td>)}</tr>)}
  </tbody></table></div>;
}

function App() {
  const [active, setActive] = useState("Overview");
  const [demoDataEnabled] = useState(true);
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [user, setUser] = useState(null);
  const [authReady, setAuthReady] = useState(false);
  const [apiStatus, setApiStatus] = useState("checking");
  const [overview, setOverview] = useState(null);
  const [datasets, setDatasets] = useState([]);
  const [researchDatasetId, setResearchDatasetId] = useState("");
  const [runs, setRuns] = useState([]);
  const [alerts, setAlerts] = useState([]);
  const [investigations, setInvestigations] = useState([]);
  const [liveFindings, setLiveFindings] = useState([]);
  const [networkSensors, setNetworkSensors] = useState([]);
  const [sensorName, setSensorName] = useState("");
  const [issuedSensorToken, setIssuedSensorToken] = useState("");
  const [auditEvents, setAuditEvents] = useState([]);
  const [systemHealth, setSystemHealth] = useState(null);
  const [billingData, setBillingData] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [datasetForm, setDatasetForm] = useState({ name: "", source: "CICIDS2017", target_column: "Label", notes: "" });
  const [datasetFile, setDatasetFile] = useState(null);
  const [runForm, setRunForm] = useState({ dataset: "", model_version: "sentinelai-baseline-v1", benign_label: "BENIGN", dataset_version: "", source_url: "", licence: "", download_date: "", feature_decisions: "{}" });
  const [investigationForm, setInvestigationForm] = useState({ alert: "", notes: "" });

  const loadWorkspace = useCallback(async () => {
    if (!user) return;
    setError("");
    try {
      if (active === "Billing") {
        const data = await apiRequest("/billing/");
        setBillingData(data);
      } else if (active === "Overview") {
        const [data, datasetData, runData, alertData, healthData] = await Promise.all([
          apiRequest("/overview/"),
          apiRequest("/datasets/"),
          apiRequest("/runs/"),
          apiRequest("/alerts/"),
          apiRequest("/health/"),
        ]);
        setOverview(data);
        setDatasets(datasetData.results || datasetData);
        setRuns(runData.results || runData);
        setAlerts(alertData.results || alertData);
        setSystemHealth(healthData);
      } else if (active === "Datasets") {
        let data = await apiRequest("/datasets/");
        let records = data.results || data;
        // Automatically repair older uploads registered before Blob inspection was added.
        const awaitingInspection = records.filter((item) => item.validation_report?.validation_state === "pending");
        if (awaitingInspection.length) {
          await Promise.all(awaitingInspection.map((item) => apiRequest(`/datasets/${item.id}/inspect/`, { method: "POST" })));
          data = await apiRequest("/datasets/");
          records = data.results || data;
        }
        setDatasets(records);
      } else if (active === "Dataset Research Audit") {
        const data = await apiRequest("/datasets/");
        const records = data.results || data;
        setDatasets(records);
        setResearchDatasetId((current) => current || records[0]?.id || "");
      } else if (active === "Detection runs") {
        const data = await apiRequest("/runs/");
        setRuns(data.results || data);
        const ds = await apiRequest("/datasets/");
        setDatasets(ds.results || ds);
      } else if (active === "Threat alerts") {
        const data = await apiRequest("/alerts/");
        setAlerts(data.results || data);
      } else if (active === "Live sensor findings") {
        const data = await apiRequest("/live-findings/");
        setLiveFindings(data.results || data);
      } else if (active === "Network sensors") {
        const data = await apiRequest("/sensors/");
        setNetworkSensors(data.results || data);
      } else if (active === "Investigations") {
        const data = await apiRequest("/investigations/");
        setInvestigations(data.results || data);
        const alertData = await apiRequest("/alerts/");
        setAlerts(alertData.results || alertData);
      } else if (active === "Audit trail") {
        const data = await apiRequest("/audit-events/");
        setAuditEvents(data.results || data);
      } else if (active === "Explainability" || active === "Model evaluation") {
        const [runData, alertData] = await Promise.all([apiRequest("/runs/"), apiRequest("/alerts/")]);
        setRuns(runData.results || runData);
        setAlerts(alertData.results || alertData);
      } else if (["Threat analytics", "Model comparison", "Research reports", "System health"].includes(active)) {
        const requests = [
          apiRequest("/runs/"),
          apiRequest("/alerts/"),
          apiRequest("/investigations/"),
          apiRequest("/audit-events/"),
        ];
        if (active === "System health") requests.push(apiRequest("/health/"));
        if (active === "Research reports") requests.push(apiRequest("/datasets/"));
        const [runData, alertData, investigationData, auditData, extraData] = await Promise.all(requests);
        setRuns(runData.results || runData);
        setAlerts(alertData.results || alertData);
        setInvestigations(investigationData.results || investigationData);
        setAuditEvents(auditData.results || auditData);
        if (active === "System health" && extraData) setSystemHealth(extraData);
        if (active === "Research reports" && extraData) setDatasets(extraData.results || extraData);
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
      if (!datasetFile.name.toLowerCase().endsWith(".csv")) throw new Error("Only .csv files are accepted.");
      const session = await apiRequest("/auth/session/");
      if (!session.authenticated || !session.user_id) {
        throw new Error("Your SentinelAI session could not be verified. Sign in again before uploading.");
      }
      const pathname = `sentinelai/pending/${session.user_id}/${window.crypto.randomUUID()}-${datasetFile.name.replace(/[^a-zA-Z0-9._-]/g, "_")}`;
      const uploaded = await upload(pathname, datasetFile, {
        access: "private",
        handleUploadUrl: "/api/dataset-upload",
        multipart: true,
        contentType: "text/csv",
      });
      const registered = await apiRequest("/datasets/finalize-client-upload/", {
        method: "POST",
        body: JSON.stringify({
          pathname: uploaded.pathname,
          file_name: datasetFile.name,
          name: datasetForm.name,
          source: datasetForm.source,
          target_column: datasetForm.target_column,
          notes: datasetForm.notes,
        }),
      });
      setDatasetForm({ name: "", source: "CICIDS2017", target_column: "Label", notes: "" });
      setDatasetFile(null);
      setNotice(registered.validation_report?.validation_state === "complete"
        ? `CSV uploaded and inspected successfully: ${registered.row_count?.toLocaleString() || 0} rows and ${registered.feature_count?.toLocaleString() || 0} features. Research approval remains pending human review.`
        : registered.validation_report?.error
          ? `CSV stored, but automatic inspection needs attention: ${registered.validation_report.error}`
          : "CSV uploaded and registered. Automatic inspection is still pending; refresh the registry to retry.");
      await loadWorkspace();
    } catch (err) { setError(err.message); }
    finally { setBusy(false); }
  }

  async function submitRun(event) {
    event.preventDefault();
    setBusy(true); setError(""); setNotice("");
    try {
      let featureDecisions;
      try { featureDecisions = JSON.parse(runForm.feature_decisions); }
      catch { throw new Error("Feature decisions must be valid JSON. Use exact CSV column names and include a keep/exclude decision with a reason for every flagged column."); }
      if (!featureDecisions || typeof featureDecisions !== "object" || Array.isArray(featureDecisions)) throw new Error("Feature decisions must be a JSON object keyed by exact CSV column names.");
      const configuration = {
        benign_label: runForm.benign_label,
        feature_decisions: featureDecisions,
        provenance: { dataset_version: runForm.dataset_version, source_url: runForm.source_url, licence: runForm.licence, download_date: runForm.download_date },
      };
      await apiRequest("/runs/", { method: "POST", body: JSON.stringify({ dataset: runForm.dataset, model_version: runForm.model_version, configuration }) });
      setNotice("Research run queued. Start the separate Django worker to execute training, test-split inference and SHAP explanations.");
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

  async function reviewDataset(dataset, decision) {
    setBusy(true); setError(""); setNotice("");
    try {
      await apiRequest(`/datasets/${dataset.id}/${decision}/`, { method: "POST", body: "{}" });
      setNotice(decision === "approve" ? "Dataset research approval recorded." : "Dataset rejection recorded.");
      await loadWorkspace();
    } catch (err) { setError(err.message); }
    finally { setBusy(false); }
  }

  async function retryDatasetInspection(dataset) {
    setBusy(true); setError(""); setNotice("");
    try {
      const updated = await apiRequest(`/datasets/${dataset.id}/inspect/`, { method: "POST", body: "{}" });
      setDatasets((current) => current.map((item) => item.id === updated.id ? updated : item));
      if (updated.validation_report?.validation_state === "failed") {
        setError(updated.validation_report?.error || updated.validation_report?.message || "CSV inspection did not complete. Check the dataset error details and retry after correcting the issue.");
      } else if (updated.validation_report?.validation_state === "complete" || updated.validation_report?.validation_state === "completed") {
        setNotice(`CSV inspection completed: ${Number(updated.row_count || 0).toLocaleString()} rows and ${Number(updated.feature_count || 0).toLocaleString()} features. Research approval has not been granted.`);
      } else {
        setNotice("The dataset remains registered. Inspection has not yet completed; check the inspection details before retrying.");
      }
    } catch (err) { setError(err.message); }
    finally { setBusy(false); }
  }

  async function revokeNetworkSensor(sensor) {
    if (!window.confirm(`Deactivate sensor "${sensor.name}"? Its current token will stop working.`)) return;
    setBusy(true); setError(""); setNotice("");
    try {
      await apiRequest(`/sensors/${sensor.id}/`, {
        method: "PATCH",
        body: JSON.stringify({ active: false }),
      });
      setNotice("Sensor deactivated. Its token can no longer submit telemetry.");
      await loadWorkspace();
    } catch (err) { setError(err.message); }
    finally { setBusy(false); }
  }

  async function registerNetworkSensor(event) {
    event.preventDefault();
    setBusy(true); setError(""); setNotice(""); setIssuedSensorToken("");
    try {
      const result = await apiRequest("/sensors/", {
        method: "POST",
        body: JSON.stringify({ name: sensorName }),
      });
      setSensorName("");
      setIssuedSensorToken(result.sensor_token);
      setNotice("Sensor registered. Copy the token now; it will not be displayed again.");
      await loadWorkspace();
    } catch (err) { setError(err.message); }
    finally { setBusy(false); }
  }

  async function openLiveInvestigation(finding) {
    setBusy(true); setError(""); setNotice("");
    try {
      await apiRequest("/live-findings/", {
        method: "POST",
        body: JSON.stringify({
          finding: finding.id,
          notes: "Review the originating IDS signature, validate the affected endpoints with the network owner, and preserve supporting sensor evidence.",
        }),
      });
      setNotice("Live sensor investigation opened and recorded in the audit trail.");
      await loadWorkspace();
    } catch (err) { setError(err.message); }
    finally { setBusy(false); }
  }

  async function updateLiveInvestigation(finding, event) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    setBusy(true); setError(""); setNotice("");
    try {
      let evidence = [];
      const evidenceText = String(form.get("evidence") || "").trim();
      if (evidenceText) {
        evidence = JSON.parse(evidenceText);
        if (!Array.isArray(evidence)) throw new Error("Evidence must be a JSON array.");
      }
      await apiRequest(`/live-investigations/${finding.investigation.id}/`, {
        method: "PATCH",
        body: JSON.stringify({
          outcome: String(form.get("outcome") || "pending"),
          notes: String(form.get("notes") || ""),
          evidence,
        }),
      });
      setNotice("Live investigation updated and recorded in the audit trail.");
      await loadWorkspace();
    } catch (err) { setError(err.message || "Could not update the live investigation."); }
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

  async function startMpesaPayment(phoneNumber, planCode) {
    setBusy(true); setError(""); setNotice("");
    try {
      const result = await apiRequest("/payments/mpesa/stk-push/", {
        method: "POST",
        body: JSON.stringify({ plan: planCode, phone_number: phoneNumber }),
      });
      setNotice(result.message || "M-Pesa payment prompt sent. Complete the prompt on your phone.");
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

  useEffect(() => {
    if (!mobileMenuOpen) return undefined;
    const closeOnEscape = (event) => {
      if (event.key === "Escape") setMobileMenuOpen(false);
    };
    window.addEventListener("keydown", closeOnEscape);
    return () => window.removeEventListener("keydown", closeOnEscape);
  }, [mobileMenuOpen]);

  if (!authReady) return <main className="auth-screen"><div className="auth-loading">Connecting to SentinelAI securely…</div></main>;
  if (!user) return <LoginScreen onLogin={setUser} />;

  const isResearchEvaluator = user.roles?.includes("Research Evaluator") && !user.roles?.some((role) => ["Administrator", "Security Analyst"].includes(role)) && !user.is_staff;
  const isAdministrator = user.is_staff || user.roles?.includes("Administrator");
  const visibleNavigation = isAdministrator
    ? [...navigation, { section: "GOVERNANCE", label: "User management", icon: "♙" }]
    : navigation;
  const userRoleLabel = isAdministrator
    ? "Administrator"
    : user.roles?.includes("Security Analyst") ? "Security analyst"
    : isResearchEvaluator ? "Research evaluator" : "Workspace user";
  const pageTitle = active === "Overview" ? "Security overview" : active;
  const pageSection = visibleNavigation.find((item) => item.label === active)?.section || "GOVERNANCE";
  const navigateTo = (label) => { setActive(label); setError(""); setNotice(""); setMobileMenuOpen(false); };

  return (
    <div className="app-shell">
      {mobileMenuOpen && <button className="mobile-menu-backdrop" type="button" aria-label="Close navigation menu" onClick={() => setMobileMenuOpen(false)} />}
      <aside id="sentinelai-mobile-navigation" className={`sidebar ${mobileMenuOpen ? "mobile-open" : ""}`}>
        <a className="brand" href="/" aria-label="SentinelAI home">
          <span className="brand-mark">S</span>
          <span>sentinel<span className="brand-light">ai</span><small>NETWORK INTELLIGENCE</small></span>
        </a>
        <div className="workspace-label">WORKSPACE</div>
        <nav className="navigation" aria-label="Main navigation">
          {visibleNavigation.reduce((groups, item) => {
            const last = groups[groups.length - 1];
            if (!last || last.section !== item.section) groups.push({ section: item.section, items: [item] });
            else last.items.push(item);
            return groups;
          }, []).map((group) => <div className="nav-section" key={group.section}>
            <div className="nav-section-label">{group.section}</div>
            {group.items.map((item) => <button className={`nav-item ${active === item.label ? "active" : ""}`} key={item.label} onClick={() => navigateTo(item.label)} type="button">
              <span className="nav-icon">{item.icon}</span>{item.label}
            </button>)}
          </div>)}
        </nav>
        <div className="sidebar-bottom">
          <div className="environment-card"><span className="environment-dot" /><div><strong>Research environment</strong><small>Human-reviewed workflow</small></div></div>
          <div className="sidebar-foot">SENTINELAI · RESEARCH BUILD</div>
        </div>
      </aside>

      <main className="main-area">
        <header className="topbar">
          <button
            className="mobile-menu-toggle"
            type="button"
            aria-label={mobileMenuOpen ? "Close navigation menu" : "Open navigation menu"}
            aria-expanded={mobileMenuOpen}
            aria-controls="sentinelai-mobile-navigation"
            onClick={() => setMobileMenuOpen((open) => !open)}
          >
            <span />
            <span />
            <span />
          </button>
          <div className="breadcrumb">Workspace <span>/</span> {active}</div>
          <div className="topbar-right">
            <span className={`api-indicator ${apiStatus}`}><i /> API {apiStatus}</span>
            <div className="user-chip"><span className="user-avatar">{user.username?.slice(0, 1).toUpperCase()}</span><span>{user.username} · {userRoleLabel}</span></div>
            <button className="signout-button" onClick={signOut} type="button">Sign out</button>
          </div>
        </header>

        <section className="page-content">
          <div className="eyebrow"><span className="eyebrow-line" /> WORKSPACE / {pageSection}</div>
          <div className="page-heading"><div><h1>{pageTitle}</h1><p>{pageDescriptions[active] || "Evidence-led network security workspace."}</p></div><span className="build-tag">OPERATIONAL PLATFORM</span></div>
          <PageDemoGuide page={active} />
          {demoDataEnabled && <DemoDataPanel page={active} />}
          {error && <div className="notice error-notice" role="alert">{error}</div>}
          {notice && <div className="notice success-notice" role="status">{notice}</div>}

          {active === "Demo walkthrough" && <DemoWalkthroughPage onNavigate={navigateTo} />}
          {active === "Overview" && <OverviewPage overview={overview} apiStatus={apiStatus} datasets={datasets} runs={runs} alerts={alerts} systemHealth={systemHealth} onNavigate={navigateTo} />}
          {active === "Datasets" && <section className="content-panel">
            <div className="panel-heading"><div><h3>Dataset registry</h3><p>Upload a labelled CSV for private storage, structural inspection and provenance recording. An administrator must approve the feature/leakage review before it can be used in a run.</p></div></div>
            {!isResearchEvaluator && <form className="workflow-form" onSubmit={submitDataset}>
              <label>Dataset name<input required value={datasetForm.name} onChange={(e) => setDatasetForm({ ...datasetForm, name: e.target.value })} placeholder="CICIDS2017 selected flows" /></label>
              <label>Source<select value={datasetForm.source} onChange={(e) => setDatasetForm({ ...datasetForm, source: e.target.value })}><option>CICIDS2017</option><option>UNSW-NB15</option><option>Other</option></select></label>
              <label className="wide-field">Labelled CSV file<input key={datasetFile?.name || "no-file"} required type="file" accept=".csv,text/csv" onChange={(e) => setDatasetFile(e.target.files?.[0] || null)} /></label>
              <label>Target column<input required value={datasetForm.target_column} onChange={(e) => setDatasetForm({ ...datasetForm, target_column: e.target.value })} /></label>
              <span className="upload-hint">CSV files upload directly to private Blob storage. SentinelAI automatically inspects the file and records row counts, feature counts, labels and schema review flags. Research approval remains a separate human-reviewed step.</span>
              <label className="wide-field">Notes<textarea value={datasetForm.notes} onChange={(e) => setDatasetForm({ ...datasetForm, notes: e.target.value })} rows="2" placeholder="Source URL, acquisition date, provenance…" /></label>
              <button className="primary-button" disabled={busy} type="submit">{busy ? "Uploading…" : "Upload and inspect CSV"} <span>→</span></button>
            </form>}
            <DataTable columns={[
              { key: "name", label: "Dataset" }, { key: "source", label: "Source" },
              { key: "file_name", label: "File name" }, { key: "row_count", label: "Rows" }, { key: "feature_count", label: "Features" }, { key: "schema_flags", label: "Schema review flags", render: (r) => r.validation_report?.validation_state === "pending" ? "Inspection pending" : r.validation_report?.validation_state === "failed" ? (r.validation_report?.error || "Inspection failed") : (r.validation_report?.feature_schema_audit?.findings || []).map((item) => item.column).join(", ") || "No automatic flags" }, { key: "status", label: "Review status", render: (r) => <span className="state-pill">{r.status === "validated" ? "basic checks passed" : r.status === "approved" ? "research approved" : r.status}</span> },
              { key: "created_at", label: "Registered", render: (r) => new Date(r.created_at).toLocaleString() },
              { key: "inspection_action", label: "CSV inspection", render: (r) => ["pending", "failed"].includes(r.validation_report?.validation_state) ? <div className="inline-actions"><button className="small-action" disabled={busy} onClick={() => retryDatasetInspection(r)} type="button">Retry inspection</button></div> : r.validation_report?.validation_state === "complete" || r.validation_report?.validation_state === "completed" ? "Inspection complete" : "—" },
              { key: "review_action", label: "Research approval", render: (r) => isAdministrator && r.status === "validated" ? <div className="inline-actions"><button className="small-action" disabled={busy} onClick={() => reviewDataset(r, "approve")} type="button">Approve</button><button className="small-action danger-action" disabled={busy} onClick={() => reviewDataset(r, "reject")} type="button">Reject</button></div> : "—" },
            ]} rows={datasets} emptyTitle="No dataset records" emptyDetail="Upload a labelled CSV file when you have one. The inspector will report its schema, labels and checksum." />
          </section>}

          {active === "Detection runs" && <section className="content-panel">
            <div className="panel-heading"><div><h3>Detection run queue</h3><p>Queue a reproducible experiment for an approved CSV. A separate background worker performs training, held-out test inference and SHAP explanations.</p></div></div>
            {!isResearchEvaluator && <form className="workflow-form compact-form" onSubmit={submitRun}>
              <label>Dataset<select required value={runForm.dataset} onChange={(e) => { const selected = datasets.find((item) => item.id === e.target.value); const findings = selected?.validation_report?.feature_schema_audit?.findings || []; const template = Object.fromEntries(findings.map((finding) => [finding.column, { decision: "", reason: "" }])); setRunForm({ ...runForm, dataset: e.target.value, feature_decisions: JSON.stringify(template, null, 2) }); }}><option value="">Select a dataset</option>{datasets.map((d) => <option key={d.id} value={d.id} disabled={d.status !== "approved"}>{d.name} · {d.status === "approved" ? "research approved" : d.status === "validated" ? "basic checks passed" : d.status}</option>)}</select></label>
              <label>Model version<input required value={runForm.model_version} readOnly /></label>
              <label>Exact benign label<input required value={runForm.benign_label} onChange={(e) => setRunForm({ ...runForm, benign_label: e.target.value })} placeholder="BENIGN" /></label>
              <label>Dataset version / archive<input required value={runForm.dataset_version} onChange={(e) => setRunForm({ ...runForm, dataset_version: e.target.value })} placeholder="Actual archive or release identifier" /></label>
              <label>Dataset source URL<input required type="url" value={runForm.source_url} onChange={(e) => setRunForm({ ...runForm, source_url: e.target.value })} placeholder="https://…" /></label>
              <label>Licence / applicable terms<input required value={runForm.licence} onChange={(e) => setRunForm({ ...runForm, licence: e.target.value })} placeholder="Record the actual terms" /></label>
              <label>Download date<input required type="date" value={runForm.download_date} onChange={(e) => setRunForm({ ...runForm, download_date: e.target.value })} /></label>
              <label className="wide-field">Feature review decisions (JSON)<textarea required rows="5" value={runForm.feature_decisions} onChange={(e) => setRunForm({ ...runForm, feature_decisions: e.target.value })} spellCheck="false" /></label>
              <p className="upload-hint wide-field">Run the ML dataset inspector first. For every flagged feature, supply its exact CSV column name, a decision of keep or exclude, and a research rationale. Do not guess feature meanings or licence terms.</p>
              <button className="primary-button" disabled={busy || !datasets.some((d) => d.status === "approved")} type="submit">Queue reviewed experiment <span>→</span></button>
            </form>}
            <DataTable columns={[
              { key: "model_version", label: "Model version" }, { key: "dataset", label: "Dataset", render: (r) => datasets.find((d) => d.id === r.dataset)?.name || String(r.dataset).slice(0, 8) },
              { key: "status", label: "Status", render: (r) => <span className="state-pill">{r.status}</span> },
              { key: "rows_processed", label: "Held-out rows" }, { key: "alert_count", label: "Alerts", render: (r) => r.summary?.alert_count ?? "—" }, { key: "worker_detail", label: "Worker detail", render: (r) => r.summary?.worker?.message || (r.status === "completed" ? "Completed" : r.status === "queued" ? "Waiting for worker" : r.status === "running" ? "Processing" : "—") }, { key: "created_at", label: "Created", render: (r) => new Date(r.created_at).toLocaleString() },
            ]} rows={runs} emptyTitle="No detection runs" emptyDetail="Queue an experiment only after an administrator has approved the dataset and the feature/provenance review is recorded." actionLabel="Review dataset registry" onAction={() => navigateTo("Datasets")} />
          </section>}

          {active === "Threat alerts" && <section className="content-panel">
            <div className="panel-heading"><div><h3>Threat alert queue</h3><p>Predictions are investigation signals, not proof of malicious activity.</p></div></div>
            <DataTable columns={[
              { key: "predicted_label", label: "Predicted label" }, { key: "severity", label: "Severity", render: (r) => <span className={`severity-pill ${r.severity}`}>{r.severity}</span> },
              { key: "confidence", label: "Attack score (uncalibrated)" }, { key: "status", label: "Status" },
              { key: "created_at", label: "Created", render: (r) => new Date(r.created_at).toLocaleString() },
              { key: "actions", label: "Review", render: (r) => <select aria-label={`Update alert ${r.id}`} value={r.status} disabled={busy || isResearchEvaluator} onChange={(e) => updateAlert(r, e.target.value)}><option value="new">New</option><option value="investigating">Investigating</option><option value="resolved">Resolved</option><option value="false_positive">False positive</option></select> },
            ]} rows={alerts} emptyTitle="No alerts recorded" emptyDetail="Alerts will appear here when a verified production detection run produces them. Repository CI benchmarks do not populate this queue." actionLabel="Open detection runs" onAction={() => navigateTo("Detection runs")} />
          </section>}

          {active === "Network sensors" && <section className="content-panel">
            <div className="panel-heading"><div><h3>Authorised network sensors</h3><p>Register a Suricata sensor running on a network you own or are authorised to monitor. The access token is shown once and stored server-side only as a SHA-256 hash.</p></div></div>
            <form className="workflow-form compact-form" onSubmit={registerNetworkSensor}>
              <label className="wide-field">Sensor name<input required maxLength="120" value={sensorName} onChange={(event) => setSensorName(event.target.value)} placeholder="Kisii lab gateway · Suricata" /></label>
              <button className="primary-button" type="submit" disabled={busy || !sensorName.trim()}>{busy ? "Registering…" : "Register sensor"} <span>→</span></button>
            </form>
            {issuedSensorToken && <div className="analytics-card">
              <h3>One-time sensor token</h3>
              <p>Copy this token and store it in a protected environment variable on the authorised sensor host. SentinelAI cannot display it again.</p>
              <pre className="token-display">{issuedSensorToken}</pre>
              <button className="secondary-button" type="button" onClick={async () => { try { await navigator.clipboard.writeText(issuedSensorToken); setNotice("Sensor token copied."); } catch { setError("Clipboard access was blocked. Select and copy the token manually."); } }}>Copy token</button>
            </div>}
            <div className="analytics-card">
              <h3>Configure the Suricata forwarder</h3>
              <p>On the authorised Linux host, install Suricata and Python, then run the forwarder from the SentinelAI repository. Keep the token out of source control and shell history.</p>
              <pre>{'export SENTINELAI_API_URL="https://sentinelai-naom6083-2980.vercel.app"\nexport SENTINELAI_SENSOR_TOKEN="<paste-one-time-token>"\npython tools/sentinelai_suricata_forwarder.py /var/log/suricata/eve.json --follow'}</pre>
              <p className="upload-hint">The forwarder submits Suricata EVE alert and flow records over HTTPS. Explicit IDS alert events create findings; ordinary flows are retained as telemetry and are not automatically called malicious. No traffic is blocked.</p>
            </div>
            <DataTable columns={[
              { key: "name", label: "Sensor" },
              { key: "active", label: "Status", render: (r) => <span className="state-pill">{r.active ? "active" : "disabled"}</span> },
              { key: "last_seen_at", label: "Last seen", render: (r) => r.last_seen_at ? new Date(r.last_seen_at).toLocaleString() : "Not connected yet" },
              { key: "created_at", label: "Registered", render: (r) => new Date(r.created_at).toLocaleString() },
              { key: "actions", label: "Access", render: (r) => r.active ? <button className="small-action danger-action" type="button" disabled={busy} onClick={() => revokeNetworkSensor(r)}>Revoke token</button> : "Revoked" },
            ]} rows={networkSensors} emptyTitle="No sensors registered" emptyDetail="Register a sensor above before configuring the Suricata forwarder." />
          </section>}

          {active === "Live sensor findings" && <section className="content-panel">
            <div className="panel-heading"><div><h3>Live network IDS findings</h3><p>Findings originate from explicit alerts emitted by registered Suricata sensors. Severity reflects the sensor rule, not a calibrated probability or independent proof of compromise.</p></div></div>
            <DataTable columns={[
              { key: "title", label: "IDS signature" },
              { key: "severity", label: "Severity", render: (r) => <span className={`severity-pill ${r.severity}`}>{r.severity}</span> },
              { key: "sensor", label: "Sensor" },
              { key: "rule_id", label: "Rule ID" },
              { key: "status", label: "Status" },
              { key: "created_at", label: "Received", render: (r) => new Date(r.created_at).toLocaleString() },
              { key: "actions", label: "Investigation", render: (r) => <button className="secondary-button" type="button" disabled={busy || r.status !== "new"} onClick={() => openLiveInvestigation(r)}>Open case</button> },
            ]} rows={liveFindings} emptyTitle="No live IDS findings yet" emptyDetail="Connect an authorised Suricata sensor and forward EVE alert events. Ordinary flow events are stored but are not automatically labelled malicious." />
            {liveFindings.map((finding) => <details className="content-panel" key={finding.id}>
              <summary>{finding.title} · {finding.rule_id} · {finding.investigation ? "Case open" : "No case yet"}</summary>
              <pre>{JSON.stringify(finding.explanation, null, 2)}</pre>
              {finding.investigation && <form className="workflow-form compact-form" onSubmit={(event) => updateLiveInvestigation(finding, event)}>
                <label>Investigation outcome<select name="outcome" defaultValue={finding.investigation.outcome}>
                  <option value="pending">Pending review</option><option value="true_positive">True positive</option><option value="false_positive">False positive</option><option value="inconclusive">Inconclusive</option>
                </select></label>
                <label className="wide-field">Analyst notes<textarea name="notes" rows="3" defaultValue={finding.investigation.notes || ""} /></label>
                <label className="wide-field">Evidence references (JSON array)<textarea name="evidence" rows="3" defaultValue={JSON.stringify(finding.investigation.evidence || [], null, 2)} spellCheck="false" /></label>
                <p className="upload-hint wide-field">These are structured evidence references only. File uploads, private evidence-object storage and malware scanning are not yet connected to this live sensor case workflow.</p>
                <button className="primary-button" type="submit" disabled={busy}>Save investigation <span>→</span></button>
              </form>}
            </details>)}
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
            ]} rows={investigations} emptyTitle="No investigations opened" emptyDetail="Investigations are opened from persisted alerts. Once an alert exists, record the evidence, analyst notes and outcome here." actionLabel="Review threat alerts" onAction={() => navigateTo("Threat alerts")} />
          </section>}

          {active === "Audit trail" && <section className="content-panel">
            <div className="panel-heading"><div><h3>Read-only audit history</h3><p>System-generated events cannot be edited through the API or Django admin.</p></div></div>
            <DataTable columns={[
              { key: "created_at", label: "Timestamp", render: (r) => new Date(r.created_at).toLocaleString() },
              { key: "actor_username", label: "Actor" }, { key: "action", label: "Action" },
              { key: "entity_type", label: "Record type" }, { key: "summary", label: "Event" },
            ]} rows={auditEvents} emptyTitle="Audit trail is empty" emptyDetail="Dataset, alert and investigation changes will be recorded here." />
          </section>}

          {active === "Dataset Research Audit" && <DatasetResearchAuditPage
            datasets={datasets}
            selectedId={researchDatasetId}
            onSelect={setResearchDatasetId}
          />}
          {active === "Explainability" && <ExplainabilityPage runs={runs} alerts={alerts} />}
          {active === "Model evaluation" && <ModelEvaluationPage runs={runs} onNavigate={navigateTo} />}
          {active === "Threat analytics" && <ThreatAnalyticsPage runs={runs} alerts={alerts} investigations={investigations} onNavigate={navigateTo} />}
          {active === "Model comparison" && <ModelComparisonPage runs={runs} onNavigate={navigateTo} />}
          {active === "Research reports" && <ResearchReportsPage runs={runs} alerts={alerts} auditEvents={auditEvents} datasets={datasets} onNavigate={navigateTo} />}
          {active === "System health" && <SystemHealthPage health={systemHealth} apiStatus={apiStatus} overview={overview} runs={runs} />}
          {active === "Billing" && <BillingPage billing={billingData} onStartPayment={startMpesaPayment} onRefresh={loadWorkspace} busy={busy} />}
          {active === "User management" && isAdministrator && <UserManagementPage />}
          <footer className="page-footer"><span>SentinelAI · Network security platform</span><span>NO UNVERIFIED DETECTION METRICS ARE DISPLAYED</span></footer>
        </section>
      </main>
    </div>
  );
}



function BillingPage({ billing, onStartPayment, onRefresh, busy }) {
  const [phoneNumber, setPhoneNumber] = useState("");
  const subscription = billing?.subscription || { plan: "free", status: "active" };
  const payments = billing?.payments || [];
  const subscriptionActive = subscription.status === "active";
  const monthlyActive = subscription.plan === "researcher_monthly" && subscriptionActive;
  const annualActive = subscription.plan === "researcher_annual" && subscriptionActive;
  const paidPlan = monthlyActive || annualActive;
  const expiresAt = subscription.expires_at ? new Date(subscription.expires_at).toLocaleString() : null;
  const checkout = (planCode) => <div className="billing-checkout">
    <label htmlFor={`billing-phone-${planCode}`}>M-Pesa phone number</label>
    <input id={`billing-phone-${planCode}`} type="tel" autoComplete="tel" value={phoneNumber} onChange={(event) => setPhoneNumber(event.target.value)} placeholder="0712345678" />
    <button className="primary-button full-button" type="button" disabled={busy || !phoneNumber.trim()} onClick={() => onStartPayment(phoneNumber, planCode)}>{busy ? "Sending request…" : "Pay with M-Pesa"} <span>→</span></button>
    <small>You will receive an STK Push. Enter your M-Pesa PIN on your phone to authorise the payment.</small>
  </div>;

  return <section className="content-panel billing-page">
    <div className="panel-heading">
      <div><h3>Plans and billing</h3><p>Secure subscription payments through Safaricom M-Pesa Daraja. Sandbox mode is for testing only.</p></div>
      <button className="secondary-button" type="button" onClick={onRefresh} disabled={busy}>Refresh status</button>
    </div>
    <div className="billing-current">
      <div><small>CURRENT PLAN</small><strong>{annualActive ? "Researcher Annual" : monthlyActive ? "Researcher Monthly" : "Community"}</strong><span>{paidPlan ? (expiresAt ? `Active until ${expiresAt}` : "Paid plan active") : "Free access · no payment required"}</span></div>
      <span className={paidPlan ? "billing-status active" : "billing-status"}>{subscription.status || "active"}</span>
    </div>
    <div className="billing-plan-grid">
      <article className="billing-plan">
        <div className="billing-plan-top"><small>COMMUNITY</small><span>FREE</span></div>
        <h3>Community</h3><strong className="billing-price">KSh 0</strong><p>For exploring SentinelAI and basic research workflows.</p>
        <ul><li>Basic security workspace</li><li>Limited research access</li><li>No payment required</li></ul>
        <span className="billing-current-label">{!paidPlan ? "Your current plan" : "Available plan"}</span>
      </article>
      <article className="billing-plan">
        <div className="billing-plan-top"><small>RESEARCH ACCESS</small><span>30 DAYS</span></div>
        <h3>Researcher Monthly</h3><strong className="billing-price">KSh 500 <small>/ 30 days</small></strong>
        <p>Flexible monthly access for researchers who need advanced SentinelAI capabilities.</p>
        <ul><li>Advanced dataset research audits</li><li>Model evaluation and comparison</li><li>Explainability and research reports</li><li>30 days after verified payment</li></ul>
        {monthlyActive ? <span className="billing-current-label">Your current plan</span> : checkout("researcher_monthly")}
      </article>
      <article className="billing-plan featured">
        <div className="billing-plan-top"><small>BEST ANNUAL VALUE</small><span>12 MONTHS</span></div>
        <h3>Researcher Annual</h3><strong className="billing-price">KSh 5,000 <small>/ year</small></strong>
        <p>One full year of advanced research access at a lower effective monthly cost.</p>
        <ul><li>Everything in Researcher Monthly</li><li>12 months of access after verified payment</li><li>Save KSh 1,000 versus 12 monthly payments</li><li>One annual payment through M-Pesa</li></ul>
        {annualActive ? <span className="billing-current-label">Your current plan</span> : checkout("researcher_annual")}
      </article>
    </div>
    <div className="billing-notice"><strong>Payment verification and renewal</strong><p>SentinelAI activates or extends a paid subscription only after Safaricom confirms the transaction and the backend verifies the STK payment. Do not share your M-Pesa PIN with anyone.</p><p>Subscriptions renew manually. No automatic deductions are made. A verified renewal extends any currently active subscription from its existing expiry date.</p></div>
    <div className="section-title-row"><div><h3>Payment history</h3><p>Your latest M-Pesa subscription transactions.</p></div></div>
    <DataTable columns={[
      { key: "created_at", label: "Date", render: (item) => item.created_at ? new Date(item.created_at).toLocaleString() : "—" },
      { key: "plan", label: "Plan", render: (item) => item.plan === "researcher_annual" ? "Researcher Annual" : item.plan === "researcher_monthly" ? "Researcher Monthly" : item.plan },
      { key: "amount", label: "Amount", render: (item) => `KSh ${Number(item.amount).toLocaleString()}` },
      { key: "phone_number", label: "Phone" },
      { key: "status", label: "Status" },
      { key: "receipt", label: "M-Pesa receipt", render: (item) => item.receipt || "Pending" },
    ]} rows={payments.map((item) => ({ ...item, id: item.id }))} emptyTitle="No payments yet" emptyDetail="Your M-Pesa subscription transactions will appear here after checkout." />
    <p className="upload-hint">Annual pricing is KSh 5,000 for 365 days of access, compared with KSh 6,000 for twelve monthly payments. Institutional plans are not offered until team workspaces and institution-level controls are implemented.</p>
  </section>;
}

function DatasetResearchAuditPage({ datasets, selectedId, onSelect }) {
  const dataset = datasets.find((item) => item.id === selectedId) || datasets[0];
  const audit = dataset?.validation_report?.research_audit;
  const findings = audit?.findings || [];
  const numeric = audit?.numeric_missing_and_infinite || [];
  const [numericQuery, setNumericQuery] = useState("");
  const [showAllNumeric, setShowAllNumeric] = useState(false);
  const flaggedNumeric = numeric.filter((item) => Number(item.missing_values || 0) > 0 || Number(item.infinite_values || 0) > 0);
  const visibleNumeric = (showAllNumeric ? numeric : flaggedNumeric).filter((item) => item.column.toLowerCase().includes(numericQuery.trim().toLowerCase()));
  const publisherUrl = dataset?.source === "UNSW-NB15" ? "https://research.unsw.edu.au/projects/unsw-nb15-dataset" : dataset?.source === "CICIDS2017" ? "https://www.unb.ca/cic/datasets/ids-2017.html" : "";
  return <section className="content-panel">
    <div className="panel-heading"><div><h3>Dataset research audit</h3><p>Evidence-based checks on the stored CSV. This audit does not approve a dataset, remove features or train a model.</p></div></div>
    {!datasets.length ? <EmptyState title="No datasets available" detail="Upload a labelled CSV in the Datasets workspace before running a research audit." /> : <>
      <div className="workflow-form compact-form">
        <label className="wide-field">Select dataset
          <select value={dataset?.id || ""} onChange={(event) => onSelect(event.target.value)}>
            {datasets.map((item) => <option key={item.id} value={item.id}>{item.name} · {item.status}</option>)}
          </select>
        </label>
      </div>
      {!audit ? <EmptyState title="Research audit is queued" detail="The scheduled private-data worker will inspect this validated CSV. Refresh this page after the worker completes; no findings are assumed in advance." /> : <>
        <div className="health-grid">
          <article className="health-card"><small>Rows examined</small><strong>{Number(audit.rows_examined || 0).toLocaleString()}</strong><p>Actual CSV rows processed by the audit.</p></article>
          <article className="health-card"><small>Exact duplicate rows</small><strong>{Number(audit.exact_duplicate_rows_after_first_occurrence || 0).toLocaleString()}</strong><p>Repeated full rows after the first occurrence.</p></article>
          <article className="health-card"><small>Repeated feature vectors</small><strong>{audit.duplicate_feature_rows_after_first_occurrence == null ? "Pending v2 audit" : Number(audit.duplicate_feature_rows_after_first_occurrence).toLocaleString()}</strong><p>Feature-identical rows, excluding the target label.</p></article>
          <article className="health-card"><small>Conflicting-label groups</small><strong>{audit.conflicting_label_duplicate_groups == null ? "Pending v2 audit" : Number(audit.conflicting_label_duplicate_groups).toLocaleString()}</strong><p>Identical feature vectors associated with different labels.</p></article>
          <article className="health-card"><small>Numeric columns reviewed</small><strong>{numeric.length}</strong><p>Columns assessed for missing and infinite values.</p></article>
          <article className="health-card"><small>Review state</small><strong>Human review required</strong><p>Audit completion is not research approval.</p></article>
        </div>
        <div className="visual-chart-grid">
          <ChartPanel title="Dataset integrity snapshot" subtitle="Recorded audit counts for this selected dataset."><BarChart items={[{label:"Exact duplicate rows",value:Number(audit.exact_duplicate_rows_after_first_occurrence||0)},{label:"Repeated feature rows",value:Number(audit.duplicate_feature_rows_after_first_occurrence||0)},{label:"Conflicting-label groups",value:Number(audit.conflicting_label_duplicate_groups||0)}]}/></ChartPanel>
          <ChartPanel title="Audit coverage" subtitle="Share of numeric columns with no missing or infinite values."><CircularMetric value={numeric.length ? numeric.filter((item)=>Number(item.missing_values||0)===0 && Number(item.infinite_values||0)===0).length/numeric.length*100 : 0} label="CLEAN COLUMNS" detail={`${numeric.filter((item)=>Number(item.missing_values||0)===0 && Number(item.infinite_values||0)===0).length} of ${numeric.length} inspected numeric columns have no missing or infinite values.`}/></ChartPanel>
        </div>
        <div className="section-title-row"><div><h3>Feature and data findings</h3><p>Each item is a review prompt supported by the stored CSV inspection.</p></div></div>
        <DataTable columns={[
          { key: "column", label: "Column" },
          { key: "finding", label: "Observed evidence" },
          { key: "severity", label: "Review level" },
          { key: "recommendation", label: "Next step" },
        ]} rows={findings.map((item, index) => ({ ...item, id: String(index), column: item.column === "__feature_rows__" ? "Repeated feature vectors" : item.column === "__rows__" ? "Exact duplicate rows" : item.column, severity: item.severity || "review" }))} emptyTitle="No flagged patterns were found by these checks" emptyDetail="This is not proof that the dataset is leakage-free. Review provenance, capture design and split strategy separately." />
        {audit.duplicate_feature_comparison && <div className="analytics-card">
          <h3>Fwd Header Length comparison</h3>
          <div className="status-list">
            <div><span>Rows compared</span><b>{Number(audit.duplicate_feature_comparison.compared_rows).toLocaleString()}</b></div>
            <div><span>Equal values</span><b>{Number(audit.duplicate_feature_comparison.equal_rows).toLocaleString()}</b></div>
            <div><span>Exact match across all rows</span><b>{audit.duplicate_feature_comparison.exact_match ? "Yes" : "No"}</b></div>
          </div>
        </div>}
        {audit.destination_port_analysis && <div className="analytics-card">
          <h3>Destination Port distribution</h3>
          <p className="upload-hint">{audit.destination_port_analysis.interpretation}</p>
          <DataTable columns={[
            { key: "port", label: "Port" }, { key: "rows", label: "Rows" },
            { key: "labels", label: "Label counts", render: (item) => Object.entries(item.label_counts || {}).map(([label, count]) => label + ": " + count.toLocaleString()).join(" · ") },
          ]} rows={(audit.destination_port_analysis.most_frequent_ports_by_label || []).map((item, index) => ({ ...item, id: String(index) }))} emptyTitle="No destination-port values" />
        </div>}
        <div className="section-title-row"><div><h3>Numeric data quality</h3><p>{numeric.length} numeric columns checked · {flaggedNumeric.length} columns contain missing or infinite values.</p></div><span className="section-note">CSV INSPECTION</span></div>
        <div className="audit-table-controls"><label>Find a numeric column<input value={numericQuery} onChange={(event) => setNumericQuery(event.target.value)} placeholder="Search column names…" /></label><button className="secondary-button" type="button" onClick={() => setShowAllNumeric((value) => !value)}>{showAllNumeric ? "Show flagged only" : `Show all ${numeric.length} columns`}</button></div>
        {visibleNumeric.length ? <DataTable columns={[
          { key: "column", label: "Numeric column" },
          { key: "missing_values", label: "Missing values" },
          { key: "infinite_values", label: "Infinite values" },
        ]} rows={visibleNumeric.map((item, index) => ({ ...item, id: String(index) }))} /> : <EmptyState title={numericQuery ? "No matching columns" : "No numeric quality issues detected"} detail={numericQuery ? "Try another column name." : "All inspected numeric columns had zero missing and zero infinite values."} />}
        <div className="analytics-card">
          <h3>Dataset source and integrity</h3>
          <div className="status-list">
            <div><span>Registered source</span><b>{dataset.source || "Not recorded"}</b></div>
            <div><span>Original file</span><b>{dataset.file_name || "Not recorded"}</b></div>
            <div><span>Target column</span><b>{dataset.target_column || "Not recorded"}</b></div>
            <div><span>SHA-256</span><b className="hash-value">{dataset.sha256 || "Not available"}</b></div>
            <div><span>Registration date</span><b>{dataset.created_at ? new Date(dataset.created_at).toLocaleString() : "Not recorded"}</b></div>
          </div>
          {dataset.notes && <p className="upload-hint">Reviewer / provenance notes: {dataset.notes}</p>}
          <p className="upload-hint">This production audit did not alter the registered source file. Exploratory CI benchmark runs are separate records and do not approve or train this production dataset.</p>
          {publisherUrl && <a className="admin-link" href={publisherUrl} target="_blank" rel="noreferrer">Open official dataset publisher page ↗</a>}
        </div>
        <div className="analytics-card">
          <h3>Audit limitations and approval gate</h3>
          <ul>{(audit.limitations || []).map((item, index) => <li key={index}>{item}</li>)}</ul>
          <div className="status-list">
            <div><span>Audit completed</span><b>{audit.completed_at ? new Date(audit.completed_at).toLocaleString() : "Recorded"}</b></div>
            <div><span>Dataset approval</span><b>{dataset.status === "approved" ? "Previously approved" : "Not approved"}</b></div>
            <div><span>Source changes from this audit</span><b>None — original file preserved</b></div>
          </div>
        </div>
      </>}
    </>}
  </section>;
}

function ExplainabilityPage({ runs, alerts }) {
  const completed = runs.find((run) => run.status === "completed" && run.summary?.shap_global_top_features);
  const globalFeatures = completed?.summary?.shap_global_top_features || [];
  return <section className="content-panel">
    <div className="panel-heading"><div><h3>Explainability laboratory</h3><p>SHAP values describe the fitted model's behaviour; they are not causal evidence.</p></div></div>
    {!completed ? <EmptyState title="No completed explainable run" detail="Queue an approved dataset and run the background worker. Global and per-alert explanations will appear here." /> : <>
      <div className="status-list"><div><span>Latest completed run</span><b>{String(completed.id).slice(0, 8)}</b></div><div><span>Explanation method</span><b>{completed.summary?.experiment?.inference?.explanation_method || "SHAP"}</b></div><div><span>Explained test rows</span><b>{completed.summary?.experiment?.inference?.shap_explained_rows ?? 0}</b></div><div><span>Sample scope</span><b>{completed.summary?.experiment?.inference?.shap_sample_scope || "Bounded sample"}</b></div></div>
      <div className="section-title-row"><div><h3>Global top features</h3><p>Mean absolute SHAP contribution across the bounded explained sample, not the full dataset.</p></div></div>
      <DataTable columns={[{ key: "feature", label: "Transformed feature" }, { key: "mean_absolute_shap", label: "Mean |SHAP|", render: (r) => Number(r.mean_absolute_shap).toFixed(6) }]} rows={globalFeatures.map((item, index) => ({ ...item, id: String(index) }))} />
    </>}
    <div className="section-title-row"><div><h3>Exploratory benchmark explanations</h3><p>Top-ranked features from the repository’s bounded 25-record SHAP samples. These are CI research notes, not explanations for production alerts.</p></div></div>
    <div className="health-grid">{researchBenchmarks.map((benchmark) => <article className="health-card" key={benchmark.id}><small>{benchmark.name} · SHAP sample</small><strong>{benchmark.shapFeatures.slice(0, 3).join(" · ")}</strong><p>Top reported features: {benchmark.shapFeatures.join(", ")}.</p><a className="admin-link" href={benchmark.reportUrl} target="_blank" rel="noreferrer">Open benchmark record ↗</a></article>)}</div>
    <div className="section-title-row"><div><h3>Per-alert explanations</h3><p>Top contributing transformed features for each model-generated alert.</p></div></div>
    <DataTable columns={[
      { key: "predicted_label", label: "Predicted class" },
      { key: "severity", label: "Triage band" },
      { key: "record_reference", label: "CSV data row" },
      { key: "top_features", label: "Top SHAP features", render: (r) => (r.explanation?.shap?.top_features || []).map((item) => item.feature).join(", ") || "—" },
    ]} rows={alerts.filter((alert) => alert.explanation?.shap)} emptyTitle="No per-alert explanations" emptyDetail="Explainable alerts will appear after a completed worker run." />
  </section>;
}

function ModelEvaluationPage({ runs, onNavigate }) {
  const completed = runs.filter((run) => run.status === "completed" && run.summary?.experiment?.experiment?.final_test_results);
  return <section className="content-panel">
    <div className="panel-heading"><div><h3>Model evaluation</h3><p>Production metrics are read from completed workspace runs. Repository CI benchmark records are shown separately and labelled exploratory.</p></div></div>
    {completed.length > 0 && <div className="visual-chart-grid">
      <ChartPanel title="Latest model performance" subtitle="Metrics from the most recent completed production run."><BarChart items={["accuracy","precision_macro","recall_macro","f1_macro"].map((key)=>({label:key.replace("_"," ").replace(/\b\w/g,(c)=>c.toUpperCase()),value:Number(completed[0].summary?.experiment?.experiment?.final_test_results?.[key] || 0)*100}))} valueSuffix="%"/></ChartPanel>
      <ChartPanel title="Model score indicator" subtitle="Latest recorded macro-F1 score."><CircularMetric value={Number(completed[0].summary?.experiment?.experiment?.final_test_results?.f1_macro || 0)*100} label="MACRO F1" detail="Calculated from the latest completed workspace run."/></ChartPanel>
    </div>}
    <DataTable columns={[
      { key: "model_version", label: "Run version" },
      { key: "selected_model", label: "Selected candidate", render: (r) => r.summary?.experiment?.experiment?.selected_model || "—" },
      { key: "accuracy", label: "Test accuracy", render: (r) => formatMetric(r.summary?.experiment?.experiment?.final_test_results?.accuracy) },
      { key: "roc_auc", label: "ROC-AUC", render: (r) => formatMetric(r.summary?.experiment?.experiment?.final_test_results?.roc_auc_ovr_macro) },
      { key: "pr_auc", label: "PR-AUC", render: (r) => formatMetric(r.summary?.experiment?.experiment?.final_test_results?.pr_auc_macro) },
      { key: "macro_f1", label: "Test macro F1", render: (r) => formatMetric(r.summary?.experiment?.experiment?.final_test_results?.f1_macro) },
      { key: "benign_fpr", label: "Test benign FPR", render: (r) => formatMetric(r.summary?.experiment?.experiment?.final_test_results?.benign_false_positive_rate) },
      { key: "throughput", label: "Test rows / sec", render: (r) => formatMetric(r.summary?.experiment?.experiment?.final_test_results?.prediction_rows_per_second) },
      { key: "alerts", label: "Alerts stored", render: (r) => r.summary?.alert_count ?? 0 },
      { key: "status", label: "Status" },
    ]} rows={completed.map((run) => ({ ...run, id: run.id }))} emptyTitle="No production workspace runs yet" emptyDetail="This account has no completed detection runs. The separately listed repository CI experiments below are exploratory benchmark evidence, not production workspace runs." actionLabel="Open detection runs" onAction={() => onNavigate("Detection runs")} />
    <div className="section-title-row"><div><h3>Per-class test performance</h3><p>Class-level precision, recall, F1 and support from each completed run.</p></div></div>
    <DataTable columns={[
      { key: "run", label: "Run", render: (r) => String(r.run_id).slice(0, 8) },
      { key: "class_name", label: "Class" }, { key: "precision", label: "Precision", render: (r) => formatMetric(r.precision) },
      { key: "recall", label: "Recall", render: (r) => formatMetric(r.recall) },
      { key: "f1", label: "F1", render: (r) => formatMetric(r.f1_score) }, { key: "support", label: "Support" },
    ]} rows={completed.flatMap((run) => Object.entries(run.summary?.experiment?.experiment?.final_test_results?.per_class || {}).map(([class_name, metrics], index) => ({ id: `${run.id}-${index}`, run_id: run.id, class_name, ...metrics })))} emptyTitle="No per-class results" emptyDetail="Per-class metrics appear after a completed experiment." />
    <div className="section-title-row"><div><h3>Confusion matrices</h3><p>Actual rows and predicted columns, using the class order recorded in each run manifest.</p></div></div>
    {completed.length ? completed.map((run) => {
      const metrics = run.summary?.experiment?.experiment?.final_test_results || {};
      return <div className="analytics-card" key={run.id}><h3>Run {String(run.id).slice(0, 8)} · {metrics.class_labels?.join(" / ") || "Classes"}</h3><pre className="matrix-output">{(metrics.confusion_matrix || []).map((row) => row.join("   ")).join("\n") || "No confusion matrix recorded"}</pre></div>;
    }) : <EmptyState title="No production confusion matrices yet" detail="The CI benchmark summaries shown below contain aggregate metrics. Open their linked run records for detailed benchmark matrices; production matrices appear after a completed workspace run." />}
    <div className="section-title-row"><div><h3>Repository CI benchmark evidence</h3><p>Completed exploratory runs from fixed-seed GitHub Actions workflows. These are separate from production workspace records.</p></div><span className="section-note">NOT PRODUCTION RUNS</span></div>
    <div className="benchmark-grid">{researchBenchmarks.map((benchmark) => <BenchmarkCard key={benchmark.id} benchmark={benchmark} />)}</div>
    <p className="upload-hint">These are repeated runs on the same source datasets, not independent scientific replications. CICIDS2017 represents one DDoS scenario and needs stronger capture/session/time review. UNSW-NB15 test false-positive rates remained above the 1% validation target across all three seeds.</p>
    <div className="section-title-row"><div><h3>Metric interpretation</h3><p>Read the false-alert burden alongside aggregate model scores.</p></div></div>
    <div className="metric-guide"><div><strong>Macro-F1</strong><p>Unweighted mean of class-level F1 scores; useful when class sizes differ.</p></div><div><strong>Benign false-positive rate</strong><p>Share of benign test records incorrectly flagged at the validation-selected threshold.</p></div><div><strong>Threshold stability</strong><p>Thresholds are selected on validation data. Test-set results show whether that operating point transfers.</p></div><div><strong>SHAP</strong><p>Explains model behaviour on the sampled records; it does not establish causation.</p></div></div>
    <p className="upload-hint">Production workspace metrics remain separate and will appear here after an approved dataset is processed by the production worker.</p>
  </section>;
}



function UserManagementPage() {
  const adminBase = API_BASE.endsWith("/api") ? API_BASE.slice(0, -4) : API_BASE;
  return <section className="content-panel">
    <div className="panel-heading"><div><h3>User and role administration</h3><p>Manage accounts and role assignments through Django's protected administration site.</p></div></div>
    <div className="health-grid">
      <article className="health-card"><small>ACCOUNT MANAGEMENT</small><strong>Users</strong><p>Create, deactivate and review registered accounts. New public registrations receive Research Evaluator access only.</p><a className="admin-link" href={`${adminBase}/admin/auth/user/`} target="_blank" rel="noreferrer">Open Django user administration ↗</a></article>
      <article className="health-card"><small>ACCESS CONTROL</small><strong>Groups and roles</strong><p>Grant Security Analyst or Administrator access only after verifying the person's responsibilities.</p><a className="admin-link" href={`${adminBase}/admin/auth/group/`} target="_blank" rel="noreferrer">Open Django group administration ↗</a></article>
    </div>
    <p className="upload-hint">Only staff/superuser accounts or members of the Administrator group can access this page. Keep the least-privilege Research Evaluator role as the default for new registrations.</p>
  </section>;
}


function ChartPanel({ title, subtitle, children }) {
  return <section className="analytics-card visual-chart-card"><div className="visual-chart-heading"><div><h3>{title}</h3>{subtitle && <p>{subtitle}</p>}</div><span className="chart-live-tag">WORKSPACE DATA</span></div>{children}</section>;
}

function BarChart({ items, valueSuffix = "", maxValue }) {
  const max = Math.max(1, maxValue || 0, ...items.map((item) => Number(item.value) || 0));
  if (!items.length || !items.some((item) => Number(item.value) > 0)) return <div className="chart-empty">No recorded values to plot yet.</div>;
  return <div className="bar-chart-visual">{items.map((item, index) => <div className="bar-chart-row" key={item.label}><div className="bar-chart-label"><span>{item.label}</span><b>{Number(item.value).toLocaleString()}{valueSuffix}</b></div><div className="bar-chart-track"><span style={{ width: `${Math.max(1, Number(item.value) / max * 100)}%` }} className={`bar-chart-fill chart-tone-${index % 5}`} /></div></div>)}</div>;
}

function DonutChart({ items, centerValue, centerLabel }) {
  const total = items.reduce((sum, item) => sum + Math.max(0, Number(item.value) || 0), 0);
  const colors = ["#00E5FF", "#8B7CFF", "#38D39F", "#F6B84A", "#F16C83"];
  let offset = 0;
  const circumference = 2 * Math.PI * 48;
  return <div className="donut-chart-layout"><div className="donut-visual"><svg viewBox="0 0 120 120" role="img" aria-label={total ? "Proportional distribution chart" : "No chart data"}><circle cx="60" cy="60" r="48" fill="none" stroke="rgba(148,163,184,.15)" strokeWidth="13"/>{items.filter((item) => Number(item.value) > 0).map((item) => { const length = total ? Number(item.value) / total * circumference : 0; const dashOffset = -offset; offset += length; return <circle key={item.label} cx="60" cy="60" r="48" fill="none" stroke={colors[items.indexOf(item) % colors.length]} strokeWidth="13" strokeDasharray={`${length} ${circumference - length}`} strokeDashoffset={dashOffset} transform="rotate(-90 60 60)" />; })}</svg><div className="donut-center"><strong>{centerValue ?? total.toLocaleString()}</strong><small>{centerLabel || "TOTAL"}</small></div></div><div className="donut-legend">{items.map((item, index) => <div key={item.label}><span style={{ background: colors[index % colors.length] }} /><label>{item.label}</label><b>{Number(item.value).toLocaleString()}</b></div>)}</div></div>;
}

function LineChart({ points, valueSuffix = "" }) {
  const values = points.map((point) => Number(point.value) || 0);
  if (points.length < 2 || !values.some(Boolean)) return <div className="chart-empty">Trend line will appear after at least two dates contain recorded activity.</div>;
  const max = Math.max(1, ...values), min = Math.min(0, ...values), width = 640, height = 210, left = 28, right = 18, top = 18, bottom = 34;
  const x = (index) => left + index * (width - left - right) / Math.max(1, points.length - 1);
  const y = (value) => top + (max - value) * (height - top - bottom) / Math.max(1, max - min);
  const line = points.map((point, index) => `${x(index)},${y(Number(point.value) || 0)}`).join(" ");
  const area = `${left},${height-bottom} ${line} ${x(points.length-1)},${height-bottom}`;
  return <div className="line-chart-wrap"><svg viewBox={`0 0 ${width} ${height}`} role="img" aria-label="Recorded activity line chart" preserveAspectRatio="none"><defs><linearGradient id="sentinelLineFill" x1="0" x2="0" y1="0" y2="1"><stop offset="0%" stopColor="#00E5FF" stopOpacity=".28"/><stop offset="100%" stopColor="#00E5FF" stopOpacity="0"/></linearGradient></defs>{[0,1,2,3].map((tick) => <line key={tick} x1={left} x2={width-right} y1={top+tick*(height-top-bottom)/3} y2={top+tick*(height-top-bottom)/3} stroke="rgba(148,163,184,.16)" strokeDasharray="4 5"/>)}<polygon points={area} fill="url(#sentinelLineFill)"/><polyline points={line} fill="none" stroke="#00E5FF" strokeWidth="3.5" strokeLinecap="round" strokeLinejoin="round"/>{points.map((point,index)=><circle key={point.label} cx={x(index)} cy={y(Number(point.value)||0)} r="4" fill="#071321" stroke="#00E5FF" strokeWidth="2"><title>{point.label}: {point.value}{valueSuffix}</title></circle>)}</svg><div className="line-chart-labels"><span>{points[0].label}</span><span>{points[points.length-1].label}</span></div></div>;
}

function CircularMetric({ value, label, detail }) {
  const safe = Math.max(0, Math.min(100, Number(value) || 0));
  return <div className="circular-metric"><div className="circular-meter" style={{ "--meter-value": `${safe * 3.6}deg` }}><div><strong>{Math.round(safe)}%</strong><small>{label}</small></div></div>{detail && <p>{detail}</p>}</div>;
}

function ThreatAnalyticsPage({ runs, alerts, investigations, onNavigate }) {
  const severityOrder = ["critical", "high", "medium", "low"];
  const severityCounts = severityOrder.map((severity) => ({
    id: severity, severity, count: alerts.filter((item) => item.severity === severity).length,
  }));
  const statusCounts = ["new", "investigating", "resolved", "false_positive"].map((status) => ({
    id: status, status, count: alerts.filter((item) => item.status === status).length,
  }));
  const daily = Object.entries(alerts.reduce((acc, alert) => {
    const day = alert.created_at ? new Date(alert.created_at).toISOString().slice(0, 10) : "unknown";
    acc[day] = (acc[day] || 0) + 1;
    return acc;
  }, {})).sort(([a], [b]) => a.localeCompare(b)).slice(-14);
  const maxDaily = Math.max(1, ...daily.map(([, count]) => count));
  return <section className="content-panel">
    <div className="panel-heading"><div><h3>Threat analytics</h3><p>Aggregations from persisted alerts and investigations in this account's workspace. No synthetic counts are added.</p></div></div>
    <div className="status-grid">
      <MetricCard label="TOTAL ALERTS" value={alerts.length} detail="Stored model-generated alerts" tone="blue" />
      <MetricCard label="CRITICAL" value={severityCounts[0].count} detail="Highest triage band" tone="amber" />
      <MetricCard label="OPEN INVESTIGATIONS" value={investigations.filter((item) => item.status !== "resolved").length} detail="Awaiting analyst resolution" tone="green" />
      <MetricCard label="COMPLETED RUNS" value={runs.filter((item) => item.status === "completed").length} detail="Recorded experiments" tone="violet" />
    </div>
    {!alerts.length && <EmptyState title="No production alert activity yet" detail="No persisted alerts are available in this workspace. This is expected until an approved dataset completes a production detection run; repository CI benchmarks do not create workspace alerts." actionLabel="Review dataset research audit" onAction={() => onNavigate("Dataset Research Audit")} />}
    <div className="visual-chart-grid">
      <ChartPanel title="Alert severity" subtitle="Share of persisted alerts by severity."><DonutChart items={severityCounts.map((item) => ({ label: item.severity, value: item.count }))} centerValue={alerts.length} centerLabel="ALERTS"/></ChartPanel>
      <ChartPanel title="Alert workflow status" subtitle="Current distribution of saved alert statuses."><BarChart items={statusCounts.map((item) => ({ label: item.status.replace("_", " "), value: item.count }))}/></ChartPanel>
    </div>
    <ChartPanel title="Alert activity trend" subtitle="Daily alert volume from recorded timestamps."><LineChart points={daily.map(([day,count])=>({label:day.slice(5),value:count}))}/></ChartPanel>
  </section>;
}

function ModelComparisonPage({ runs, onNavigate }) {
  const completed = runs.filter((run) => run.status === "completed" && run.summary?.experiment?.experiment?.final_test_results);
  return <section className="content-panel">
    <div className="panel-heading"><div><h3>Model comparison</h3><p>Compare completed, recorded experiments only. Rows are not comparable when their datasets, splits or evaluation protocols differ.</p></div></div>
    <DataTable columns={[
      { key: "id", label: "Run", render: (r) => String(r.id).slice(0, 8) },
      { key: "dataset", label: "Dataset", render: (r) => r.summary?.experiment?.dataset_provenance?.dataset_name || "Recorded dataset" },
      { key: "candidate", label: "Selected model", render: (r) => r.summary?.experiment?.experiment?.selected_model || "—" },
      { key: "accuracy", label: "Accuracy", render: (r) => formatMetric(r.summary?.experiment?.experiment?.final_test_results?.accuracy) },
      { key: "roc_auc", label: "ROC-AUC", render: (r) => formatMetric(r.summary?.experiment?.experiment?.final_test_results?.roc_auc_ovr_macro) },
      { key: "pr_auc", label: "PR-AUC", render: (r) => formatMetric(r.summary?.experiment?.experiment?.final_test_results?.pr_auc_macro) },
      { key: "precision", label: "Macro precision", render: (r) => formatMetric(r.summary?.experiment?.experiment?.final_test_results?.precision_macro) },
      { key: "recall", label: "Macro recall", render: (r) => formatMetric(r.summary?.experiment?.experiment?.final_test_results?.recall_macro) },
      { key: "f1", label: "Macro F1", render: (r) => formatMetric(r.summary?.experiment?.experiment?.final_test_results?.f1_macro) },
      { key: "fpr", label: "Benign FPR", render: (r) => formatMetric(r.summary?.experiment?.experiment?.final_test_results?.benign_false_positive_rate) },
      { key: "throughput", label: "Test rows/sec", render: (r) => formatMetric(r.summary?.experiment?.experiment?.final_test_results?.prediction_rows_per_second) },
    ]} rows={completed} emptyTitle="No production models to compare yet" emptyDetail="No completed runs are stored in this production workspace. Repository CI benchmarks are shown separately below and must not be treated as a controlled head-to-head comparison." actionLabel="Open detection runs" onAction={() => onNavigate("Detection runs")} />
    <div className="visual-chart-grid">
      <ChartPanel title="Exploratory benchmark macro-F1" subtitle="Published CI summaries. Different datasets and protocols; not a direct ranking."><BarChart items={researchBenchmarks.map((item)=>({label:item.name,value:item.meanMacroF1*100}))} valueSuffix="%"/></ChartPanel>
      <ChartPanel title="Exploratory benign false-positive rate" subtitle="Thresholded CI benchmark rates, kept separate from production runs."><BarChart items={researchBenchmarks.map((item)=>({label:item.name,value:item.fprPercent}))} valueSuffix="%"/></ChartPanel>
    </div>
    <div className="section-title-row"><div><h3>Cross-dataset benchmark context</h3><p>Published CI summaries for two different datasets and protocols. These figures are not a head-to-head model ranking.</p></div><span className="section-note">EXPLORATORY ONLY</span></div>
    <DataTable columns={[
      { key: "name", label: "Dataset / scope" },
      { key: "seedCount", label: "Seeds" },
      { key: "meanMacroF1", label: "Mean test macro-F1", render: (r) => r.meanMacroF1.toFixed(6) },
      { key: "fprPercent", label: "Mean thresholded benign FPR", render: (r) => `${r.fprPercent.toFixed(4)}%` },
      { key: "models", label: "Selected model(s)" },
    ]} rows={researchBenchmarks.map((item) => ({ ...item, id: item.id, models: item.selectedModels }))} />
    <div className="benchmark-grid">{researchBenchmarks.map((benchmark) => <BenchmarkCard key={benchmark.id} benchmark={benchmark} compact />)}</div>
    <p className="upload-hint">The datasets, feature sets, partition designs and class distributions differ. Compare results within each dataset across identical splits; do not rank these two rows as if they were trained and tested under one shared protocol.</p>
  </section>;
}

function csvCell(value) {
  const text = value == null ? "" : String(value);
  return `"${text.replace(/"/g, '""')}"`;
}

function downloadCsv(filename, rows) {
  if (!rows.length) return;
  const headers = Object.keys(rows[0]);
  const content = [headers.map(csvCell).join(","), ...rows.map((row) => headers.map((key) => csvCell(row[key])).join(","))].join("\r\n");
  const blob = new Blob([content], { type: "text/csv;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  link.click();
  URL.revokeObjectURL(url);
}

function ResearchReportsPage({ runs, alerts, auditEvents, datasets }) {
  const completed = runs.filter((run) => run.status === "completed");
  const metricRows = completed.map((run) => {
    const metrics = run.summary?.experiment?.experiment?.final_test_results || {};
    return {
      run_id: run.id,
      model_version: run.model_version,
      selected_model: run.summary?.experiment?.experiment?.selected_model || "",
      dataset: run.summary?.experiment?.dataset_provenance?.dataset_name || "",
      accuracy: metrics.accuracy ?? "",
      precision_macro: metrics.precision_macro ?? "",
      recall_macro: metrics.recall_macro ?? "",
      f1_macro: metrics.f1_macro ?? "",
      benign_false_positive_rate: metrics.benign_false_positive_rate ?? "",
      alerts_created: run.summary?.alert_count ?? 0,
      completed_at: run.completed_at || "",
    };
  });
  const datasetAuditRows = datasets.flatMap((dataset) => (dataset.validation_report?.research_audit?.numeric_missing_and_infinite || []).map((item) => ({ dataset: dataset.name, status: dataset.status, column: item.column, missing_values: item.missing_values, infinite_values: item.infinite_values, sha256: dataset.sha256 })));
  const datasetFindingRows = datasets.flatMap((dataset) => (dataset.validation_report?.research_audit?.findings || []).map((item) => ({ dataset: dataset.name, status: dataset.status, finding: item.column, evidence: item.finding, review_level: item.severity, recommended_action: item.recommendation })));
  const datasetAuditReports = datasets.filter((dataset) => dataset.validation_report?.research_audit);
  const benchmarkRows = researchBenchmarks.flatMap((benchmark) => benchmark.perSeed.map((seed) => ({ dataset: benchmark.name, seed: seed.seed, macro_f1: seed.macroF1, thresholded_benign_fpr_percent: seed.fprPercent, false_alerts: seed.falseAlerts, benign_records: seed.benignRecords, evidence_type: "exploratory GitHub Actions CI" })));
  return <section className="content-panel">
    <div className="panel-heading"><div><h3>Research reports and exports</h3><p>Export persisted workspace evidence and access the source reports behind the repository benchmark summaries.</p></div></div>
    <div className="report-actions">
      <button className="primary-button" type="button" disabled={!metricRows.length} onClick={() => downloadCsv("sentinelai-experiment-results.csv", metricRows)}>Export experiment metrics CSV</button>
      <button className="secondary-button" type="button" disabled={!alerts.length} onClick={() => downloadCsv("sentinelai-alert-register.csv", alerts.map((item) => ({ id: item.id, predicted_label: item.predicted_label, severity: item.severity, score_uncalibrated: item.confidence, status: item.status, created_at: item.created_at })))}>Export alert register CSV</button>
      <button className="secondary-button" type="button" disabled={!auditEvents.length} onClick={() => downloadCsv("sentinelai-audit-history.csv", auditEvents.map((item) => ({ timestamp: item.created_at, actor: item.actor_username, action: item.action, entity_type: item.entity_type, entity_id: item.entity_id, summary: item.summary })))}>Export audit CSV</button>
      <button className="secondary-button" type="button" disabled={!datasetAuditRows.length} onClick={() => downloadCsv("sentinelai-dataset-audit-numeric.csv", datasetAuditRows)}>Export numeric audit CSV</button>
      <button className="secondary-button" type="button" disabled={!datasetFindingRows.length} onClick={() => downloadCsv("sentinelai-dataset-audit-findings.csv", datasetFindingRows)}>Export audit findings CSV</button>
      <button className="secondary-button" type="button" disabled={!datasetAuditReports.length} onClick={() => downloadJson("sentinelai-dataset-research-audit.json", datasetAuditReports.map((dataset) => ({ name: dataset.name, status: dataset.status, sha256: dataset.sha256, research_audit: dataset.validation_report.research_audit })))}>Export full audit JSON</button>
      <button className="secondary-button" type="button" disabled={!benchmarkRows.length} onClick={() => downloadCsv("sentinelai-ci-benchmark-summary.csv", benchmarkRows)}>Export CI benchmark summary</button>
      <button className="secondary-button" type="button" onClick={() => window.print()}>Print / save report as PDF</button>
    </div>
    <div className="status-list"><div><span>Completed experiments available</span><b>{completed.length}</b></div><div><span>Persisted alerts available</span><b>{alerts.length}</b></div><div><span>Audit events available</span><b>{auditEvents.length}</b></div></div>
    <div className="section-title-row"><div><h3>Source benchmark reports</h3><p>Original run records and limitations behind the exploratory metrics.</p></div></div>
    <div className="report-link-list">{researchBenchmarks.map((benchmark) => <article className="report-link-item" key={benchmark.id}><div><strong>{benchmark.name}</strong><p>{benchmark.scope} · {benchmark.runDate} · {benchmark.seedCount} seeds</p></div><div><a className="admin-link" href={benchmark.reportUrl} target="_blank" rel="noreferrer">Repeated-seed summary ↗</a><a className="admin-link" href={benchmark.detailedReportUrl} target="_blank" rel="noreferrer">Individual run record ↗</a><a className="admin-link" href={benchmark.workflowUrl} target="_blank" rel="noreferrer">GitHub workflow ↗</a></div></article>)}</div>
    <p className="upload-hint">CSV exports are data extracts, not a substitute for the complete run manifest. Include provenance, split design, feature decisions and leakage limitations when reporting research findings. Production workspace exports and repository CI benchmark records remain separate.</p>
  </section>;
}

function downloadJson(filename, data) {
  const blob = new Blob([JSON.stringify(data, null, 2)], { type: "application/json;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  link.click();
  URL.revokeObjectURL(url);
}

function SystemHealthPage({ health, apiStatus, overview }) {
  const worker = health?.worker || {};
  const workerValue = worker.status === "online"
    ? "Online"
    : worker.status === "degraded" ? "Degraded"
      : worker.status === "stale" ? "Stale" : "Not verified";
  const workerDetail = worker.last_heartbeat
    ? `Last check-in: ${new Date(worker.last_heartbeat).toLocaleString()} · ${worker.jobs_processed || 0} successful job(s) recorded · ${worker.last_successful_job ? `Last successful job: ${new Date(worker.last_successful_job).toLocaleString()}` : "No successful job recorded yet"}${worker.status === "degraded" && worker.last_error_at ? ` · Latest failed run: ${new Date(worker.last_error_at).toLocaleString()}` : ""}`
    : worker.schema_available === false
      ? "Worker heartbeat migration is not applied, so worker availability cannot be verified."
      : "No worker check-in has been recorded yet. The worker is not assumed online.";
  const checks = [
    { label: "Django API", value: health?.status === "ok" ? "Healthy" : apiStatus, detail: health?.message || "Live health endpoint response" },
    { label: "PostgreSQL", value: health?.database || "Not verified", detail: "Connection check performed by the API" },
    { label: "Background ML worker", value: workerValue, detail: workerDetail },
    { label: "Research records", value: overview ? "Available" : "Not loaded", detail: "Counts are scoped to the signed-in workspace" },
  ];
  return <section className="content-panel">
    <div className="panel-heading"><div><h3>System health</h3><p>Worker availability is based on a persisted check-in within the last 30 minutes, not merely on queued or completed run records.</p></div><button className="secondary-button" type="button" onClick={() => window.location.reload()}>Refresh checks</button></div>
    <div className="health-grid">{checks.map((check) => <article className="health-card" key={check.label}><small>{check.label}</small><strong>{check.value}</strong><p>{check.detail}</p></article>)}</div>
    {health?.message && <p className="upload-hint">{health.message}</p>}
  </section>;
}

function BenchmarkCard({ benchmark, compact = false }) {
  return <article className="benchmark-card">
    <div className="benchmark-card-heading"><div><small>EXPLORATORY CI · NOT PRODUCTION</small><h3>{benchmark.name}</h3><p>{benchmark.scope}</p></div><span className="state-pill">{benchmark.seedCount} fixed seeds</span></div>
    <div className="benchmark-metrics">
      <div><small>Mean held-out macro-F1</small><strong>{benchmark.meanMacroF1.toFixed(6)}</strong><span>Range {benchmark.macroF1Range[0].toFixed(6)}–{benchmark.macroF1Range[1].toFixed(6)}</span></div>
      <div><small>Mean thresholded benign FPR</small><strong>{benchmark.fprPercent.toFixed(4)}%</strong><span>{benchmark.falseAlerts.toLocaleString()} / {benchmark.benignRecords.toLocaleString()} benign records</span></div>
    </div>
    {!compact && <>
      <div className="benchmark-seeds"><strong>Per-seed test evidence</strong>{benchmark.perSeed.map((seed) => <div key={seed.seed}><span>Seed {seed.seed}</span><b>Macro-F1 {seed.macroF1.toFixed(6)}</b><span>Benign FPR {seed.fprPercent.toFixed(4)}%</span></div>)}</div>
      <div className="benchmark-feature-decisions"><strong>Documented feature exclusions in this CI experiment</strong><ul>{benchmark.excludedFeatures.map((feature) => <li key={feature}>{feature}</li>)}</ul></div>
      <p className="benchmark-caveat">{benchmark.caveat}</p>
      <a className="admin-link" href={benchmark.reportUrl} target="_blank" rel="noreferrer">Open repeated-seed summary ↗</a>
      <a className="admin-link" href={benchmark.detailedReportUrl} target="_blank" rel="noreferrer">Open individual run record ↗</a>
      <a className="admin-link" href={benchmark.workflowUrl} target="_blank" rel="noreferrer">Open GitHub Actions run ↗</a>
    </>}
  </article>;
}

function formatMetric(value) {
  return typeof value === "number" && Number.isFinite(value) ? value.toFixed(4) : "—";
}

function OverviewPage({ overview, apiStatus, datasets = [], runs = [], alerts = [], systemHealth, onNavigate }) {
  const totalDatasets = Number(overview?.datasets || 0);
  const validatedDatasets = Number(overview?.validated_datasets || 0);
  const approvedDatasets = Number(overview?.approved_datasets || 0);
  const pendingReview = Math.max(0, validatedDatasets - approvedDatasets);
  const completedRuns = runs.filter((run) => run.status === "completed").length;
  const queuedRuns = runs.filter((run) => run.status === "queued").length;
  const runningRuns = runs.filter((run) => run.status === "running").length;
  const failedRuns = runs.filter((run) => run.status === "failed").length;
  const latestRuns = [...runs].sort((a, b) => new Date(b.updated_at || b.created_at) - new Date(a.updated_at || a.created_at)).slice(0, 4);
  const latestDatasets = [...datasets].sort((a, b) => new Date(b.updated_at || b.created_at) - new Date(a.updated_at || a.created_at)).slice(0, 4);
  const workerHealth = systemHealth?.worker || {};
  const latestHeartbeat = workerHealth.last_heartbeat || null;
  const lastSuccessfulJob = workerHealth.last_successful_job || null;
  const workerStatus = workerHealth.status || "not_verified";
  const datasetStages = [
    { label: "Registered", value: totalDatasets, tone: "blue" },
    { label: "Basic checks passed", value: validatedDatasets, tone: "violet" },
    { label: "Research approved", value: approvedDatasets, tone: "green" },
  ];
  const runStages = [
    { label: "Completed", value: completedRuns, tone: "green" },
    { label: "Queued", value: queuedRuns, tone: "amber" },
    { label: "Running", value: runningRuns, tone: "blue" },
    { label: "Failed", value: failedRuns, tone: "red" },
  ];
  const percent = (value, total) => total > 0 ? Math.round((value / total) * 100) : 0;
  const datasetStatus = (dataset) => {
    const inspection = dataset.validation_report?.validation_state;
    if (inspection === "pending") return "Inspection pending";
    if (inspection === "failed") return "Inspection failed";
    if (dataset.status === "approved") return "Research approved";
    if (dataset.status === "validated") return "Awaiting research approval";
    if (dataset.status === "rejected") return "Rejected";
    return dataset.status || "Not verified";
  };
  const workerLabel = workerStatus === "online"
    ? "Online"
    : workerStatus === "degraded" ? "Degraded"
      : workerStatus === "stale" ? "Heartbeat stale" : "Not verified";
  const workerDetail = latestHeartbeat
    ? `Last check-in: ${new Date(latestHeartbeat).toLocaleString()} · ${lastSuccessfulJob ? `Last successful job: ${new Date(lastSuccessfulJob).toLocaleString()}` : "No successful job recorded yet"}${workerStatus === "degraded" && workerHealth.last_error_at ? ` · Latest failed run: ${new Date(workerHealth.last_error_at).toLocaleString()}` : ""}`
    : workerHealth.schema_available === false
      ? "Worker heartbeat migration is not applied; worker availability cannot be verified."
      : "No persisted worker check-in has been recorded yet.";
  return <>
    <div className="welcome-panel">
      <div className="welcome-copy"><div className="welcome-kicker">EVIDENCE-LED NETWORK SECURITY</div><h2>Clarity behind<br />every security signal.</h2><p>Register datasets, track detection runs, review alerts and document investigations with an auditable analyst workflow.</p><div className="welcome-actions"><span className="quiet-label">No live network monitoring or automated blocking enabled</span></div></div>
      <div className="signal-visual" aria-hidden="true"><div className="signal-ring ring-one" /><div className="signal-ring ring-two" /><div className="signal-ring ring-three" /><div className="signal-core"><span>◎</span></div><span className="signal-point point-one" /><span className="signal-point point-two" /><span className="signal-point point-three" /><span className="signal-caption">MODEL INSIGHT<br /><b>AWAITING VERIFIED DATA</b></span></div>
    </div>
    <div className="overview-quick-actions"><button className="secondary-button" type="button" onClick={() => onNavigate("Datasets")}>Open dataset registry →</button><button className="secondary-button" type="button" onClick={() => onNavigate("Dataset Research Audit")}>Review research audit →</button><button className="secondary-button" type="button" onClick={() => onNavigate("Threat alerts")}>Review alert queue →</button></div>
    <div className="section-title-row"><div><h3>Operational records</h3><p>Persisted workflow counts from the signed-in workspace. Select a metric to open its records.</p></div><span className="section-note">DATABASE SUMMARY</span></div>
    <div className="status-grid">
      <MetricCard label="DATASETS" value={overview?.datasets ?? "—"} detail={`${overview?.validated_datasets ?? 0} basic checks passed · ${overview?.approved_datasets ?? 0} research approved`} tone="blue" onClick={() => onNavigate("Datasets")} />
      <MetricCard label="DETECTION RUNS" value={overview?.detection_runs ?? "—"} detail={`${overview?.active_runs ?? 0} queued or running`} tone="violet" onClick={() => onNavigate("Detection runs")} />
      <MetricCard label="OPEN ALERTS" value={overview?.open_alerts ?? "—"} detail={`${overview?.critical_alerts ?? 0} critical unresolved`} tone="amber" onClick={() => onNavigate("Threat alerts")} />
      <MetricCard label="INVESTIGATIONS" value={overview?.open_investigations ?? "—"} detail="Unresolved investigations" tone="green" onClick={() => onNavigate("Investigations")} />
    </div>
    <div className="visual-chart-grid overview-visual-charts">
      <ChartPanel title="Dataset approval status" subtitle="Current workspace dataset lifecycle."><DonutChart items={[{label:"Approved",value:approvedDatasets},{label:"Awaiting approval",value:pendingReview},{label:"Other / not validated",value:Math.max(0,totalDatasets-approvedDatasets-pendingReview)}]} centerValue={totalDatasets} centerLabel="DATASETS"/></ChartPanel>
      <ChartPanel title="Detection run status" subtitle="Recorded experiment execution states."><BarChart items={runStages.map((item)=>({label:item.label,value:item.value}))}/></ChartPanel>
    </div>
    <div className="section-title-row"><div><h3>Research workflow</h3><p>Progress is based on saved workspace records. Validation and approval are separate gates.</p></div><span className="section-note">CURRENT WORKSPACE</span></div>
    <div className="workflow-progress-panel">
      <div className="workflow-progress-heading"><strong>Dataset approval progress</strong><span>{approvedDatasets} of {totalDatasets} approved</span></div>
      <div className="progress-track" role="progressbar" aria-label="Approved datasets" aria-valuemin="0" aria-valuemax={Math.max(totalDatasets, 1)} aria-valuenow={approvedDatasets}><span style={{ width: `${percent(approvedDatasets, totalDatasets)}%` }} /></div>
      <div className="workflow-progress-stats">
        {datasetStages.map((stage) => <div key={stage.label}><span className={`progress-dot ${stage.tone}`} /><small>{stage.label}</small><b>{stage.value}</b></div>)}
      </div>
      {pendingReview > 0 && <p className="approval-explanation">{pendingReview} dataset{pendingReview === 1 ? "" : "s"} passed basic checks but still require administrator research approval. Review provenance, schema flags and feature/leakage findings in the Dataset registry before approval.</p>}
      {totalDatasets > validatedDatasets && <p className="approval-explanation">{totalDatasets - validatedDatasets} registered dataset{totalDatasets - validatedDatasets === 1 ? "" : "s"} have not yet passed the basic validation gate. Open the registry to inspect pending or failed CSV checks.</p>}
      <div className="workflow-steps">
        <button type="button" onClick={() => onNavigate("Datasets")}><span>01</span><strong>Register dataset</strong><small>{totalDatasets} registered</small></button>
        <button type="button" onClick={() => onNavigate("Dataset Research Audit")}><span>02</span><strong>Validate & inspect</strong><small>{validatedDatasets} basic checks passed</small></button>
        <button type="button" onClick={() => onNavigate("Datasets")}><span>03</span><strong>Human approval</strong><small>{approvedDatasets} approved · {pendingReview} awaiting review</small></button>
        <button type="button" onClick={() => onNavigate("Detection runs")}><span>04</span><strong>Run experiment</strong><small>{runs.length} recorded runs</small></button>
        <button type="button" onClick={() => onNavigate("Threat alerts")}><span>05</span><strong>Review findings</strong><small>{overview?.open_alerts ?? 0} open alerts</small></button>
      </div>
    </div>
    <div className="overview-detail-grid">
      <section className="analytics-card overview-data-card">
        <div className="panel-heading"><div><h3>Dataset registry snapshot</h3><p>Latest registered datasets and their recorded validation state.</p></div><button className="text-link" type="button" onClick={() => onNavigate("Datasets")}>View all →</button></div>
        {latestDatasets.length ? <div className="overview-record-list">{latestDatasets.map((dataset) => <div className="overview-record" key={dataset.id}><div><strong>{dataset.name}</strong><small>{dataset.source || "Source not recorded"} · {Number(dataset.row_count || 0).toLocaleString()} rows · {dataset.feature_count ?? "—"} features</small></div><span className={`state-pill ${dataset.status === "approved" ? "state-good" : dataset.validation_report?.validation_state === "failed" ? "state-bad" : ""}`}>{datasetStatus(dataset)}</span></div>)}</div> : <div className="overview-inline-empty">No dataset records are registered in this workspace yet.</div>}
      </section>
      <section className="analytics-card overview-data-card">
        <div className="panel-heading"><div><h3>Detection run activity</h3><p>Execution status from persisted workspace experiments.</p></div><button className="text-link" type="button" onClick={() => onNavigate("Detection runs")}>View all →</button></div>
        <div className="mini-chart-list" aria-label="Detection run status distribution">
          {runStages.map((stage) => <div className="mini-chart-row" key={stage.label}><div><span>{stage.label}</span><b>{stage.value}</b></div><div className="mini-chart-track"><span className={stage.tone} style={{ width: `${percent(stage.value, runs.length)}%` }} /></div></div>)}
        </div>
        {latestRuns.length ? <div className="overview-record-list">{latestRuns.map((run) => <div className="overview-record" key={run.id}><div><strong>{run.model_version || "Model run"}</strong><small>{run.dataset_name || datasets.find((item) => item.id === run.dataset)?.name || "Dataset reference"} · {new Date(run.updated_at || run.created_at).toLocaleString()}</small></div><span className={`state-pill ${run.status === "completed" ? "state-good" : run.status === "failed" ? "state-bad" : ""}`}>{run.status}</span></div>)}</div> : <div className="overview-inline-empty">No experiments have been queued in this workspace yet.</div>}
      </section>
      <section className="analytics-card overview-data-card">
        <div className="panel-heading"><div><h3>Worker & API availability</h3><p>Separate checks for the web API and background execution process.</p></div><button className="text-link" type="button" onClick={() => onNavigate("System health")}>System health →</button></div>
        <div className="status-list">
          <div><span>Django API</span><b className={apiStatus === "online" && systemHealth?.status === "ok" ? "text-good" : "text-warn"}>{apiStatus === "online" && systemHealth?.status === "ok" ? "Available" : apiStatus}</b></div>
          <div><span>PostgreSQL</span><b className={systemHealth?.database === "connected" ? "text-good" : "text-warn"}>{systemHealth?.database || "Not verified"}</b></div>
          <div><span>ML worker</span><b className="text-warn">{workerLabel}</b></div>
          <div><span>Last successful job</span><b>{lastSuccessfulJob ? new Date(lastSuccessfulJob).toLocaleString() : "Not recorded"}</b></div>
        </div>
        <p className="upload-hint">{workerDetail}</p>
      </section>
      <section className="analytics-card overview-data-card">
        <div className="panel-heading"><div><h3>Threat alert queue</h3><p>Human-reviewed signals generated by completed detection runs.</p></div><button className="text-link" type="button" onClick={() => onNavigate("Threat alerts")}>Open alerts →</button></div>
        {alerts.length ? <div className="overview-record-list">{alerts.slice(0, 4).map((alert) => <div className="overview-record" key={alert.id}><div><strong>{alert.predicted_label}</strong><small>{alert.severity} severity · {new Date(alert.created_at).toLocaleString()}</small></div><span className="state-pill">{alert.status}</span></div>)}</div> : <div className="overview-alert-empty"><strong>No alerts have been recorded.</strong><p>Alerts will appear after a completed detection run stores model-generated findings. CI benchmark results and incoming telemetry do not automatically create production alerts.</p><button className="text-link" type="button" onClick={() => onNavigate("Detection runs")}>Review detection runs →</button></div>}
      </section>
    </div>
    <div className="lower-grid">
      <section className="empty-panel"><div className="panel-heading"><div><h3>Research status</h3><p>Connected services and execution state.</p></div><span className="panel-menu">●</span></div><div className="status-list"><div><span>API service</span><b className={apiStatus === "online" ? "text-good" : "text-warn"}>{apiStatus}</b></div><div><span>Dataset metadata registry</span><b>Connected</b></div><div><span>ML worker availability</span><b className="text-warn">{workerLabel}</b></div><div><span>SHAP explanations</span><b>Worker-integrated · execution not verified</b></div><div><span>CSV file storage</span><b>Private storage configured · access not re-tested here</b></div></div></section>
      <section className="principle-panel"><div className="principle-top"><span className="principle-icon">✳</span><span>OUR PRINCIPLE</span></div><h3>Evidence first.<br />Explanations always.</h3><p>Model predictions are signals for investigation, not proof of malicious activity. Human review remains central to every decision.</p><div className="principle-rule" /><div className="principle-foot"><span>01</span> HUMAN-IN-THE-LOOP BY DESIGN</div></section>
    </div>
  </>;
}

export default App;