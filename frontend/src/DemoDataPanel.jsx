import React from "react";

const pages = {
  "Demo walkthrough": {
    title: "Presentation control room",
    description: "A guided, read-only tour of the SentinelAI workflow.",
    purpose: "Show how dataset governance, offline model research, IDS telemetry and human investigation fit together.",
    problem: "Security teams and researchers need more than a model score: they need traceable data, reviewable evidence and accountable decisions.",
    solution: "SentinelAI links dataset intake, quality review, controlled experiments and analyst workflows while keeping the evidence boundaries visible.",
    say: "I will demonstrate the complete workflow using labelled presentation examples. Simulated records are clearly separated from live workspace evidence.",
    next: "Start with Overview, then move through Datasets, Dataset Research Audit, Detection runs, Evaluation and analyst review.",
    rows: [["01", "Overview", "Workspace state and operational context"], ["02", "Datasets + audit", "Data provenance, quality and leakage review"], ["03", "Detection + evaluation", "Controlled experiments and held-out metrics"], ["04", "Alerts + investigations", "Human triage and documented outcomes"], ["05", "Governance + health", "Traceability and operational limits"]]
  },
  Overview: {
    title: "Security operations overview",
    description: "A single view of the research and analyst workflow.",
    purpose: "Orient the presenter and explain what has actually happened in the workspace.",
    problem: "Security research becomes difficult to trust when dataset status, experiment activity and operational health are scattered.",
    solution: "The overview brings those workflow stages together so an analyst can see what is registered, approved, executed and awaiting review.",
    say: "The dashboard is designed to distinguish registered data from approved data, queued work from completed work, and system availability from verified model execution.",
    next: "Open Datasets to show the evidence that underpins every later result.",
    metrics: [["Registered datasets", "2", "Existing workspace records"], ["Research approved", "0", "Human approval is still required"], ["Completed runs", "0", "No production workspace run claimed"], ["Open alerts", "0", "No synthetic alerts are written to the live queue"]],
    rows: [["Dataset intake", "2 records", "Registered for review"], ["Research approval", "Pending", "No training permission implied"], ["ML worker", "Not verified", "Heartbeat is not a completed job"], ["Sensor telemetry", "Optional", "Separate Suricata pipeline"]]
  },
  Datasets: {
    title: "Dataset registry",
    description: "Traceable intake for labelled network-flow datasets.",
    purpose: "Show the origin, file identity, schema, target label and review state of each dataset.",
    problem: "Untraceable or poorly understood datasets can produce misleading security results and leakage.",
    solution: "The registry records provenance and inspection metadata, then keeps structural validation separate from research approval.",
    say: "A file passing basic checks is not automatically safe for training. It must still pass feature, leakage, licence and provenance review.",
    next: "Select TON_IoT and open Dataset Research Audit.",
    rows: [["TON_IoT Network Dataset", "UNSW Canberra", "211,043", "43", "Awaiting research approval"], ["CICIDS2017 · Friday DDoS", "Canadian Institute for Cybersecurity", "225,745", "78", "Awaiting research approval"]],
    footnote: "These two rows represent the registered workspace datasets. They are not invented demo records."
  },
  "Detection runs": {
    title: "Controlled detection experiments",
    description: "Reproducible offline experiments using approved labelled datasets.",
    purpose: "Explain the gate between dataset review and model execution.",
    problem: "Training on unreviewed data or undocumented feature choices can invalidate evaluation.",
    solution: "SentinelAI requires research approval, provenance and explicit decisions for flagged features before a run can be queued.",
    say: "There are currently no completed production workspace runs. The form demonstrates the controlled workflow; historical CI benchmarks are a separate evidence source.",
    next: "Open Model evaluation to explain the metrics that a completed run would produce.",
    rows: [["Stage 1", "Dataset approval", "Human review required"], ["Stage 2", "Experiment configuration", "Label, provenance and feature decisions"], ["Stage 3", "Worker execution", "Training and held-out inference"], ["Stage 4", "Result persistence", "Metrics, explanations and eligible alert records"]]
  },
  "Threat alerts": {
    title: "Threat alert triage",
    description: "A human-review queue for model-generated signals.",
    purpose: "Explain how a prediction becomes a reviewable signal rather than an automatic verdict.",
    problem: "A model score alone can be misinterpreted as proof of compromise.",
    solution: "Alerts carry context and a triage state so an analyst can investigate, resolve or mark a false positive.",
    say: "The live alert queue is empty because no production workspace run has generated persisted alerts. The sample below is a workflow illustration only.",
    next: "Open Investigations to show how an analyst documents a decision.",
    rows: [["EXAMPLE-ALERT-01", "DDoS-like flow pattern", "High", "Illustrative only"], ["EXAMPLE-ALERT-02", "Port-scan-like pattern", "Medium", "Illustrative only"], ["EXAMPLE-ALERT-03", "Repeated authentication failures", "High", "Illustrative only"]]
  },
  "Live sensor findings": {
    title: "Live IDS findings",
    description: "A separate telemetry path for explicit alerts from authorised Suricata sensors.",
    purpose: "Show where network IDS events appear after a configured sensor submits them.",
    problem: "Offline dataset experiments do not provide live network visibility.",
    solution: "An authorised Suricata sensor can forward EVE events; explicit IDS alert events are stored as findings for review.",
    say: "This is not the offline ML pipeline. No accepted live sensor event is currently being claimed, and ordinary flow telemetry is not automatically labelled malicious.",
    next: "Open Network sensors to explain authorised sensor registration.",
    rows: [["EXAMPLE-FINDING-01", "ET SCAN · SSH scan pattern", "Medium", "Illustrative IDS event"], ["EXAMPLE-FINDING-02", "ET DOS · possible denial-of-service", "High", "Illustrative IDS event"]]
  },
  "Network sensors": {
    title: "Authorised network sensors",
    description: "Credentialled Suricata telemetry from networks the operator is authorised to monitor.",
    purpose: "Explain sensor registration, token handling and telemetry forwarding.",
    problem: "A dashboard cannot observe a network unless a trusted sensor is configured and connected.",
    solution: "SentinelAI issues a one-time sensor token and accepts supported EVE records from the configured forwarder.",
    say: "A sensor must run on an authorised host. Tokens are secrets, shown once, and never belong in screenshots or source control. SentinelAI does not block traffic.",
    next: "Open Live sensor findings only when an accepted event exists.",
    rows: [["LAB-SENSOR-01", "Research lab gateway", "Example inventory item", "No live heartbeat claimed"], ["LAB-SENSOR-02", "Isolated test VLAN", "Example inventory item", "No live heartbeat claimed"]]
  },
  Investigations: {
    title: "Analyst investigations",
    description: "Case notes and outcomes linked to a reviewable alert or finding.",
    purpose: "Show how analysts preserve the reasoning behind security decisions.",
    problem: "Untracked alerts lead to repeated work and undocumented conclusions.",
    solution: "Cases connect a signal to notes, evidence, status and a recorded outcome.",
    say: "A case should be opened from a real persisted alert or sensor finding. The examples here explain the workflow and do not represent real incidents.",
    next: "Open Audit trail to show accountability for recorded actions.",
    rows: [["EXAMPLE-CASE-01", "DDoS-like signal", "Under review", "No real incident asserted"], ["EXAMPLE-CASE-02", "Port-scan-like signal", "Closed", "Illustrative false-positive outcome"]]
  },
  "Threat analytics": {
    title: "Threat activity analytics",
    description: "Trend views derived from recorded alerts and investigations.",
    purpose: "Explain how saved security workflow records can be summarised over time.",
    problem: "Raw event queues are difficult to interpret without trends and triage context.",
    solution: "Analytics can group recorded signals by time, severity and analyst outcome.",
    say: "A chart is only meaningful when its source records are real and traceable. These values are illustrative, not live activity.",
    next: "Open Model evaluation to distinguish threat volume from model quality.",
    metrics: [["Signal volume", "Illustrative", "Not live traffic"], ["Severity mix", "Example", "Not a measured distribution"], ["Review backlog", "Example", "Not workspace cases"], ["Trend window", "5 days", "Presentation dataset"]],
    rows: [["Mon", "12", "4", "8"], ["Tue", "18", "6", "14"], ["Wed", "15", "5", "11"], ["Thu", "21", "7", "17"], ["Fri", "18", "6", "15"]]
  },
  "Dataset Research Audit": {
    title: "Dataset quality and leakage review",
    description: "Evidence-based checks before a dataset is approved for research.",
    purpose: "Show how SentinelAI helps identify data-quality issues and prompts deeper leakage review.",
    problem: "Duplicate records, identifiers and capture artefacts can make benchmark performance look stronger than real-world generalisation.",
    solution: "The audit reports observed patterns and review prompts while leaving approval to a human reviewer.",
    say: "The TON_IoT audit examined 211,043 rows, found 20,569 exact duplicate rows and repeated feature vectors, zero conflicting-label groups, and reviewed 16 numeric columns with no missing or infinite values in those columns. This does not prove the dataset is leakage-free.",
    next: "Explain the identifier-like fields and then show the approval gate in Detection runs.",
    metrics: [["Rows examined", "211,043", "Recorded TON_IoT audit"], ["Exact duplicate rows", "20,569", "Recorded audit finding"], ["Conflicting-label groups", "0", "Recorded audit finding"], ["Numeric columns", "16", "No missing/infinite values found in reviewed columns"]],
    rows: [["src_ip / dst_ip", "Identifier-like fields", "Review host and split leakage"], ["src_port / dst_port", "Endpoint fields", "Document feature rationale"], ["Duplicate feature vectors", "20,569 repeated rows", "Review capture and sampling process"], ["Temporal / host leakage", "Not ruled out", "Inspect capture chronology and split strategy"]]
  },
  "Model evaluation": {
    title: "Model evaluation",
    description: "Held-out evaluation with attention to class performance and false alerts.",
    purpose: "Explain how model quality is assessed beyond a single accuracy number.",
    problem: "High accuracy can hide poor minority-class detection or excessive false positives.",
    solution: "The evaluation workflow reports per-class precision and recall, macro-F1, false-positive behaviour and throughput on a defined test split.",
    say: "There are no completed production workspace runs yet. Any historical benchmark must be introduced with its dataset, partition and limitations.",
    next: "Open Model comparison and explain why evaluation protocols must match.",
    rows: [["Accuracy", "Overall correct predictions", "Never interpret alone"], ["Macro-F1", "Average class F1", "Highlights class imbalance"], ["Benign false-positive rate", "Benign records flagged", "Important analyst workload measure"], ["Throughput", "Test rows per second", "Hardware and configuration dependent"]]
  },
  "Model comparison": {
    title: "Model comparison",
    description: "Compare candidates only when evaluation conditions are comparable.",
    purpose: "Show how researchers can assess model alternatives without creating misleading rankings.",
    problem: "Scores from different datasets, splits or feature policies are not directly comparable.",
    solution: "The comparison view places experiment context beside metrics and exposes differences in dataset and split design.",
    say: "A fair model comparison needs the same dataset, split, label mapping and feature policy. A higher score on a different dataset does not automatically mean a better model.",
    next: "Open Explainability to inspect what contributed to a model output.",
    rows: [["Candidate A", "Same dataset + split", "Comparable only if protocol matches"], ["Candidate B", "Same dataset + split", "Review per-class trade-offs"], ["Cross-dataset result", "Different capture", "Contextual evidence, not a direct ranking"]]
  },
  Explainability: {
    title: "Model explainability",
    description: "Bounded SHAP explanations for completed, recorded model runs.",
    purpose: "Show how feature contributions can help an analyst inspect model behaviour.",
    problem: "A prediction without an explanation is difficult to challenge or interpret.",
    solution: "For completed runs, SentinelAI can present global feature importance and per-alert contributions from SHAP.",
    say: "SHAP explains model behaviour for the selected sample; it does not establish causation. No production SHAP run is claimed until a worker has completed one.",
    next: "Open Research reports to show how evidence can be packaged.",
    rows: [["Flow duration", "Example feature", "Contribution depends on the fitted model"], ["Destination port", "Example feature", "May encode service context"], ["Packet rate", "Example feature", "May reflect traffic intensity"], ["Bytes per second", "Example feature", "Requires context and validation"]]
  },
  "Research reports": {
    title: "Research reports",
    description: "Evidence summaries for dataset governance and model evaluation.",
    purpose: "Explain how recorded results can be communicated in a reproducible format.",
    problem: "Research findings are hard to review when metrics lack dataset and experiment context.",
    solution: "Reports connect findings to source datasets, split methods, metrics and limitations.",
    say: "The catalogue distinguishes workspace-generated reports from historical CI benchmark records. An example report card is not a downloadable production result.",
    next: "Open Audit trail to show traceability.",
    rows: [["Dataset governance brief", "TON_IoT audit", "Illustrative report outline"], ["Model evaluation brief", "Held-out test metrics", "Requires completed workspace run"], ["Analyst review digest", "Alerts and cases", "Requires persisted records"]]
  },
  "Audit trail": {
    title: "Audit trail",
    description: "Traceable records of important workspace actions.",
    purpose: "Show how approvals, changes and analyst decisions can be reviewed.",
    problem: "Without an audit history, it is difficult to establish who did what and when.",
    solution: "SentinelAI records key workflow actions so reviewers can reconstruct decisions.",
    say: "These rows are examples of the type of event recorded. They are not inserted into the real audit log.",
    next: "Open System health to distinguish application availability from full operational readiness.",
    rows: [["10:42:18", "Dataset registered", "Researcher", "Example event"], ["10:45:03", "Research audit completed", "System", "Example event"], ["11:02:41", "Alert triaged", "Security analyst", "Example event"], ["11:16:09", "Case outcome recorded", "Security analyst", "Example event"]]
  },
  "System health": {
    title: "System health and readiness",
    description: "Service connectivity and worker readiness indicators.",
    purpose: "Explain which parts of the platform are reachable and which still require operational verification.",
    problem: "An API can respond while background jobs, storage or integrations remain unavailable.",
    solution: "Health indicators separate API/database reachability from worker execution and optional sensor integrations.",
    say: "The current workspace has API and database connectivity, but the ML worker heartbeat is not verified. A healthy endpoint is not proof that model jobs are executing.",
    next: "Close by returning to Overview and summarising the evidence boundaries.",
    rows: [["API", "Reachable", "Live status should be checked"], ["PostgreSQL", "Connected", "Live status should be checked"], ["ML worker", "Not verified", "Do not claim successful job execution"], ["SHAP worker", "Execution not verified", "Requires completed run evidence"], ["Private storage", "Configured; access not re-tested", "Needs live acceptance test"], ["Suricata sensor", "Optional integration", "No live event claimed"]]
  },
  Billing: {
    title: "Plans and subscription controls",
    description: "Transparent access tiers and verified payment handling.",
    purpose: "Explain the access model without exposing private transaction data.",
    problem: "Subscription state must not be activated from a browser message or unverified payment request.",
    solution: "The backend is designed to activate paid access only after payment-provider verification.",
    say: "Community is free. Researcher monthly and annual prices are displayed for transparency. I will not initiate a payment during this technical demonstration.",
    next: "Return to the core research workflow; billing is supporting infrastructure.",
    rows: [["Community", "KSh 0", "Free access"], ["Researcher Monthly", "KSh 500 / 30 days", "Paid access after verification"], ["Researcher Annual", "KSh 5,000 / year", "Paid access after verification"]]
  },
  "User management": {
    title: "Workspace access governance",
    description: "Role-based access for administrators, analysts and evaluators.",
    purpose: "Explain how access is limited according to each user's responsibilities.",
    problem: "Unrestricted access can expose evidence, alter approvals or undermine accountability.",
    solution: "Role-based permissions separate administration, operational review and research evaluation.",
    say: "The role matrix is an example of intended responsibilities. Actual user accounts and permissions are controlled by the authenticated workspace.",
    next: "Finish by explaining that access control and auditability support responsible security research.",
    rows: [["Administrator", "Approvals and workspace settings", "Privileged"], ["Security analyst", "Alert triage and investigations", "Operational"], ["Research evaluator", "Dataset review and evaluation", "Limited"]]
  }
};

