import { upload } from "@vercel/blob/client";
import { useCallback, useEffect, useState } from "react";
import { researchBenchmarks } from "./researchBenchmarks.js";

const API_BASE = (import.meta.env.VITE_API_BASE_URL || "http://localhost:8000/api").replace(/\/$/, "");
const navigation = [
  { section: "SECURITY OPERATIONS", label: "Overview", icon: "◫" },
  { section: "SECURITY OPERATIONS", label: "Datasets", icon: "▤" },
  { section: "SECURITY OPERATIONS", label: "Detection runs", icon: "⌁" },
  { section: "SECURITY OPERATIONS", label: "Threat alerts", icon: "⚑" },
  { section: "SECURITY OPERATIONS", label: "Investigations", icon: "⌕" },
  { section: "SECURITY OPERATIONS", label: "Cases", icon: "▣" },
  { section: "SECURITY OPERATIONS", label: "Threat analytics", icon: "◒" },
  { section: "SECURITY OPERATIONS", label: "Threat intelligence", icon: "⌁" },
  { section: "RESEARCH & EVALUATION", label: "Dataset Research Audit", icon: "⌗" },
  { section: "RESEARCH & EVALUATION", label: "Model evaluation", icon: "▥" },
  { section: "RESEARCH & EVALUATION", label: "Cross-dataset evaluation", icon: "⇆" },
  { section: "RESEARCH & EVALUATION", label: "False-alert analysis", icon: "!" },
  { section: "RESEARCH & EVALUATION", label: "Model comparison", icon: "⇄" },
  { section: "RESEARCH & EVALUATION", label: "Explainability", icon: "✳" },
  { section: "RESEARCH & EVALUATION", label: "Research reports", icon: "▧" },
  { section: "RESEARCH & EVALUATION", label: "Research projects", icon: "▣" },
  { section: "GOVERNANCE", label: "Audit trail", icon: "≋" },
  { section: "GOVERNANCE", label: "System health", icon: "⌁" },
  { section: "ACCOUNT", label: "Billing", icon: "KSh" },
  { section: "ACCOUNT", label: "Account security", icon: "⌑" },
  { section: "ACCOUNT", label: "Notifications", icon: "◉" },
];

