const sampleRows = {
  Datasets: [
    ["TON_IoT Network Dataset", "UNSW Canberra", "211,043", "43", "Awaiting review"],
    ["CICIDS2017 · Friday DDoS", "Canadian Institute for Cybersecurity", "225,745", "78", "Awaiting review"],
  ],
  "Detection runs": [
    ["DEMO-RUN-001", "TON_IoT · baseline-v1", "Completed (simulated)", "211,043", "2,418"],
    ["DEMO-RUN-002", "CICIDS2017 · baseline-v1", "Completed (simulated)", "225,745", "1,126"],
  ],
  "Threat alerts": [
    ["DEMO-ALT-001", "DDoS-like traffic", "High", "0.94", "New"],
    ["DEMO-ALT-002", "Port scan pattern", "Medium", "0.81", "Investigating"],
    ["DEMO-ALT-003", "Brute-force pattern", "High", "0.89", "Resolved"],
  ],
  "Live sensor findings": [
    ["DEMO-SUR-001", "ET SCAN Potential SSH Scan", "Medium", "1000001", "Review"],
    ["DEMO-SUR-002", "ET DOS Possible DDoS", "High", "1000002", "Review"],
  ],
  "Network sensors": [
    ["LAB-SENSOR-01", "Kisii lab gateway", "Active · simulated", "2 min ago"],
    ["LAB-SENSOR-02", "Research VLAN sensor", "Active · simulated", "7 min ago"],
  ],
  Investigations: [
    ["DEMO-CASE-001", "DDoS-like traffic", "In progress", "Pending analyst decision"],
    ["DEMO-CASE-002", "Port scan pattern", "Closed", "False positive"],
  ],
  "Audit trail": [
    ["10:42:18", "Dataset registered", "Researcher", "TON_IoT Network Dataset"],
    ["10:45:03", "Research audit completed", "System", "DEMO-DATASET-001"],
    ["11:02:41", "Alert triaged", "Security analyst", "DEMO-ALT-002"],
    ["11:16:09", "Investigation closed", "Security analyst", "DEMO-CASE-002"],
  ],
};

const pageCopy = {
  Overview: ["Demo workspace snapshot", "A coherent sample workflow from dataset intake through analyst review. Every figure below is illustrative."],
  Datasets: ["Sample dataset registry", "Example dataset metadata. The live registry remains unchanged."],
  "Detection runs": ["Sample experiment history", "Illustrative completed runs used to demonstrate the evaluation workflow; not real workspace executions."],
  "Threat alerts": ["Sample alert queue", "Synthetic model signals for demonstrating triage. They do not indicate attacks on a real network."],
  "Live sensor findings": ["Sample Suricata findings", "Illustrative IDS events only. No live sensor submitted these records."],
  "Network sensors": ["Sample sensor inventory", "Demonstration sensor names and heartbeat labels. No credentials are created or exposed."],
  Investigations: ["Sample investigation cases", "Example analyst workflow states. These cases are not persisted in the production database."],
  "Threat analytics": ["Sample threat activity", "Illustrative daily alert volume and triage distribution."],
  "Dataset Research Audit": ["Sample research audit", "The TON_IoT counts below reflect the previously recorded audit; synthetic recommendations are not approval decisions."],
  "Model evaluation": ["Sample model evaluation", "Illustrative metrics only. They are not production run results or a substitute for the separate historical CI reports."],
  "Model comparison": ["Sample model comparison", "Example comparison layout. Different datasets and splits must not be treated as a direct model contest."],
  Explainability: ["Sample explainability view", "Illustrative feature contributions to explain the interface; not SHAP output from a completed production run."],
  "Research reports": ["Sample research reports", "Example report catalogue. Downloads and production exports remain connected to real records only."],
  "Audit trail": ["Sample audit events", "Synthetic audit entries for presentation; the real audit trail is not modified."],
  "System health": ["Illustrative service health", "A visual example only. Always use the live health status when making operational claims."],
  Billing: ["Billing demonstration", "Use the real plan catalogue. No sample payments, phone numbers or receipts are displayed."],
  "User management": ["Role management example", "Illustrative role assignments. Real user accounts and permissions are unchanged."],
};

function DemoTable({ title, headers, rows }) {
  return <div className="demo-data-table-wrap"><h4>{title}</h4><div className="table-wrap"><table><thead><tr>{headers.map((header) => <th key={header}>{header}</th>)}</tr></thead><tbody>{rows.map((row, index) => <tr key={index}>{row.map((cell, cellIndex) => <td key={cellIndex}>{cell}</td>)}</tr>)}</tbody></table></div></div>;
}