function MetricGrid({ items }) {
  if (!items?.length) return null;
  return <div className="demo-data-metrics">{items.map(([label, value, note]) => <article className="health-card" key={label}><small>{label}</small><strong>{value}</strong>{note && <p>{note}</p>}</article>)}</div>;
}

function ExampleTable({ title, headers, rows }) {
  if (!rows?.length) return null;
  return <div className="demo-data-table-wrap"><h4>{title}</h4><div className="table-wrap"><table><thead><tr>{headers.map((header) => <th key={header}>{header}</th>)}</tr></thead><tbody>{rows.map((row, index) => <tr key={index}>{row.map((cell, i) => <td key={i}>{cell}</td>)}</tr>)}</tbody></table></div></div>;
}

export default function DemoDataPanel({ page }) {
  const item = pages[page] || pages.Overview;
  const isLiveEvidence = ["Datasets", "Dataset Research Audit", "System health", "Billing"].includes(page);
  const headers = page === "Datasets" ? ["Dataset", "Publisher", "Rows", "Features", "Review state"]
    : page === "Overview" ? ["Workflow area", "Current context", "What it means"]
    : page === "Threat analytics" ? ["Day", "Signals", "High", "Reviewed"]
    : page === "Dataset Research Audit" ? ["Field / check", "Observed evidence", "Review action"]
    : page === "Model evaluation" ? ["Metric", "What it measures", "How to interpret"]
    : page === "Model comparison" ? ["Comparison item", "Context", "Interpretation"]
    : page === "Explainability" ? ["Feature", "Evidence type", "Interpretation"]
    : page === "System health" ? ["Component", "Current context", "Acceptance boundary"]
    : page === "Billing" ? ["Plan", "Price", "Access rule"]
    : page === "User management" ? ["Role", "Typical access", "Control"]
    : page === "Demo walkthrough" ? ["Step", "Page", "Presenter focus"]
    : ["Example record", "Description", "Status", "Evidence boundary"];
  const footnote = item.footnote || (isLiveEvidence
    ? "This section uses verified workspace context where available. Example workflow descriptions remain illustrative and do not create or alter records."
    : "Presentation examples only. They are not persisted, do not create real alerts or incidents, and must not be quoted as measured system performance.");
  return <section className="content-panel demo-data-panel" aria-label="Presentation context and example data">
    <div className="panel-heading">
      <div><div className="demo-data-kicker">PRESENTATION MODE · READ ONLY</div><h3>{item.title}</h3><p>{item.description}</p></div>
      <span className="demo-data-badge">DEMO CONTEXT</span>
    </div>
    <div className="demo-explainer-grid">
      <article><small>THE PROBLEM</small><p>{item.problem}</p></article>
      <article><small>HOW SENTINELAI HELPS</small><p>{item.solution}</p></article>
      <article className="demo-say-card"><small>WHAT TO SAY</small><p>“{item.say}”</p></article>
      <article><small>NEXT STEP</small><p>{item.next}</p></article>
    </div>
    <MetricGrid items={item.metrics}/>
    <ExampleTable title={page === "Dataset Research Audit" ? "Recorded audit evidence and review prompts" : page === "Demo walkthrough" ? "Suggested presentation sequence" : "Page evidence / demonstration examples"} headers={headers} rows={item.rows}/>
    <p className="upload-hint demo-data-footnote">{footnote}</p>
  </section>;
}