const pageDescriptions = {
  Overview: "A live summary of registered datasets, experiments and analyst workload.",
  Datasets: "Register private network-flow datasets and track validation, provenance and approval.",
  "Detection runs": "Queue and monitor reproducible experiments using administrator-approved datasets.",
  "Threat alerts": "Review model-generated signals and record their triage status.",
  Investigations: "Document analyst decisions, evidence and outcomes for individual alerts.",
  Cases: "Manage multi-alert cases, assignments, analyst notes and privately stored evidence.",
  "Threat analytics": "Explore trends calculated from persisted workspace alerts and investigations.",
  "Threat intelligence": "Run opt-in, provider-attributed indicator lookups and review stored enrichment records.",
  "Research projects": "Organise research work under personal projects or institution workspaces with explicit membership roles.",
  "Dataset Research Audit": "Inspect dataset quality, duplicate patterns and potential scenario-related risks.",
  "Model evaluation": "Review held-out test metrics from recorded production runs and clearly labelled CI benchmarks.",
  "Cross-dataset evaluation": "Train on one approved dataset and evaluate on a separate approved external dataset using a strict, documented protocol.",
  "False-alert analysis": "Inspect recorded benign false positives, validation thresholds and external test behaviour without inventing missing metrics.",
  "Model comparison": "Compare documented experiments while keeping dataset and split differences visible.",
  Explainability: "Inspect bounded SHAP explanations for recorded experiments and alerts.",
  "Research reports": "Export recorded workspace evidence and access reproducible benchmark reports.",
  "Audit trail": "Review append-only records of workspace actions and approval decisions.",
  "System health": "Check API and database availability and inspect the latest recorded worker activity.",
  Billing: "Manage your SentinelAI plan, M-Pesa payments and subscription history.",
  "Account security": "Review active sign-in sessions and revoke sessions you no longer recognise.",
  Notifications: "Review case, research, billing and account-security updates.",
  "User management": "Manage workspace accounts and role assignments using protected administration.",
};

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
  const verificationRequested = resetParams.get("email-verification") === "1";
  const passwordResetRequested = resetParams.get("password-reset") === "1";
  const [mode, setMode] = useState(verificationRequested ? "verify" : (passwordResetRequested && resetUid && resetToken ? "reset" : "login"));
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
      if (mode === "verify") {
        const result = await apiRequest("/auth/email/verify/", {
          method: "POST",
          body: JSON.stringify({ uid: resetUid, token: resetToken }),
        });
        setNotice(result.detail || "Email verified. You can now sign in.");
        window.history.replaceState({}, "", window.location.pathname);
        setMode("login");
      } else if (mode === "login") {
        const user = await apiRequest("/auth/login/", {
          method: "POST",
          body: JSON.stringify({ username, password }),
        });
        const invitationToken = resetParams.get("token") || "";
        if (resetParams.get("workspace-invite") === "1" && invitationToken) {
          let invitation;
          try {
            invitation = await apiRequest("/workspace-invitations/accept/", {
              method: "POST",
              body: JSON.stringify({ token: invitationToken }),
            });
          } catch (inviteError) {
            await apiRequest("/auth/logout/", { method: "POST", body: "{}" });
            throw inviteError;
          }
          window.history.replaceState({}, "", window.location.pathname);
          onLogin({ ...user, workspaceInvitation: invitation });
        } else {
          onLogin(user);
        }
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
    verify: ["Verify your email.", "Confirm that you own the email address used to register your SentinelAI account."],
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

        {mode === "verify" && <>
          <button className="primary-button full-button" disabled={busy} type="submit">{busy ? "Verifying…" : "Verify email address"} <span>→</span></button>
        </>}

        {mode === "login" && <>
          <label>Username<input autoComplete="username" value={username} onChange={(event) => setUsername(event.target.value)} required /></label>
          <label>Password<input type="password" autoComplete="current-password" value={password} onChange={(event) => setPassword(event.target.value)} required /></label>
          <div className="auth-link-row"><button type="button" className="text-link" onClick={() => changeMode("forgot")}>Forgot password?</button></div>
          {email && <button type="button" className="text-link" disabled={busy} onClick={async () => {
            setBusy(true); setError(""); setNotice("");
            try {
              await ensureCsrf();
              const result = await apiRequest("/auth/email/resend-verification/", {
                method: "POST", body: JSON.stringify({ email }),
              });
              setNotice(result.detail || "If verification is pending, a new link will be sent.");
            } catch (err) {
              setError(err.message || "Could not resend the verification email.");
            } finally { setBusy(false); }
          }}>Resend verification email to {email}</button>}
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

function MetricCard({ label, value, detail, tone = "violet" }) {
  return <article className="status-card">
    <div className="status-card-top"><span className={`status-icon ${tone}`}>◈</span><span className="status-label">{label}</span></div>
    <strong className="status-value">{value ?? "—"}</strong>
    <span className="status-detail">{detail}</span>
  </article>;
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
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [user, setUser] = useState(null);
  const [authReady, setAuthReady] = useState(false);
  const [apiStatus, setApiStatus] = useState("checking");
  const [overview, setOverview] = useState(null);
  const [datasets, setDatasets] = useState([]);
  const [researchDatasetId, setResearchDatasetId] = useState("");
  const [runs, setRuns] = useState([]);
  const [crossDatasetEvaluations, setCrossDatasetEvaluations] = useState([]);
  const [alerts, setAlerts] = useState([]);
  const [investigations, setInvestigations] = useState([]);
  const [cases, setCases] = useState([]);
  const [caseEvents, setCaseEvents] = useState([]);
  const [caseEvidence, setCaseEvidence] = useState([]);
  const [investigationEvents, setInvestigationEvents] = useState([]);
  const [selectedInvestigationId, setSelectedInvestigationId] = useState("");
  const [investigationNote, setInvestigationNote] = useState("");
  const [auditEvents, setAuditEvents] = useState([]);
  const [systemHealth, setSystemHealth] = useState(null);
  const [billingData, setBillingData] = useState(null);
  const [userSessions, setUserSessions] = useState([]);
  const [notifications, setNotifications] = useState([]);
  const [institutionWorkspaces, setInstitutionWorkspaces] = useState([]);
  const [researchProjects, setResearchProjects] = useState([]);
  const [threatIntelRecords, setThreatIntelRecords] = useState([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [datasetForm, setDatasetForm] = useState({ name: "", source: "CICIDS2017", target_column: "Label", notes: "", project: "" });
  const [datasetFile, setDatasetFile] = useState(null);
  const [runForm, setRunForm] = useState({ dataset: "", model_version: "sentinelai-baseline-v1", benign_label: "BENIGN", dataset_version: "", source_url: "", licence: "", download_date: "", feature_decisions: "{}" });
  const [investigationForm, setInvestigationForm] = useState({ alert: "", notes: "" });

  const loadWorkspace = useCallback(async () => {
    if (!user) return;
    setError("");
    try {
      if (active === "Notifications") {
        const data = await apiRequest("/notifications/");
        setNotifications(data.results || data);
      } else if (active === "Account security") {
        const data = await apiRequest("/auth/sessions/");
        setUserSessions(data.sessions || []);
      } else if (active === "Billing") {
        const data = await apiRequest("/billing/");
        setBillingData(data);
      } else if (active === "Overview") {
        const data = await apiRequest("/overview/");
        setOverview(data);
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
        const projectData = await apiRequest("/projects/");
        setResearchProjects(projectData.results || projectData);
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
      } else if (active === "Cases") {
        const [caseData, alertData, eventData, evidenceData, projectData] = await Promise.all([
          apiRequest("/cases/"), apiRequest("/alerts/"), apiRequest("/case-events/"), apiRequest("/case-evidence/"), apiRequest("/projects/"),
        ]);
        setResearchProjects(projectData.results || projectData);
        setCases(caseData.results || caseData);
        setAlerts(alertData.results || alertData);
        setCaseEvents(eventData.results || eventData);
        setCaseEvidence(evidenceData.results || evidenceData);
      } else if (active === "Investigations") {
        const [data, alertData, eventData] = await Promise.all([
          apiRequest("/investigations/"), apiRequest("/alerts/"), apiRequest("/investigation-events/"),
        ]);
        const records = data.results || data;
        setInvestigations(records);
        setAlerts(alertData.results || alertData);
        setInvestigationEvents(eventData.results || eventData);
        setSelectedInvestigationId((current) => records.some((item) => String(item.id) === String(current)) ? current : String(records[0]?.id || ""));
      } else if (active === "Research projects") {
        const [workspaceData, projectData] = await Promise.all([
          apiRequest("/workspaces/"), apiRequest("/projects/"),
        ]);
        setInstitutionWorkspaces(workspaceData.results || workspaceData);
        setResearchProjects(projectData.results || projectData);
      } else if (active === "Threat intelligence") {
        const [recordData, workspaceData] = await Promise.all([
          apiRequest("/threat-intelligence/"), apiRequest("/workspaces/"),
        ]);
        setThreatIntelRecords(recordData.results || recordData);
        setInstitutionWorkspaces(workspaceData.results || workspaceData);
      } else if (active === "Audit trail") {
        const data = await apiRequest("/audit-events/");
        setAuditEvents(data.results || data);
      } else if (active === "Cross-dataset evaluation") {
        const [datasetData, evaluationData] = await Promise.all([
          apiRequest("/datasets/"), apiRequest("/cross-dataset-evaluations/"),
        ]);
        setDatasets(datasetData.results || datasetData);
        setCrossDatasetEvaluations(evaluationData.results || evaluationData);
      } else if (active === "Explainability" || active === "Model evaluation") {
        const [runData, alertData] = await Promise.all([apiRequest("/runs/"), apiRequest("/alerts/")]);
        setRuns(runData.results || runData);
        setAlerts(alertData.results || alertData);
      } else if (["Threat analytics", "False-alert analysis", "Model comparison", "Research reports", "System health"].includes(active)) {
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
    if (!user?.workspaceInvitation) return;
    setNotice(`Joined ${user.workspaceInvitation.workspace} as ${user.workspaceInvitation.role}.`);
    setUser((current) => {
      if (!current) return current;
      const { workspaceInvitation, ...account } = current;
      return account;
    });
  }, [user]);

  useEffect(() => {
    if (!user) return;
    const params = new URLSearchParams(window.location.search);
    const token = params.get("token") || "";
    if (params.get("workspace-invite") !== "1" || !token) return;
    let active = true;
    apiRequest("/workspace-invitations/accept/", {
      method: "POST", body: JSON.stringify({ token }),
    }).then((result) => {
      if (!active) return;
      setNotice(`Joined ${result.workspace} as ${result.role}.`);
      window.history.replaceState({}, "", window.location.pathname);
    }).catch((err) => {
      if (active) setError(err.message || "The workspace invitation could not be accepted.");
    });
    return () => { active = false; };
  }, [user]);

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
          project: datasetForm.project || null,
        }),
      });
      setDatasetForm({ name: "", source: "CICIDS2017", target_column: "Label", notes: "", project: "" });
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

  async function submitCrossDatasetEvaluation(payload) {
    setBusy(true); setError(""); setNotice("");
    try {
      await apiRequest("/cross-dataset-evaluations/", {
        method: "POST",
        body: JSON.stringify(payload),
      });
      setNotice("Cross-dataset evaluation queued. The separate research worker must process it before metrics are available.");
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

  async function createCase(payload) {
    setBusy(true); setError(""); setNotice("");
    try {
      await apiRequest("/cases/", { method: "POST", body: JSON.stringify(payload) });
      setNotice("Case opened. Its timeline and linked alerts are now recorded.");
      await loadWorkspace();
    } catch (err) { setError(err.message); }
    finally { setBusy(false); }
  }

  async function updateCase(item, status) {
    setBusy(true); setError(""); setNotice("");
    try {
      await apiRequest(`/cases/${item.id}/`, { method: "PATCH", body: JSON.stringify({ status }) });
      setNotice("Case status updated and added to the timeline.");
      await loadWorkspace();
    } catch (err) { setError(err.message); }
    finally { setBusy(false); }
  }

  async function patchCase(item, values) {
    setBusy(true); setError(""); setNotice("");
    try {
      await apiRequest("/cases/" + item.id + "/", { method: "PATCH", body: JSON.stringify(values) });
      setNotice("Case record updated and audited.");
      await loadWorkspace();
    } catch (err) { setError(err.message); }
    finally { setBusy(false); }
  }

  async function addCaseNote(caseId, message) {
    setBusy(true); setError(""); setNotice("");
    try {
      await apiRequest("/case-events/", {
        method: "POST", body: JSON.stringify({ case: caseId, message }),
      });
      setNotice("Case note added to the append-only timeline.");
      await loadWorkspace();
    } catch (err) { setError(err.message); }
    finally { setBusy(false); }
  }

  async function uploadCaseEvidence(caseId, file, description) {
    setBusy(true); setError(""); setNotice("");
    try {
      const form = new FormData();
      form.append("case", caseId);
      form.append("file", file);
      form.append("description", description);
      await apiRequest("/case-evidence/", { method: "POST", body: form });
      setNotice("Evidence uploaded to private storage and recorded in the case timeline.");
      await loadWorkspace();
    } catch (err) { setError(err.message); }
    finally { setBusy(false); }
  }

  async function addInvestigationNote(event) {
    event.preventDefault();
    const message = investigationNote.trim();
    if (!selectedInvestigationId || !message) return;
    setBusy(true); setError(""); setNotice("");
    try {
      await apiRequest("/investigation-events/", {
        method: "POST",
        body: JSON.stringify({ investigation: selectedInvestigationId, message }),
      });
      setInvestigationNote("");
      setNotice("Investigation timeline note recorded.");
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

  async function startMpesaPayment(phoneNumber) {
    setBusy(true); setError(""); setNotice("");
    try {
      const result = await apiRequest("/payments/mpesa/stk-push/", {
        method: "POST",
        body: JSON.stringify({ plan: "researcher_monthly", phone_number: phoneNumber }),
      });
      if (!result.payment_id) throw new Error("The payment request was accepted without a payment reference. Refresh billing before trying again.");
      setNotice("M-Pesa prompt sent. Enter your PIN on your phone; SentinelAI is checking the payment status.");
      await loadWorkspace();

      let latest = null;
      for (let attempt = 0; attempt < 20; attempt += 1) {
        await new Promise((resolve) => window.setTimeout(resolve, 3000));
        latest = await apiRequest(`/payments/${result.payment_id}/`);
        if (latest.status === "paid" || latest.status === "failed") break;
      }

      await loadWorkspace();
      if (latest?.status === "paid") {
        setNotice(latest.receipt
          ? `Payment verified by Safaricom. Receipt: ${latest.receipt}. Your Researcher access is being refreshed.`
          : "Payment verified by Safaricom. Your Researcher access is being refreshed.");
      } else if (latest?.status === "failed") {
        setError(latest.result_description || "Safaricom did not confirm this payment. You can review the payment history before trying again.");
      } else {
        setNotice("The payment is still awaiting Safaricom confirmation. Use Refresh status in Billing; do not initiate another payment unless the first request has failed.");
      }
    } catch (err) { setError(err.message); }
    finally { setBusy(false); }
  }

  async function markNotificationRead(notification) {
    setBusy(true); setError(""); setNotice("");
    try {
      await apiRequest(`/notifications/${notification.id}/`, {
        method: "PATCH", body: JSON.stringify({ is_read: !notification.is_read }),
      });
      await loadWorkspace();
    } catch (err) { setError(err.message); }
    finally { setBusy(false); }
  }

  async function revokeUserSession(sessionId) {
    setBusy(true); setError(""); setNotice("");
    try {
      await apiRequest(`/auth/sessions/${sessionId}/`, { method: "DELETE" });
      setNotice("The selected session has been revoked.");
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

  useEffect(() => {
    if (!mobileMenuOpen) return undefined;
    const closeOnEscape = (event) => {
      if (event.key === "Escape") setMobileMenuOpen(false);
    };
    window.addEventListener("keydown", closeOnEscape);
    return () => window.removeEventListener("keydown", closeOnEscape);
  }, [mobileMenuOpen]);

  return (
    <div className="app-shell">
      {mobileMenuOpen && <button className="mobile-menu-backdrop" type="button" aria-label="Close navigation menu" onClick={() => setMobileMenuOpen(false)} />}
      <aside className={`sidebar ${mobileMenuOpen ? "mobile-open" : ""}`} id="sentinel-navigation">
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
          <div className="topbar-leading">
            <button className="mobile-menu-toggle" type="button" aria-label={mobileMenuOpen ? "Close navigation menu" : "Open navigation menu"} aria-expanded={mobileMenuOpen} aria-controls="sentinel-navigation" onClick={() => setMobileMenuOpen((open) => !open)}>
              <span /><span /><span />
            </button>
            <div className="breadcrumb">Workspace <span>/</span> {active}</div>
          </div>
          <div className="topbar-right">
            <span className={`api-indicator ${apiStatus}`}><i /> API {apiStatus}</span>
            <div className="user-chip"><span className="user-avatar">{user.username?.slice(0, 1).toUpperCase()}</span><span>{user.username} · {userRoleLabel}</span></div>
            <button className="signout-button" onClick={signOut} type="button">Sign out</button>
          </div>
        </header>

        <section className="page-content">
          <div className="eyebrow"><span className="eyebrow-line" /> WORKSPACE / {pageSection}</div>
          <div className="page-heading"><div><h1>{pageTitle}</h1><p>{pageDescriptions[active] || "Evidence-led network security workspace."}</p></div><span className="build-tag">RESEARCH PROTOTYPE</span></div>
          {error && <div className="notice error-notice" role="alert">{error}</div>}
          {notice && <div className="notice success-notice" role="status">{notice}</div>}

          {active === "Overview" && <OverviewPage overview={overview} apiStatus={apiStatus} onNavigate={navigateTo} />}
          {active === "Datasets" && <section className="content-panel">
            <div className="panel-heading"><div><h3>Dataset registry</h3><p>Upload a labelled CSV for private storage, structural inspection and provenance recording. An administrator must approve the feature/leakage review before it can be used in a run.</p></div></div>
            {!isResearchEvaluator && <form className="workflow-form" onSubmit={submitDataset}>
              <label>Dataset name<input required value={datasetForm.name} onChange={(e) => setDatasetForm({ ...datasetForm, name: e.target.value })} placeholder="CICIDS2017 selected flows" /></label>
              <label>Source<select value={datasetForm.source} onChange={(e) => setDatasetForm({ ...datasetForm, source: e.target.value })}><option>CICIDS2017</option><option>UNSW-NB15</option><option>Other</option></select></label>
              <label className="wide-field">Labelled CSV file<input key={datasetFile?.name || "no-file"} required type="file" accept=".csv,text/csv" onChange={(e) => setDatasetFile(e.target.files?.[0] || null)} /></label>
              <label>Target column<input required value={datasetForm.target_column} onChange={(e) => setDatasetForm({ ...datasetForm, target_column: e.target.value })} /></label>
              <label>Research project<select value={datasetForm.project} onChange={(e) => setDatasetForm({ ...datasetForm, project: e.target.value })}><option value="">Personal dataset</option>{researchProjects.map((item) => <option key={item.id} value={item.id}>{item.title}</option>)}</select></label>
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

          {active === "Cases" && <CasesPage cases={cases} alerts={alerts} events={caseEvents} evidence={caseEvidence} projects={researchProjects} busy={busy} readOnly={isResearchEvaluator} currentUserId={user.user_id} onCreate={createCase} onPatch={patchCase} onNote={addCaseNote} onUpload={uploadCaseEvidence} />}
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
            ]} rows={investigations.map((item) => ({ ...item, timeline_action: item.id }))} emptyTitle="No investigations opened" emptyDetail="Investigations are opened from persisted alerts. Once an alert exists, record the evidence, analyst notes and outcome here." actionLabel="Review threat alerts" onAction={() => navigateTo("Threat alerts")} />
            {!!investigations.length && <div className="analytics-card" style={{ marginTop: 24 }}>
              <div className="section-title-row"><div><h3>Investigation timeline</h3><p>Append-only notes and system-recorded status or assignment changes for the selected investigation.</p></div></div>
              <label className="field-label">Selected investigation<select value={selectedInvestigationId} onChange={(e) => setSelectedInvestigationId(e.target.value)}>
                {investigations.map((item) => <option key={item.id} value={item.id}>{String(item.id).slice(0, 8)} · {alerts.find((alert) => alert.id === item.alert)?.predicted_label || "Alert"} · {item.status}</option>)}
              </select></label>
              <div className="status-list">{investigationEvents.filter((item) => String(item.investigation) === String(selectedInvestigationId)).map((item) => <div key={item.id} style={{ alignItems: "flex-start", gap: 16 }}><span><b>{item.event_type.replaceAll("_", " ")}</b><br /><small>{new Date(item.created_at).toLocaleString()} · {item.actor_username || "System"}</small><br />{item.message}</span></div>)}</div>
              {!isResearchEvaluator && <form className="workflow-form compact-form" onSubmit={addInvestigationNote}>
                <label>Add an analyst note<textarea value={investigationNote} onChange={(e) => setInvestigationNote(e.target.value)} maxLength={5000} rows={3} placeholder="Record an observation, evidence reference or next action…" /></label>
                <button className="primary-button" type="submit" disabled={busy || !investigationNote.trim()}>Add timeline note <span>→</span></button>
              </form>}
              {isResearchEvaluator && <p className="upload-hint">Research Evaluator access is read-only. An analyst or administrator can add timeline notes.</p>}
            </div>}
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
            onReinspect={isResearchEvaluator ? undefined : retryDatasetInspection}
            busy={busy}
          />}
          {active === "Explainability" && <ExplainabilityPage runs={runs} alerts={alerts} />}
          {active === "Model evaluation" && <ModelEvaluationPage runs={runs} onNavigate={navigateTo} />}
          {active === "Cross-dataset evaluation" && <CrossDatasetEvaluationPage datasets={datasets} evaluations={crossDatasetEvaluations} onSubmit={submitCrossDatasetEvaluation} busy={busy} />}
          {active === "Research projects" && <ResearchProjectsPage workspaces={institutionWorkspaces} projects={researchProjects} onRefresh={loadWorkspace} busy={busy} />}
          {active === "Threat intelligence" && <ThreatIntelligencePage records={threatIntelRecords} workspaces={institutionWorkspaces} onRefresh={loadWorkspace} busy={busy} />}
          {active === "Threat analytics" && <ThreatAnalyticsPage runs={runs} alerts={alerts} investigations={investigations} onNavigate={navigateTo} />}
          {active === "False-alert analysis" && <FalseAlertAnalysisPage runs={runs} onNavigate={navigateTo} />}
          {active === "Model comparison" && <ModelComparisonPage runs={runs} onNavigate={navigateTo} />}
          {active === "Research reports" && <ResearchReportsPage runs={runs} alerts={alerts} auditEvents={auditEvents} datasets={datasets} onNavigate={navigateTo} />}
          {active === "System health" && <SystemHealthPage health={systemHealth} apiStatus={apiStatus} overview={overview} runs={runs} />}
          {active === "Billing" && <BillingPage billing={billingData} onStartPayment={startMpesaPayment} onRefresh={loadWorkspace} busy={busy} />}
          {active === "Account security" && <AccountSecurityPage sessions={userSessions} onRevoke={revokeUserSession} busy={busy} />}
          {active === "Notifications" && <NotificationsPage notifications={notifications} onToggleRead={markNotificationRead} busy={busy} />}
          {active === "User management" && isAdministrator && <UserManagementPage />}
          <footer className="page-footer"><span>SentinelAI · Research prototype</span><span>NO UNVERIFIED DETECTION METRICS ARE DISPLAYED</span></footer>
        </section>
      </main>
    </div>
  );
}





function NotificationsPage({ notifications, onToggleRead, busy }) {
  const unread = notifications.filter((item) => !item.is_read).length;
  return <section className="content-panel">
    <div className="panel-heading"><div><h3>Notifications</h3><p>Updates generated by case workflows, research jobs, verified billing and account-security actions.</p></div><span className="billing-status">{unread} unread</span></div>
    <div className="report-link-list">{notifications.map((item) => <article className="report-link-item" key={item.id}>
      <div><strong>{item.title}</strong><p>{item.message}</p><small>{item.category} · {new Date(item.created_at).toLocaleString()}</small></div>
      <div><span className={item.is_read ? "billing-status" : "billing-status active"}>{item.is_read ? "Read" : "Unread"}</span><button className="secondary-button" type="button" disabled={busy} onClick={() => onToggleRead(item)}>{item.is_read ? "Mark unread" : "Mark read"}</button></div>
    </article>)}{!notifications.length && <p className="quiet-label">No notifications yet. Important case, research, billing and security updates will appear here.</p>}</div>
    <p className="upload-hint">These are in-app notifications. Email delivery is not enabled until a verified sender and delivery/retry configuration are approved.</p>
  </section>;
}

function AccountSecurityPage({ sessions, onRevoke, busy }) {
  return <section className="content-panel">
    <div className="panel-heading"><div><h3>Account security</h3><p>Review active SentinelAI sign-in sessions and revoke sessions that are no longer trusted.</p></div></div>
    <div className="billing-notice"><strong>Session privacy</strong><p>Session identifiers are represented by one-way SHA-256 digests in this interface. Raw Django session keys are never returned. Revoking a session removes its server-side session record; it does not reveal the device's IP address or browser fingerprint.</p></div>
    <DataTable columns={[
      {key:"id",label:"Session reference",render:(item)=>item.id.slice(0,16)+"…"},
      {key:"is_current",label:"This session",render:(item)=>item.is_current ? "Current browser" : "Other session"},
      {key:"expires_at",label:"Expires",render:(item)=>item.expires_at ? new Date(item.expires_at).toLocaleString() : "—"},
      {key:"action",label:"Action",render:(item)=>item.is_current ? "Sign out to end this session" : <button className="secondary-button" type="button" disabled={busy} onClick={()=>onRevoke(item.id)}>Revoke session</button>},
    ]} rows={sessions} emptyTitle="No active sessions found" emptyDetail="Sign in again if you expect to see an active browser session." />
    <p className="upload-hint">If you suspect account compromise, revoke unfamiliar sessions and change your password. Email verification and security-event notifications are still being developed.</p>
  </section>;
}

function BillingPage({ billing, onStartPayment, onRefresh, busy }) {
  const [phoneNumber, setPhoneNumber] = useState("");
  const subscription = billing?.subscription || { plan: "free", status: "active" };
  const payments = billing?.payments || [];
  const paidPlan = subscription.plan === "researcher_monthly" && subscription.status === "active";
  const expiresAt = subscription.expires_at ? new Date(subscription.expires_at).toLocaleString() : null;

  return <section className="content-panel billing-page">
    <div className="panel-heading">
      <div><h3>Plans and billing</h3><p>Secure subscription payments through Safaricom M-Pesa Daraja. Sandbox mode is for testing only.</p></div>
      <button className="secondary-button" type="button" onClick={onRefresh} disabled={busy}>Refresh status</button>
    </div>
    <div className="billing-current">
      <div><small>CURRENT PLAN</small><strong>{paidPlan ? "Researcher" : "Community"}</strong><span>{paidPlan ? (expiresAt ? `Active until ${expiresAt}` : "Paid plan active") : "Free access · no payment required"}</span></div>
      <span className={paidPlan ? "billing-status active" : "billing-status"}>{subscription.status || "active"}</span>
    </div>
    <div className="billing-plan-grid">
      <article className="billing-plan">
        <div className="billing-plan-top"><small>COMMUNITY</small><span>FREE</span></div>
        <h3>Community</h3><strong className="billing-price">KSh 0</strong><p>For exploring SentinelAI and basic research workflows.</p>
        <ul><li>Basic security workspace</li><li>Limited research access</li><li>No payment required</li></ul>
        <span className="billing-current-label">{!paidPlan ? "Your current plan" : "Available plan"}</span>
      </article>
      <article className="billing-plan featured">
        <div className="billing-plan-top"><small>RESEARCH ACCESS</small><span>30 DAYS</span></div>
        <h3>Researcher</h3><strong className="billing-price">KSh 500 <small>/ 30 days</small></strong>
        <p>For researchers who need extended access to SentinelAI research capabilities.</p>
        <ul><li>Advanced dataset research audits</li><li>Model evaluation and comparison</li><li>Cross-dataset evaluation</li><li>Explainability and research reports</li><li>One-month access after verified payment</li></ul>
        {paidPlan ? <span className="billing-current-label">Current paid plan</span> : <div className="billing-checkout">
          <label htmlFor="billing-phone">M-Pesa phone number</label>
          <input id="billing-phone" type="tel" autoComplete="tel" value={phoneNumber} onChange={(event) => setPhoneNumber(event.target.value)} placeholder="0712345678" />
          <button className="primary-button full-button" type="button" disabled={busy || !phoneNumber.trim()} onClick={() => onStartPayment(phoneNumber)}>{busy ? "Sending request…" : "Pay with M-Pesa"} <span>→</span></button>
          <small>You'll receive an STK Push. Enter your M-Pesa PIN on your phone to authorise the payment.</small>
        </div>}
      </article>
    </div>
    <div className="billing-notice"><strong>Payment verification</strong><p>SentinelAI activates a paid subscription only after Safaricom confirms the transaction and the backend verifies the STK payment. Do not share your M-Pesa PIN with anyone.</p><p>Subscriptions currently renew manually. Automatic recurring billing is not enabled.</p></div>
    <div className="section-title-row"><div><h3>Payment history</h3><p>Your latest M-Pesa subscription transactions.</p></div></div>
    <DataTable columns={[
      { key: "created_at", label: "Date", render: (item) => item.created_at ? new Date(item.created_at).toLocaleString() : "—" },
      { key: "plan", label: "Plan" },
      { key: "amount", label: "Amount", render: (item) => `KSh ${Number(item.amount).toLocaleString()}` },
      { key: "phone_number", label: "Phone" },
      { key: "status", label: "Status" },
      { key: "receipt", label: "M-Pesa receipt", render: (item) => item.receipt || "Pending" },
    ]} rows={payments.map((item) => ({ ...item, id: item.id }))} emptyTitle="No payments yet" emptyDetail="Your M-Pesa subscription payments will appear here after you initiate checkout." />
    <p className="upload-hint">The KSh 500 Researcher price is an initial proposed price for testing and validation. Institutional plans are not offered until team workspaces and institution-level controls are implemented.</p>
  </section>;
}

function DatasetResearchAuditPage({ datasets, selectedId, onSelect, onReinspect, busy }) {
  const dataset = datasets.find((item) => item.id === selectedId) || datasets[0];
  const audit = dataset?.validation_report?.research_audit;
  const findings = audit?.findings || [];
  const numeric = audit?.numeric_missing_and_infinite || [];
  const numericRedundancy = audit?.numeric_feature_redundancy || {};
  const [numericQuery, setNumericQuery] = useState("");
  const [showAllNumeric, setShowAllNumeric] = useState(false);
  const flaggedNumeric = numeric.filter((item) => Number(item.missing_values || 0) > 0 || Number(item.infinite_values || 0) > 0);
  const visibleNumeric = (showAllNumeric ? numeric : flaggedNumeric).filter((item) => item.column.toLowerCase().includes(numericQuery.trim().toLowerCase()));
  const classDistribution = dataset?.validation_report?.class_distribution || {};
  const classCounts = Object.values(classDistribution).map((value) => Number(value)).filter((value) => Number.isFinite(value) && value >= 0);
  const majorityClass = classCounts.length ? Math.max(...classCounts) : null;
  const minorityClass = classCounts.length ? Math.min(...classCounts) : null;
  const imbalanceRatio = minorityClass > 0 ? majorityClass / minorityClass : null;
  const duplicateRows = audit?.exact_duplicate_rows_after_first_occurrence;
  const conflictingGroups = audit?.conflicting_label_duplicate_groups;
  const missingNumeric = numeric.reduce((sum, item) => sum + Number(item.missing_values || 0), 0);
  const infiniteNumeric = numeric.reduce((sum, item) => sum + Number(item.infinite_values || 0), 0);
  const publisherUrl = dataset?.source === "UNSW-NB15" ? "https://research.unsw.edu.au/projects/unsw-nb15-dataset" : dataset?.source === "CICIDS2017" ? "https://www.unb.ca/cic/datasets/ids-2017.html" : "";
  return <section className="content-panel">
    <div className="panel-heading"><div><h3>Dataset research audit</h3><p>Evidence-based checks on the stored CSV. This audit does not approve a dataset, remove features or train a model.</p></div><button className="secondary-button" type="button" disabled={busy || !dataset?.id || !onReinspect} onClick={() => onReinspect?.(dataset)}>Refresh full CSV audit</button></div>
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
          <article className="health-card"><small>Class imbalance ratio</small><strong>{imbalanceRatio === null ? "Not available" : `${imbalanceRatio.toFixed(2)}:1`}</strong><p>Largest class count divided by smallest class count, using the uploaded CSV label distribution.</p></article>
          <article className="health-card"><small>Missing numeric values</small><strong>{numeric.length ? missingNumeric.toLocaleString() : "Not assessed"}</strong><p>Sum of missing values in inspected numeric columns only.</p></article>
          <article className="health-card"><small>Infinite numeric values</small><strong>{numeric.length ? infiniteNumeric.toLocaleString() : "Not assessed"}</strong><p>Sum of positive and negative infinite values in inspected numeric columns.</p></article>
          <article className="health-card"><small>Licence review</small><strong>Not independently verified</strong><p>Record the publisher terms and obtain the appropriate permission before use or redistribution.</p></article>
        </div>
        <div className="analytics-card">
          <h3>Class distribution</h3>
          {Object.keys(classDistribution).length ? <DataTable columns={[
            {key:"label",label:"Observed label"},{key:"rows",label:"Rows"},{key:"share",label:"Share of labelled rows"}
          ]} rows={Object.entries(classDistribution).map(([label,count])=>({id:label,label,rows:Number(count),share:Number(count) / Math.max(1,classCounts.reduce((sum,value)=>sum+value,0))})).map((item)=>({...item,share:`${(item.share*100).toFixed(2)}%`}))} /> : <p className="upload-hint">Label distribution was not included in this inspection record.</p>}
          <p className="upload-hint">Class imbalance is a dataset characteristic, not by itself proof of poor quality. Select evaluation metrics and sampling strategies with the research question in mind.</p>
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
        {audit.audit_version < 3 && <div className="billing-notice"><strong>New numeric redundancy checks are available</strong><p>This stored audit predates the current correlation analysis. Select “Refresh full CSV audit” to re-inspect the private source file and calculate the new diagnostics.</p></div>}
        {numericRedundancy.method && <div className="analytics-card">
          <h3>Numeric feature redundancy</h3>
          <p className="upload-hint">Pearson correlation is calculated on a deterministic reservoir sample. Highly correlated pairs are review signals only; no feature is removed automatically.</p>
          <div className="status-list">
            <div><span>Numeric features examined</span><b>{Number(numericRedundancy.numeric_features_examined || 0).toLocaleString()}</b></div>
            <div><span>Rows sampled</span><b>{Number(numericRedundancy.sample_size || 0).toLocaleString()}</b></div>
            <div><span>High-correlation pairs</span><b>{Number(numericRedundancy.high_correlation_pair_count || 0).toLocaleString()}</b></div>
            <div><span>Threshold</span><b>{numericRedundancy.threshold}</b></div>
            <div><span>Feature list truncated</span><b>{numericRedundancy.numeric_features_truncated ? "Yes" : "No"}</b></div>
          </div>
          <DataTable columns={[
            {key:"left_column",label:"Feature A"},
            {key:"right_column",label:"Feature B"},
            {key:"pearson_correlation",label:"Pearson r"},
            {key:"sample_rows_compared",label:"Rows compared"},
            {key:"severity",label:"Review"},
          ]} rows={(numericRedundancy.high_correlation_pairs || []).map((item,index)=>({...item,id:String(index)}))} emptyTitle="No high-correlation numeric pairs detected" emptyDetail="This does not rule out categorical, nonlinear or target-derived leakage." />
          {(numericRedundancy.limitations || []).map((item,index)=><p className="upload-hint" key={index}>{item}</p>)}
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


function CrossDatasetEvaluationPage({ datasets, evaluations, onSubmit, busy }) {
  const approved = datasets.filter((dataset) => dataset.status === "approved" && dataset.source_file);
  const [sourceId, setSourceId] = useState("");
  const [targetId, setTargetId] = useState("");
  const [benignLabel, setBenignLabel] = useState("BENIGN");
  const [datasetVersion, setDatasetVersion] = useState("");
  const [sourceUrl, setSourceUrl] = useState("");
  const [licence, setLicence] = useState("");
  const [downloadDate, setDownloadDate] = useState("");
  const [targetDatasetVersion, setTargetDatasetVersion] = useState("");
  const [targetSourceUrl, setTargetSourceUrl] = useState("");
  const [targetLicence, setTargetLicence] = useState("");
  const [targetDownloadDate, setTargetDownloadDate] = useState("");
  const [featureDecisions, setFeatureDecisions] = useState("{}");
  const [formError, setFormError] = useState("");
  const selectedSource = approved.find((item) => String(item.id) === String(sourceId));
  const selectedTarget = approved.find((item) => String(item.id) === String(targetId));
  const sourceLabels = Object.keys(selectedSource?.validation_report?.class_distribution || {}).sort();
  const targetLabels = Object.keys(selectedTarget?.validation_report?.class_distribution || {}).sort();
  const sameLabels = sourceLabels.length > 0 && sourceLabels.join("\u0000") === targetLabels.join("\u0000");
  const sameTarget = selectedSource && selectedTarget && selectedSource.target_column === selectedTarget.target_column;
  const schemaCompatible = selectedSource && selectedTarget
    && JSON.stringify(selectedSource.validation_report?.columns || []) === JSON.stringify(selectedTarget.validation_report?.columns || []);
  const canQueue = sourceId && targetId && sourceId !== targetId && sameLabels && sameTarget && schemaCompatible
    && datasetVersion.trim() && sourceUrl.trim() && licence.trim() && downloadDate.trim()
    && targetDatasetVersion.trim() && targetSourceUrl.trim() && targetLicence.trim() && targetDownloadDate.trim();

  function submit(event) {
    event.preventDefault();
    setFormError("");
    let decisions;
    try { decisions = JSON.parse(featureDecisions); }
    catch { setFormError("Feature decisions must be valid JSON."); return; }
    if (!decisions || typeof decisions !== "object" || Array.isArray(decisions)) {
      setFormError("Feature decisions must be a JSON object keyed by exact source CSV column names.");
      return;
    }
    onSubmit({
      source_dataset: sourceId,
      target_dataset: targetId,
      model_version: "sentinelai-baseline-v1",
      configuration: {
        benign_label: benignLabel.trim(),
        feature_decisions: decisions,
        provenance: {
          dataset_version: datasetVersion.trim(),
          source_url: sourceUrl.trim(),
          licence: licence.trim(),
          download_date: downloadDate.trim(),
        },
        target_provenance: {
          dataset_version: targetDatasetVersion.trim(),
          source_url: targetSourceUrl.trim(),
          licence: targetLicence.trim(),
          download_date: targetDownloadDate.trim(),
        },
      },
    });
  }

  return <section className="content-panel">
    <div className="panel-heading"><div><h3>Cross-dataset evaluation</h3><p>Train using the source dataset, select the operating threshold on its validation partition, then evaluate once on the separate target dataset.</p></div></div>
    <div className="billing-notice"><strong>Researcher plan required</strong><p>Queueing an external evaluation requires an active, unexpired Researcher subscription. Existing evaluation results remain readable. Both datasets must be approved and owned by this workspace. Feature names and order, target-column name and reviewed class-label set must match exactly. No feature or label mapping is performed. The target dataset is never used for fitting or threshold selection.</p></div>
    <form className="auth-form" onSubmit={submit}>
      <label>Source dataset (training)<select value={sourceId} onChange={(event) => setSourceId(event.target.value)} required><option value="">Select approved source dataset</option>{approved.map((item) => <option key={item.id} value={item.id}>{item.name} · {item.source}</option>)}</select></label>
      <label>Target dataset (external test)<select value={targetId} onChange={(event) => setTargetId(event.target.value)} required><option value="">Select a different approved target dataset</option>{approved.filter((item) => String(item.id) !== String(sourceId)).map((item) => <option key={item.id} value={item.id}>{item.name} · {item.source}</option>)}</select></label>
      {sourceId && targetId && <div className="status-list">
        <div><span>Exact feature schema and order</span><b>{schemaCompatible ? "Compatible" : "Not compatible"}</b></div>
        <div><span>Target-column name</span><b>{sameTarget ? "Compatible" : "Not compatible"}</b></div>
        <div><span>Reviewed class-label set</span><b>{sameLabels ? "Compatible" : "Not compatible"}</b></div>
      </div>}
      <label>Benign class label<input value={benignLabel} onChange={(event) => setBenignLabel(event.target.value)} required maxLength={100} /></label>
      <label>Source dataset version<input value={datasetVersion} onChange={(event) => setDatasetVersion(event.target.value)} required maxLength={160} /></label>
      <label>Source dataset URL<input type="url" value={sourceUrl} onChange={(event) => setSourceUrl(event.target.value)} required /></label>
      <label>Applicable licence / terms<input value={licence} onChange={(event) => setLicence(event.target.value)} required maxLength={500} /></label>
      <label>Actual source download date<input type="date" value={downloadDate} onChange={(event) => setDownloadDate(event.target.value)} required /></label>
      <div className="section-title-row"><div><h3>External test dataset provenance</h3><p>Record the target dataset source independently from the training dataset.</p></div></div>
      <label>Target dataset version<input value={targetDatasetVersion} onChange={(event) => setTargetDatasetVersion(event.target.value)} required maxLength={160} /></label>
      <label>Target dataset URL<input type="url" value={targetSourceUrl} onChange={(event) => setTargetSourceUrl(event.target.value)} required /></label>
      <label>Target dataset licence / terms<input value={targetLicence} onChange={(event) => setTargetLicence(event.target.value)} required maxLength={500} /></label>
      <label>Actual target download date<input type="date" value={targetDownloadDate} onChange={(event) => setTargetDownloadDate(event.target.value)} required /></label>
      <label>Feature decisions JSON<textarea rows={5} value={featureDecisions} onChange={(event) => setFeatureDecisions(event.target.value)} spellCheck="false" /></label>
      {formError && <div className="notice error-notice" role="alert">{formError}</div>}
      <button className="primary-button" type="submit" disabled={busy || !canQueue}>Queue external evaluation <span>→</span></button>
      {!approved.length && <p className="upload-hint">No approved datasets with stored CSV files are available yet. Complete dataset review first.</p>}
      {approved.length > 0 && sourceId && targetId && !canQueue && <p className="upload-hint">The selected datasets must have matching schema, target column and label set. Complete all provenance fields before queueing.</p>}
    </form>
    <div className="section-title-row"><div><h3>Evaluation history</h3><p>External test results are kept separate from source-dataset held-out results.</p></div></div>
    <DataTable columns={[
      {key:"source_dataset_name",label:"Training dataset"},
      {key:"target_dataset_name",label:"External test dataset"},
      {key:"status",label:"Status"},
      {key:"accuracy",label:"External accuracy",render:(item)=>formatMetric(item.summary?.experiment?.experiment?.final_test_results?.accuracy)},
      {key:"macro_f1",label:"External macro F1",render:(item)=>formatMetric(item.summary?.experiment?.experiment?.final_test_results?.f1_macro)},
      {key:"benign_fpr",label:"External benign FPR",render:(item)=>formatMetric(item.summary?.experiment?.experiment?.final_test_results?.benign_false_positive_rate)},
      {key:"created_at",label:"Queued",render:(item)=>item.created_at ? new Date(item.created_at).toLocaleString() : "—"},
    ]} rows={evaluations} emptyTitle="No cross-dataset evaluations yet" emptyDetail="Queue an evaluation after two compatible datasets have received human research approval." />
    {evaluations.filter((item) => item.status === "failed").map((item) => <div className="notice error-notice" key={item.id}>{item.summary?.error || "Cross-dataset evaluation failed. Review worker logs."}</div>)}
    <p className="upload-hint">Results are specific to the recorded source/target pair and protocol. They are not pooled with other datasets or presented as independent replication. Temporal, capture and institution-level distribution shifts still require separate research review.</p>
  </section>;
}

function ModelEvaluationPage({ runs, onNavigate }) {
  const completed = runs.filter((run) => run.status === "completed" && run.summary?.experiment?.experiment?.final_test_results);
  return <section className="content-panel">
    <div className="panel-heading"><div><h3>Model evaluation</h3><p>Production metrics are read from completed workspace runs. Repository CI benchmark records are shown separately and labelled exploratory.</p></div></div>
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
    <div className="analytics-grid">
      <div className="analytics-card"><h3>Alert severity distribution</h3>{severityCounts.map((item) => <div className="bar-row" key={item.id}><span>{item.severity}</span><div className="bar-track"><i style={{ width: `${alerts.length ? item.count / alerts.length * 100 : 0}%` }} /></div><b>{item.count}</b></div>)}</div>
      <div className="analytics-card"><h3>Alert workflow status</h3>{statusCounts.map((item) => <div className="bar-row" key={item.id}><span>{item.status.replace("_", " ")}</span><div className="bar-track"><i style={{ width: `${alerts.length ? item.count / alerts.length * 100 : 0}%` }} /></div><b>{item.count}</b></div>)}</div>
    </div>
    <div className="analytics-card trend-card"><h3>Alert activity by day</h3>{daily.length ? daily.map(([day, count]) => <div className="bar-row" key={day}><span>{day}</span><div className="bar-track"><i style={{ width: `${count / maxDaily * 100}%` }} /></div><b>{count}</b></div>) : <EmptyState title="No alert activity yet" detail="Daily activity will appear after real detection runs create persisted alerts." />}</div>
  </section>;
}


function FalseAlertAnalysisPage({ runs, onNavigate }) {
  const completed = runs.filter((run) => run.status === "completed");
  const evaluations = completed.map((run) => {
    const experiment = run.summary?.experiment?.experiment || {};
    const final = experiment.final_test_results || {};
    const binary = final.binary_alert_metrics || {};
    const threshold = experiment.threshold_selection || {};
    const validation = threshold.validation_metrics || {};
    return { run, experiment, final, binary, threshold, validation };
  }).filter((item) => Object.keys(item.binary).length > 0);

  const totalBenign = evaluations.reduce((sum, item) => sum + (Number(item.binary.benign_rows) || 0), 0);
  const totalFalseAlerts = evaluations.reduce((sum, item) => sum + (Number(item.binary.false_alerts_on_benign) || 0), 0);
  const aggregateRate = totalBenign > 0 ? totalFalseAlerts / totalBenign : null;
  const formatRate = (value) => Number.isFinite(Number(value)) ? `${(Number(value) * 100).toFixed(3)}%` : "—";
  const formatCount = (value) => Number.isFinite(Number(value)) ? Number(value).toLocaleString() : "—";

  return <section className="content-panel">
    <div className="panel-heading">
      <div><h3>False-alert intelligence</h3><p>Analysis is derived only from completed, persisted experiment summaries. Validation targets are not treated as guarantees on unseen data.</p></div>
    </div>
    <div className="status-grid">
      <MetricCard label="EVALUATIONS WITH FPR DATA" value={evaluations.length} detail="Completed runs with recorded binary alert metrics" tone="blue" />
      <MetricCard label="BENIGN RECORDS" value={formatCount(totalBenign)} detail="Sum across displayed run test partitions; runs may use different datasets" tone="violet" />
      <MetricCard label="FALSE ALERTS" value={formatCount(totalFalseAlerts)} detail="Model alerts on records labelled benign" tone="amber" />
      <MetricCard label="POOLED FALSE-ALERT RATE" value={aggregateRate === null ? "—" : formatRate(aggregateRate)} detail="Descriptive pooled count; not a cross-dataset benchmark" tone="green" />
    </div>
    {!evaluations.length ? <EmptyState title="No completed run has false-alert metrics yet" detail="Complete a supported experiment to populate this analysis. Queued, failed and CI-only runs are not represented as production workspace results." actionLabel="Review detection runs" onAction={() => onNavigate("Detection runs")} /> : <>
      <div className="section-title-row"><div><h3>Run-level threshold and test behaviour</h3><p>Compare the validation-selected threshold with the held-out test result for each run.</p></div><span className="section-note">RECORDED EXPERIMENTS</span></div>
      <DataTable rows={evaluations.map(({run, binary, validation, threshold, experiment}) => ({
        id: run.id,
        dataset: run.summary?.experiment?.dataset_provenance?.dataset_name || "Recorded dataset",
        model: experiment.selected_model || run.model_version || "—",
        threshold: threshold.selected_threshold,
        validationFpr: validation.benign_false_positive_rate,
        testFpr: binary.benign_false_positive_rate,
        benignRows: binary.benign_rows,
        falseAlerts: binary.false_alerts_on_benign,
        perTenThousand: binary.false_alerts_per_10000_benign,
      }))} columns={[
        {key:"id",label:"Run",render:r=>String(r.id).slice(0,8)},
        {key:"dataset",label:"Dataset"},
        {key:"model",label:"Model"},
        {key:"threshold",label:"Selected threshold",render:r=>formatMetric(r.threshold)},
        {key:"validationFpr",label:"Validation FPR",render:r=>formatRate(r.validationFpr)},
        {key:"testFpr",label:"Held-out test FPR",render:r=>formatRate(r.testFpr)},
        {key:"benignRows",label:"Benign test rows",render:r=>formatCount(r.benignRows)},
        {key:"falseAlerts",label:"False alerts",render:r=>formatCount(r.falseAlerts)},
        {key:"perTenThousand",label:"Per 10,000 benign",render:r=>formatMetric(r.perTenThousand)},
      ]} emptyTitle="No false-alert metrics" emptyDetail="Metrics will appear when a completed run includes binary alert evaluation." />
      <div className="section-title-row"><div><h3>False alerts by predicted attack category</h3><p>Counts are derived from the benign row of each recorded confusion matrix, where class labels are available.</p></div></div>
      {evaluations.map(({run, final, binary}) => {
        const labels = Array.isArray(final.class_labels) ? final.class_labels : [];
        const matrix = Array.isArray(final.confusion_matrix) ? final.confusion_matrix : [];
        const benignLabel = String(run.configuration?.benign_label || "BENIGN");
        const benignIndex = labels.findIndex((label) => String(label).toLowerCase() === benignLabel.toLowerCase());
        const benignRow = benignIndex >= 0 && Array.isArray(matrix[benignIndex]) ? matrix[benignIndex] : [];
        const categories = labels.map((label, index) => ({label, count:Number(benignRow[index]) || 0})).filter((item) => item.label.toLowerCase() !== benignLabel.toLowerCase() && item.count > 0);
        return <div className="analytics-card" key={run.id}>
          <h3>{run.summary?.experiment?.dataset_provenance?.dataset_name || "Recorded dataset"} · {String(run.id).slice(0,8)}</h3>
          {categories.length ? categories.map((item) => <div className="bar-row" key={item.label}><span>{item.label}</span><div className="bar-track"><i style={{width:`${binary.false_alerts_on_benign ? item.count / binary.false_alerts_on_benign * 100 : 0}%`}} /></div><b>{formatCount(item.count)}</b></div>) : <p className="quiet-label">Category-level confusion-matrix data is not available for this run.</p>}
        </div>;
      })}
    </>}
    <div className="billing-notice"><strong>Interpretation and limitations</strong><p>A validation false-positive-rate constraint is a model-selection setting, not a guarantee that the same rate will hold on an external dataset or in production traffic. Compare partitions and datasets separately, inspect class labels and capture conditions, and avoid pooling runs as if they were independent replications.</p></div>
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
  const datasetById = new Map(datasets.map((dataset) => [String(dataset.id), dataset]));
  const reproducibilityManifests = completed.map((run) => {
    const dataset = datasetById.get(String(run.dataset));
    const experiment = run.summary?.experiment?.experiment || {};
    return {
      manifest_schema: "sentinelai.reproducibility.v1",
      export_notice: "Portable research snapshot generated from persisted workspace records; not a signed or immutable attestation.",
      exported_at: new Date().toISOString(),
      run: {
        id: run.id,
        status: run.status,
        model_version: run.model_version,
        created_at: run.created_at,
        started_at: run.started_at,
        completed_at: run.completed_at,
        rows_processed: run.rows_processed,
      },
      dataset: dataset ? {
        id: dataset.id,
        name: dataset.name,
        source: dataset.source,
        file_name: dataset.file_name,
        sha256: dataset.sha256,
        row_count: dataset.row_count,
        feature_count: dataset.feature_count,
        target_column: dataset.target_column,
        status_at_export: dataset.status,
        validation_report: dataset.validation_report,
      } : {
        id: run.dataset,
        note: "Dataset metadata was not returned by the API for this export; no values have been inferred.",
      },
      configuration: run.configuration || {},
      experiment_summary: run.summary || {},
      selected_model: experiment.selected_model || null,
      final_test_results: experiment.final_test_results || null,
    };
  });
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
      <button className="secondary-button" type="button" disabled={!reproducibilityManifests.length} onClick={() => downloadJson("sentinelai-reproducibility-manifests.json", { schema: "sentinelai.reproducibility-export.v1", exported_at: new Date().toISOString(), manifest_count: reproducibilityManifests.length, manifests: reproducibilityManifests })}>Export reproducibility manifests JSON</button>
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
    <p className="upload-hint">The JSON manifest export bundles the run configuration, recorded summary and available dataset provenance/checksum for reproducibility review. It is a portable snapshot, not a cryptographically signed or immutable attestation. CSV exports are data extracts. Include split design, feature decisions and leakage limitations when reporting findings; production workspace records and repository CI benchmarks remain separate.</p>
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

function SystemHealthPage({ health, apiStatus, overview, runs }) {
  const latestRun = [...runs].sort((a, b) => new Date(b.updated_at || b.created_at) - new Date(a.updated_at || a.created_at))[0];
  const checks = [
    { label: "Django API", value: health?.status === "ok" ? "Healthy" : apiStatus, detail: health?.message || "Live health endpoint response" },
    { label: "PostgreSQL", value: health?.database || "Not verified", detail: "Connection check performed by the API" },
    { label: "Background ML worker", value: latestRun?.status === "running" ? "Run active" : latestRun ? "Activity recorded" : "Not verified", detail: latestRun ? `Latest persisted run: ${latestRun.status} · ${new Date(latestRun.updated_at || latestRun.created_at).toLocaleString()}` : "No worker heartbeat is configured; process availability cannot currently be confirmed." },
    { label: "Research records", value: overview ? "Available" : "Not loaded", detail: "Counts are scoped to the signed-in workspace" },
  ];
  return <section className="content-panel">
    <div className="panel-heading"><div><h3>System health</h3><p>Live checks where available. The worker is a separate process and is not reported online without a heartbeat.</p></div><button className="secondary-button" type="button" onClick={() => window.location.reload()}>Refresh checks</button></div>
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

function OverviewPage({ overview, apiStatus, onNavigate }) {
  return <>
    <div className="welcome-panel">
      <div className="welcome-copy"><div className="welcome-kicker">EVIDENCE-LED NETWORK SECURITY</div><h2>Clarity behind<br />every security signal.</h2><p>Register datasets, track detection runs, review alerts and document investigations with an auditable analyst workflow.</p><div className="welcome-actions"><span className="quiet-label">No live network monitoring or automated blocking enabled</span></div></div>
      <div className="signal-visual" aria-hidden="true"><div className="signal-ring ring-one" /><div className="signal-ring ring-two" /><div className="signal-ring ring-three" /><div className="signal-core"><span>◎</span></div><span className="signal-point point-one" /><span className="signal-point point-two" /><span className="signal-point point-three" /><span className="signal-caption">MODEL INSIGHT<br /><b>AWAITING VERIFIED DATA</b></span></div>
    </div>
    <div className="overview-quick-actions"><button className="secondary-button" type="button" onClick={() => onNavigate("Datasets")}>Open dataset registry →</button><button className="secondary-button" type="button" onClick={() => onNavigate("Dataset Research Audit")}>Review research audit →</button><button className="secondary-button" type="button" onClick={() => onNavigate("Threat alerts")}>Review alert queue →</button></div>
    <div className="section-title-row"><div><h3>Operational records</h3><p>Persisted workflow counts from the Django API.</p></div><span className="section-note">DATABASE SUMMARY</span></div>
    <div className="status-grid">
      <MetricCard label="DATASETS" value={overview?.datasets ?? "—"} detail={`${overview?.validated_datasets ?? 0} basic checks passed · ${overview?.approved_datasets ?? 0} research approved`} tone="blue" />
      <MetricCard label="DETECTION RUNS" value={overview?.detection_runs ?? "—"} detail={`${overview?.active_runs ?? 0} queued or running`} tone="violet" />
      <MetricCard label="OPEN ALERTS" value={overview?.open_alerts ?? "—"} detail={`${overview?.critical_alerts ?? 0} critical unresolved`} tone="amber" />
      <MetricCard label="INVESTIGATIONS" value={overview?.open_investigations ?? "—"} detail="Unresolved investigations" tone="green" />
    </div>
    <div className="section-title-row"><div><h3>Research workflow</h3><p>Move through the evidence and approval gates before running an experiment.</p></div><span className="section-note">CURRENT WORKSPACE</span></div>
    <div className="workflow-steps">
      <button type="button" onClick={() => onNavigate("Datasets")}><span>01</span><strong>Register dataset</strong><small>{overview?.datasets ?? 0} registered</small></button>
      <button type="button" onClick={() => onNavigate("Dataset Research Audit")}><span>02</span><strong>Validate & inspect</strong><small>{overview?.validated_datasets ?? 0} basic checks passed</small></button>
      <button type="button" onClick={() => onNavigate("Datasets")}><span>03</span><strong>Human approval</strong><small>{overview?.approved_datasets ?? 0} approved</small></button>
      <button type="button" onClick={() => onNavigate("Detection runs")}><span>04</span><strong>Run experiment</strong><small>{overview?.detection_runs ?? 0} recorded runs</small></button>
      <button type="button" onClick={() => onNavigate("Threat alerts")}><span>05</span><strong>Review findings</strong><small>{overview?.open_alerts ?? 0} open alerts</small></button>
    </div>
    <div className="lower-grid">
      <section className="empty-panel"><div className="panel-heading"><div><h3>Research status</h3><p>What is connected today.</p></div><span className="panel-menu">●</span></div><div className="status-list"><div><span>API service</span><b className={apiStatus === "online" ? "text-good" : "text-warn"}>{apiStatus}</b></div><div><span>Dataset metadata registry</span><b>Connected</b></div><div><span>ML worker availability</span><b>Heartbeat not configured</b></div><div><span>SHAP explanations</span><b>Worker-integrated</b></div><div><span>CSV file storage</span><b>Private storage configured</b></div></div></section>
      <section className="principle-panel"><div className="principle-top"><span className="principle-icon">✳</span><span>OUR PRINCIPLE</span></div><h3>Evidence first.<br />Explanations always.</h3><p>Model predictions are signals for investigation, not proof of malicious activity. Human review remains central to every decision.</p><div className="principle-rule" /><div className="principle-foot"><span>01</span> HUMAN-IN-THE-LOOP BY DESIGN</div></section>
    </div>
  </>;
}

export default App;

function ResearchProjectsPage({ workspaces, projects, onRefresh, busy }) {
  const [workspaceName, setWorkspaceName] = useState("");
  const [workspaceSlug, setWorkspaceSlug] = useState("");
  const [projectTitle, setProjectTitle] = useState("");
  const [projectSlug, setProjectSlug] = useState("");
  const [projectWorkspace, setProjectWorkspace] = useState("");
  const [inviteWorkspace, setInviteWorkspace] = useState("");
  const [inviteEmail, setInviteEmail] = useState("");
  const [inviteRole, setInviteRole] = useState("viewer");
  const [invitations, setInvitations] = useState([]);
  const [message, setMessage] = useState("");

  useEffect(() => {
    let active = true;
    Promise.all(workspaces.map(async (workspace) => {
      try {
        const items = await apiRequest(`/workspaces/${workspace.id}/invitations/`);
        return items.map((item) => ({ ...item, workspace_name: workspace.name }));
      } catch {
        return [];
      }
    })).then((groups) => {
      if (active) setInvitations(groups.flat());
    });
    return () => { active = false; };
  }, [workspaces]);

  async function createWorkspace(event) {
    event.preventDefault(); setMessage("");
    try {
      await apiRequest("/workspaces/", { method: "POST", body: JSON.stringify({ name: workspaceName, slug: workspaceSlug }) });
      setWorkspaceName(""); setWorkspaceSlug(""); setMessage("Institution workspace created."); await onRefresh();
    } catch (error) { setMessage(error.message); }
  }
  async function createProject(event) {
    event.preventDefault(); setMessage("");
    try {
      await apiRequest("/projects/", { method: "POST", body: JSON.stringify({ title: projectTitle, slug: projectSlug, workspace: projectWorkspace || null }) });
      setProjectTitle(""); setProjectSlug(""); setMessage("Research project created."); await onRefresh();
    } catch (error) { setMessage(error.message); }
  }
  async function inviteMember(event) {
    event.preventDefault(); setMessage("");
    try {
      await apiRequest(`/workspaces/${inviteWorkspace}/invitations/`, {
        method: "POST", body: JSON.stringify({ email: inviteEmail, role: inviteRole }),
      });
      setInviteEmail(""); setMessage("Invitation email sent. It expires in seven days.");
      const groups = await Promise.all(workspaces.map(async (workspace) => {
        try {
          const items = await apiRequest(`/workspaces/${workspace.id}/invitations/`);
          return items.map((item) => ({ ...item, workspace_name: workspace.name }));
        } catch { return []; }
      }));
      setInvitations(groups.flat());
    } catch (error) { setMessage(error.message); }
  }
  async function revokeInvitation(invitation) {
    setMessage("");
    try {
      await apiRequest(`/workspace-invitations/${invitation.id}/revoke/`, { method: "POST", body: "{}" });
      setInvitations((items) => items.filter((item) => item.id !== invitation.id));
      setMessage("Invitation revoked.");
    } catch (error) { setMessage(error.message); }
  }

  return <section className="content-panel">
    <div className="panel-heading"><div><h3>Research projects and institution workspaces</h3><p>Creating these research capabilities requires an active Researcher entitlement.</p></div></div>
    <div className="billing-plan-grid">
      <form className="billing-plan" onSubmit={createWorkspace}>
        <h3>Create institution workspace</h3>
        <label>Workspace name<input required value={workspaceName} onChange={e=>setWorkspaceName(e.target.value)} /></label>
        <label>Workspace slug<input required value={workspaceSlug} onChange={e=>setWorkspaceSlug(e.target.value.toLowerCase().replace(/[^a-z0-9-]/g,"-"))} /></label>
        <button className="primary-button" disabled={busy || !workspaceName.trim() || !workspaceSlug.trim()}>Create workspace</button>
      </form>
      <form className="billing-plan" onSubmit={createProject}>
        <h3>Create research project</h3>
        <label>Project title<input required value={projectTitle} onChange={e=>setProjectTitle(e.target.value)} /></label>
        <label>Project slug<input required value={projectSlug} onChange={e=>setProjectSlug(e.target.value.toLowerCase().replace(/[^a-z0-9-]/g,"-"))} /></label>
        <label>Institution workspace<select value={projectWorkspace} onChange={e=>setProjectWorkspace(e.target.value)}><option value="">Personal project</option>{workspaces.map(w=><option key={w.id} value={w.id}>{w.name}</option>)}</select></label>
        <button className="primary-button" disabled={busy || !projectTitle.trim() || !projectSlug.trim()}>Create project</button>
      </form>
    </div>
    <form className="workflow-form compact-form" onSubmit={inviteMember}>
      <div className="wide-field"><h3>Invite a workspace member</h3><p>Invitations are bound to the recipient's email, expire after seven days and can be accepted once.</p></div>
      <label>Workspace<select required value={inviteWorkspace} onChange={e=>setInviteWorkspace(e.target.value)}><option value="">Select a workspace you administer</option>{workspaces.map(w=><option key={w.id} value={w.id}>{w.name}</option>)}</select></label>
      <label>Recipient email<input type="email" required maxLength="254" value={inviteEmail} onChange={e=>setInviteEmail(e.target.value)} placeholder="colleague@institution.edu" /></label>
      <label>Workspace role<select value={inviteRole} onChange={e=>setInviteRole(e.target.value)}><option value="viewer">Read-only viewer</option><option value="researcher">Researcher</option><option value="analyst">Security analyst</option><option value="admin">Workspace administrator</option></select></label>
      <button className="primary-button" disabled={busy || !inviteWorkspace || !inviteEmail.trim()}>Send invitation</button>
    </form>
    {message && <p className="upload-hint" role="status">{message}</p>}
    <div className="section-title-row"><h3>Pending invitations</h3></div>
    <DataTable columns={[
      {key:"email",label:"Recipient"},{key:"workspace_name",label:"Workspace"},{key:"role",label:"Role"},
      {key:"expires_at",label:"Expires",render:item=>new Date(item.expires_at).toLocaleString()},
      {key:"actions",label:"Action",render:item=><button className="small-action danger-action" type="button" onClick={()=>revokeInvitation(item)}>Revoke</button>},
    ]} rows={invitations} emptyTitle="No pending invitations" emptyDetail="Workspace owners and administrators can invite colleagues by email." />
    <div className="section-title-row"><h3>Institution workspaces</h3></div>
    <DataTable columns={[{key:"name",label:"Workspace"},{key:"slug",label:"Identifier"},{key:"owner_username",label:"Owner"},{key:"memberships",label:"Members",render:item=>item.memberships?.length ?? 0}]} rows={workspaces} emptyTitle="No institution workspaces" emptyDetail="Create a workspace to organise collaborative research." />
    <div className="section-title-row"><h3>Research projects</h3></div>
    <DataTable columns={[{key:"title",label:"Project"},{key:"slug",label:"Identifier"},{key:"status",label:"Status"},{key:"workspace",label:"Workspace",render:item=>workspaces.find(w=>String(w.id)===String(item.workspace))?.name || "Personal"},{key:"owner_username",label:"Owner"}]} rows={projects} emptyTitle="No research projects" emptyDetail="Create a personal or institution-linked research project." />
    <p className="upload-hint">Project, membership and email invitation records are owner-scoped and audited. Existing datasets, runs and cases are not automatically reassigned into projects; that requires an audited access-control migration.</p>
  </section>;
}

function ThreatIntelligencePage({ records, workspaces, onRefresh, busy }) {
  const [indicatorType, setIndicatorType] = useState("ipv4");
  const [indicator, setIndicator] = useState("");
  const [workspace, setWorkspace] = useState("");
  const [message, setMessage] = useState("");
  async function enrich(event) {
    event.preventDefault(); setMessage("");
    try {
      await apiRequest("/threat-intelligence/enrich/", { method: "POST", body: JSON.stringify({ indicator_type: indicatorType, indicator, workspace: workspace || null }) });
      setIndicator(""); setMessage("Provider result stored with source and retrieval metadata."); await onRefresh();
    } catch (error) { setMessage(error.message); }
  }
  return <section className="content-panel">
    <div className="panel-heading"><div><h3>Threat intelligence enrichment</h3><p>Explicitly query an external provider. Provider output remains separate from SentinelAI model predictions.</p></div></div>
    <form className="billing-plan" onSubmit={enrich}>
      <label>Indicator type<select value={indicatorType} onChange={e=>setIndicatorType(e.target.value)}><option value="ipv4">Public IPv4 address</option><option value="domain">Domain</option><option value="url">HTTP(S) URL</option><option value="file_hash">File hash</option></select></label>
      <label>Indicator<input required value={indicator} onChange={e=>setIndicator(e.target.value)} placeholder="e.g. 8.8.8.8" /></label>
      <label>Workspace<select value={workspace} onChange={e=>setWorkspace(e.target.value)}><option value="">Personal record</option>{workspaces.map(w=><option key={w.id} value={w.id}>{w.name}</option>)}</select></label>
      <button className="primary-button" disabled={busy || !indicator.trim()}>Enrich indicator</button>
    </form>
    {message && <p className="upload-hint" role="status">{message}</p>}
    <div className="section-title-row"><h3>Stored provider results</h3></div>
    <DataTable columns={[{key:"indicator",label:"Indicator"},{key:"indicator_type",label:"Type"},{key:"provider",label:"Provider"},{key:"verdict",label:"Provider verdict"},{key:"confidence",label:"Provider ratio",render:item=>item.confidence == null ? "Not rated" : item.confidence+"%"},{key:"retrieved_at",label:"Retrieved",render:item=>new Date(item.retrieved_at).toLocaleString()},{key:"source_url",label:"Source",render:item=>item.source_url ? <a href={item.source_url} target="_blank" rel="noreferrer">Provider record ↗</a> : "—"}]} rows={records} emptyTitle="No threat-intelligence records" emptyDetail="Submit an indicator only when an external lookup is appropriate and authorised." />
    <p className="upload-hint">VirusTotal requires VIRUSTOTAL_API_KEY in the server environment. Without it, the API returns a configuration error and stores no fabricated result. Provider verdicts are time-bound third-party intelligence, not confirmed incidents or SentinelAI detections. Only public IPv4 addresses are accepted; private, loopback and link-local addresses are rejected.</p>
  </section>;
}

function CasesPage({ cases, alerts, events, evidence, projects, busy, readOnly, currentUserId, onCreate, onPatch, onNote, onUpload }) {
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [priority, setPriority] = useState("medium");
  const [project, setProject] = useState("");
  const [selectedAlerts, setSelectedAlerts] = useState([]);
  const [selectedCase, setSelectedCase] = useState("");
  const [note, setNote] = useState("");
  const [evidenceFile, setEvidenceFile] = useState(null);
  const [evidenceDescription, setEvidenceDescription] = useState("");
  const activeCase = cases.find(item => String(item.id) === String(selectedCase)) || cases[0];
  const caseEvents = events.filter(item => String(item.case) === String(activeCase?.id));
  const caseEvidence = evidence.filter(item => String(item.case) === String(activeCase?.id));
  async function create(event) {
    event.preventDefault();
    if (!title.trim()) return;
    await onCreate({ title: title.trim(), description, priority, alerts: selectedAlerts, project: project || null });
    setTitle(""); setDescription(""); setPriority("medium"); setProject(""); setSelectedAlerts([]);
  }
  async function addNote(event) {
    event.preventDefault();
    if (!activeCase || !note.trim()) return;
    await onNote(activeCase.id, note.trim()); setNote("");
  }
  async function uploadEvidence(event) {
    event.preventDefault();
    if (!activeCase || !evidenceFile) return;
    await onUpload(activeCase.id, evidenceFile, evidenceDescription);
    setEvidenceFile(null); setEvidenceDescription("");
    event.currentTarget.reset();
  }
  return <section className="content-panel">
    <div className="panel-heading"><div><h3>Case management</h3><p>Group alerts, document decisions, manage case status and preserve private evidence with an auditable timeline.</p></div></div>
    {!readOnly && <form className="workflow-form compact-form" onSubmit={create}>
      <label>Case title<input required maxLength="200" value={title} onChange={e=>setTitle(e.target.value)} /></label>
      <label>Priority<select value={priority} onChange={e=>setPriority(e.target.value)}><option value="low">Low</option><option value="medium">Medium</option><option value="high">High</option><option value="critical">Critical</option></select></label>
      <label>Research project<select value={project} onChange={e=>setProject(e.target.value)}><option value="">Personal case</option>{projects.map(item=><option key={item.id} value={item.id}>{item.title}</option>)}</select></label>
      <label className="wide-field">Description<textarea rows="2" maxLength="5000" value={description} onChange={e=>setDescription(e.target.value)} /></label>
      <fieldset className="wide-field"><legend>Link alerts (optional)</legend><div className="status-list">{alerts.map(a=><label key={a.id}><input type="checkbox" checked={selectedAlerts.includes(a.id)} onChange={e=>setSelectedAlerts(current=>e.target.checked?[...current,a.id]:current.filter(id=>id!==a.id))} /> {a.predicted_label} · {a.severity} · {String(a.id).slice(0,8)}</label>)}</div></fieldset>
      <button className="primary-button" disabled={busy || !title.trim()}>Open case →</button>
    </form>}
    <div className="section-title-row"><h3>Cases</h3></div>
    <DataTable columns={[
      {key:"case_reference",label:"Reference"},{key:"title",label:"Case"},{key:"priority",label:"Priority"},
      {key:"status",label:"Status"},{key:"outcome",label:"Outcome"},{key:"alert_count",label:"Alerts"},
      {key:"created_at",label:"Opened",render:r=>new Date(r.created_at).toLocaleString()},
      {key:"select",label:"Review",render:r=><button className="small-action" type="button" onClick={()=>setSelectedCase(r.id)}>Open</button>}
    ]} rows={cases} emptyTitle="No cases yet" emptyDetail="Open a case to bring related alerts, evidence and analyst notes into one review record." />
    {activeCase && <div className="analytics-card" style={{marginTop:24}}>
      <div className="section-title-row"><div><h3>{activeCase.case_reference} · {activeCase.title}</h3><p>{activeCase.description || "No case description recorded."}</p></div></div>
      <label className="field-label">Selected case<select value={activeCase.id} onChange={e=>setSelectedCase(e.target.value)}>{cases.map(item=><option key={item.id} value={item.id}>{item.case_reference} · {item.title}</option>)}</select></label>
      <div className="workflow-form compact-form">
        <label>Case status<select value={activeCase.status} disabled={busy || readOnly} onChange={e=>onPatch(activeCase,{status:e.target.value})}><option value="open">Open</option><option value="investigating">Investigating</option><option value="contained">Contained</option><option value="resolved">Resolved</option><option value="closed">Closed</option></select></label>
        <label>Outcome<select value={activeCase.outcome} disabled={busy || readOnly} onChange={e=>onPatch(activeCase,{outcome:e.target.value})}><option value="pending">Pending</option><option value="confirmed">Confirmed</option><option value="false_positive">False positive</option><option value="inconclusive">Inconclusive</option></select></label>
      </div>
      <p className="upload-hint">Linked alerts: {alerts.filter(a=>(activeCase.alerts||[]).includes(a.id)).map(a=>a.predicted_label).join(", ") || "None"}</p>
      <p className="upload-hint">Assigned analyst: {activeCase.assigned_to_username || "Unassigned"}</p>
      {!readOnly && <>
        {(!activeCase.assigned_to || String(activeCase.assigned_to) === String(currentUserId)) && <button className="secondary-button" type="button" disabled={busy} onClick={()=>onPatch(activeCase,{assigned_to: activeCase.assigned_to ? null : currentUserId})}>{activeCase.assigned_to ? "Unassign case" : "Assign case to me"}</button>}
        <form className="workflow-form compact-form" onSubmit={event=>{event.preventDefault();onPatch(activeCase,{resolution_notes:event.currentTarget.elements.resolution_notes.value});}}>
          <label className="wide-field">Resolution notes<textarea name="resolution_notes" rows="3" maxLength="5000" defaultValue={activeCase.resolution_notes || ""} placeholder="Document the resolution rationale and supporting evidence." /></label>
          <button className="secondary-button" disabled={busy}>Save resolution notes</button>
        </form>
        <form className="workflow-form compact-form" onSubmit={addNote}>
          <label className="wide-field">Append case note<textarea rows="3" maxLength="5000" value={note} onChange={e=>setNote(e.target.value)} placeholder="Record an observation, action or decision…" /></label>
          <button className="secondary-button" disabled={busy || !note.trim()}>Add note</button>
        </form>
        <form className="workflow-form compact-form" onSubmit={uploadEvidence}>
          <label>Evidence file<input required type="file" accept=".pdf,.png,.jpg,.jpeg,.csv,.txt,.json" onChange={e=>setEvidenceFile(e.target.files?.[0]||null)} /></label>
          <label>Evidence description<input maxLength="500" value={evidenceDescription} onChange={e=>setEvidenceDescription(e.target.value)} /></label>
          <button className="secondary-button" disabled={busy || !evidenceFile}>Upload private evidence</button>
        </form>
      </>}
      <div className="section-title-row"><h3>Evidence register</h3></div>
      <DataTable columns={[
        {key:"file_name",label:"File"},{key:"content_type",label:"Type"},{key:"file_size",label:"Bytes"},
        {key:"sha256",label:"SHA-256",render:r=><code>{r.sha256}</code>},
        {key:"scan_status",label:"Malware scan",render:r=><span className={`status-pill ${r.scan_status}`}>{(r.scan_status||"pending").replaceAll("_"," ")}</span>},
        {key:"scan_detail",label:"Scan details",render:r=><small>{r.scan_detail||"Awaiting configured scanner."}</small>},
        {key:"created_at",label:"Uploaded",render:r=>new Date(r.created_at).toLocaleString()},
        {key:"download",label:"Private download",render:r=>r.scan_status==="clean"&&!r.purged_at?<a href={r.download_url}>Download</a>:<span title={r.purged_at?"File purged under retention policy":"Downloads remain blocked until malware scanning passes"}>{r.purged_at?"Purged":"Quarantined"}</span>}
      ]} rows={caseEvidence} emptyTitle="No evidence attached" emptyDetail="Upload an authorised PDF, image or text evidence file." />
      <div className="section-title-row"><h3>Case timeline</h3></div>
      <div className="status-list">{caseEvents.map(item=><div key={item.id}><span><b>{item.event_type.replaceAll("_"," ")}</b><br/><small>{new Date(item.created_at).toLocaleString()} · {item.actor_username||"System"}</small><br/>{item.message}</span></div>)}</div>
    </div>}
    {readOnly && <p className="upload-hint">Research Evaluator access is read-only. Analysts and administrators can update cases and add evidence.</p>}
  </section>;
}