export default function DemoDataPanel({ page }) {
  const [title, description] = pageCopy[page] || ["Demo data", "Illustrative presentation data."];
  const metrics = page === "Overview"
    ? [["Datasets", "2"], ["Demo runs", "2"], ["Sample alerts", "3"], ["Open cases", "1"]]
    : page === "Threat analytics"
      ? [["Signals today", "18"], ["High severity", "6"], ["Under review", "4"], ["Closed", "8"]]
      : page === "Dataset Research Audit"
        ? [["Rows examined", "211,043"], ["Exact duplicates", "20,569"], ["Conflicting-label groups", "0"], ["Numeric columns checked", "16"]]
        : page === "Model evaluation"
          ? [["Accuracy", "98.2%"], ["Macro F1", "0.961"], ["Benign FPR", "1.8%"], ["Test throughput", "12,400 rows/s"]]
          : page === "Model comparison"
            ? [["Candidate A · macro F1", "0.961"], ["Candidate B · macro F1", "0.948"], ["Split policy", "Held-out"], ["Comparison", "Illustrative"]]
            : page === "Explainability"
              ? [["Explained sample", "250 rows"], ["Top feature", "Flow duration"], ["Method", "SHAP (example)"], ["Scope", "Illustrative"]]
              : page === "System health"
                ? [["API", "Reachable"], ["Database", "Connected"], ["ML worker", "Not verified"], ["Sensor pipeline", "Optional"]]
                : page === "User management"
                  ? [["Administrator", "1"], ["Security analyst", "2"], ["Research evaluator", "3"], ["Access policy", "Role-based"]]
                  : page === "Research reports"
                    ? [["Dataset audit", "Available"], ["Evaluation summary", "Example"], ["Alert review", "Example"], ["Export source", "Workspace data"]]
                    : page === "Billing"
                      ? [["Community", "KSh 0"], ["Researcher monthly", "KSh 500"], ["Researcher annual", "KSh 5,000"], ["Payments", "No demo transactions"]]
                      : [["Demo records", String((sampleRows[page] || []).length || 4)], ["Environment", "Isolated preview"], ["Persistence", "Not saved"], ["Label", "SIMULATED"]];
  return <section className="content-panel demo-data-panel" aria-label="Simulated demonstration data">
    <div className="panel-heading"><div><h3>{title}</h3><p>{description}</p></div><span className="demo-data-badge">SIMULATED DATA</span></div>
    <div className="demo-data-metrics">{metrics.map(([label, value]) => <article className="health-card" key={label}><small>{label}</small><strong>{value}</strong></article>)}</div>
    {sampleRows[page] && <DemoTable title="Example records" headers={page === "Datasets" ? ["Dataset", "Publisher", "Rows", "Features", "Review state"] : page === "Detection runs" ? ["Run ID", "Experiment", "State", "Rows", "Sample alerts"] : page === "Threat alerts" ? ["Alert ID", "Signal", "Severity", "Score*", "Status"] : page === "Live sensor findings" ? ["Finding ID", "IDS signature", "Severity", "Rule ID", "Status"] : page === "Network sensors" ? ["Sensor ID", "Name", "Heartbeat", "Last seen"] : page === "Investigations" ? ["Case ID", "Linked signal", "Status", "Outcome"] : ["Time", "Action", "Actor", "Record"]} rows={sampleRows[page]} />}
    {page === "Threat analytics" && <DemoTable title="Illustrative activity by day" headers={["Day", "Signals", "High", "Reviewed"]} rows={[["Mon", "12", "4", "8"], ["Tue", "18", "6", "14"], ["Wed", "15", "5", "11"], ["Thu", "21", "7", "17"], ["Fri", "18", "6", "15"]]}/>}
    {page === "Dataset Research Audit" && <DemoTable title="Review prompts" headers={["Field", "Observation", "Recommended review"]} rows={[["src_ip / dst_ip", "Identifier-like fields", "Assess split and generalisation risk"], ["src_port / dst_port", "Network endpoint identifiers", "Document feature rationale"], ["Duplicate rows", "20,569 exact duplicates", "Check capture and sampling process"], ["Temporal context", "Not established by this audit", "Review capture chronology and split design"]]}/>}
    {page === "Model evaluation" && <DemoTable title="Class-level illustration" headers={["Class", "Precision", "Recall", "F1"]} rows={[["BENIGN", "0.986", "0.982", "0.984"], ["DDoS", "0.971", "0.964", "0.967"], ["PortScan", "0.953", "0.941", "0.947"]]}/>}
    {page === "Model comparison" && <DemoTable title="Comparison context" headers={["Candidate", "Dataset", "Macro F1", "Evaluation split"]} rows={[["Candidate A", "TON_IoT (example)", "0.961", "Held-out sample"], ["Candidate B", "CICIDS2017 (example)", "0.948", "Different held-out sample"]]}/>}
    {page === "Explainability" && <DemoTable title="Illustrative feature contributions" headers={["Feature", "Relative contribution", "Interpretation"]} rows={[["Flow duration", "0.184", "Long-lived connection pattern"], ["Destination port", "0.151", "Service context"], ["Packet rate", "0.128", "Traffic intensity"], ["Bytes per second", "0.097", "Flow volume"]]}/>}
    {page === "Research reports" && <DemoTable title="Example report catalogue" headers={["Report", "Scope", "State"]} rows={[["Dataset governance summary", "TON_IoT review", "Example"], ["Model evaluation brief", "Held-out metrics", "Illustrative"], ["Analyst triage digest", "Sample alerts and cases", "Illustrative"]]}/>}
    {page === "User management" && <DemoTable title="Example role matrix" headers={["Role", "Typical access", "Control"]} rows={[["Administrator", "Approvals and workspace settings", "Restricted"], ["Security analyst", "Alert triage and investigations", "Operational"], ["Research evaluator", "Dataset review and experiments", "Limited"]]}/>}
    <p className="upload-hint">* Scores and metrics are fictional interface examples. Do not cite them as measured system performance. This demo panel is read-only and never creates, updates or deletes production records.</p>
  </section>;
}
