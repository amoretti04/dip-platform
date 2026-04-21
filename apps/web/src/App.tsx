import React, { useEffect, useMemo, useState } from "react";

type Source = { id: string; source_id: string; name: string; country: string; language: string; tier: number; category: string; connector_type: string; schedule_sla: string | null; legal_review_status: string };
type ExtractedRecord = { id: string; record_uid: string; source_id: string; source_url: string; parser_version: string; extraction_status: string; extraction_confidence: number | null; original_language: string | null; translated_english: string | null; company_id: string | null; proceeding_id: string | null; matched_on?: string | null; translation_confidence?: number | null; translation_provenance?: { service?: string; derived_from?: string } | null };
type FreshnessMetric = { source_id: string; name: string; tier: number; interval_minutes: number | null; sla_hours: number | null; last_success_at: string | null; minutes_since_last_success: number | null; freshness_status: string };
type DeadLetter = { id: string; source_id: string; failure_stage: string; status: string; error_message: string };
type Company = { id: string; name: string; jurisdiction: string | null };
type Proceeding = { id: string; company_id: string | null; local_label: string | null; normalized_type: string | null };
type MergeCandidate = { id: string; candidate_type: string; source_record_id: string | null; proposed_company_id: string | null; candidate_name: string; match_score: number | null; status: string };
type CompanyIdentifier = { id: string; company_id: string | null; scheme: string; value: string };
type ProceedingEvent = { id: string; proceeding_id: string | null; event_type: string; description_original: string | null; description_en: string | null };
type ProceedingDocument = { id: string; proceeding_id: string | null; document_type: string | null; raw_artifact_id: string | null };
type CompanyDetail = { company: Company; aliases: { id: string; alias: string }[]; identifiers: CompanyIdentifier[]; proceedings: Proceeding[] };
type ProceedingDetail = { proceeding: Proceeding; events: ProceedingEvent[]; documents: ProceedingDocument[] };
type Opportunity = { id: string; company_id: string | null; proceeding_id: string | null; score: number | null; explanation_json: { excluded?: boolean; reason_codes?: string[]; exclusion_codes?: string[]; score_breakdown?: { code: string; weight: number }[] } | null };
type OpportunityDetail = { opportunity: Opportunity; signals: { id: string; signal_type: string; weight: number | null }[]; related_records: ExtractedRecord[] };
type AlertDelivery = { id: string; alert_rule_id: string | null; channel: string; delivered_at: string | null; status: string | null };
type ScoringRule = { id: string; name: string; rule_json: { signal_weights: Record<string, number>; boosts: Record<string, number>; exclusions: Record<string, string[]>; priority_threshold: number } };
type SearchCapabilities = { adapters: string[]; active_adapter: string; translation_provider: string };
type SearchDocument = { id: string; extracted_record_id: string; source_id: string; original_language: string | null; translated_english: string | null; index_version: string | null };
type SavedSearch = { id: string; name: string; query: string };
type Watchlist = { id: string; name: string };
type WatchlistItem = { id: string; watchlist_id: string; entity_type: string; entity_id: string; tag: string | null };
type AnalystReview = { id: string; target_type: string; target_id: string; decision: string | null; notes: string | null };
type SourceHealth = { source_id: string; name: string; tier: number; last_run_status: string | null; pending_dead_letters: number; staleness_status: string; hours_since_success: number | null };
type SourceIncident = { id: string; source_id: string; dead_letter_id: string | null; owner: string | null; status: string; notes: string | null };
type CurrentUser = { id: string; email: string; role: string };
type AuditLog = { id: string; action: string; target_type: string; target_id: string; metadata_json: Record<string, unknown> | null };
type TaskTracker = { task_id: string; label: string; status: string; ready: boolean };

const api = "http://localhost:8000";

export function App() {
  const [sources, setSources] = useState<Source[]>([]);
  const [records, setRecords] = useState<ExtractedRecord[]>([]);
  const [freshness, setFreshness] = useState<FreshnessMetric[]>([]);
  const [deadLetters, setDeadLetters] = useState<DeadLetter[]>([]);
  const [actionMessage, setActionMessage] = useState<string>("");
  const [tasks, setTasks] = useState<TaskTracker[]>([]);
  const [companies, setCompanies] = useState<Company[]>([]);
  const [proceedings, setProceedings] = useState<Proceeding[]>([]);
  const [mergeCandidates, setMergeCandidates] = useState<MergeCandidate[]>([]);
  const [companyIdentifiers, setCompanyIdentifiers] = useState<CompanyIdentifier[]>([]);
  const [opportunities, setOpportunities] = useState<Opportunity[]>([]);
  const [alertDeliveries, setAlertDeliveries] = useState<AlertDelivery[]>([]);
  const [scoringRule, setScoringRule] = useState<ScoringRule | null>(null);
  const [selectedCompanyId, setSelectedCompanyId] = useState<string | null>(null);
  const [selectedProceedingId, setSelectedProceedingId] = useState<string | null>(null);
  const [selectedOpportunityId, setSelectedOpportunityId] = useState<string | null>(null);
  const [companyDetail, setCompanyDetail] = useState<CompanyDetail | null>(null);
  const [searchCapabilities, setSearchCapabilities] = useState<SearchCapabilities | null>(null);
  const [searchQuery, setSearchQuery] = useState<string>("");
  const [searchResults, setSearchResults] = useState<ExtractedRecord[]>([]);
  const [searchDocuments, setSearchDocuments] = useState<SearchDocument[]>([]);
  const [savedSearches, setSavedSearches] = useState<SavedSearch[]>([]);
  const [watchlists, setWatchlists] = useState<Watchlist[]>([]);
  const [watchlistItems, setWatchlistItems] = useState<WatchlistItem[]>([]);
  const [analystReviews, setAnalystReviews] = useState<AnalystReview[]>([]);
  const [opportunityMinScore, setOpportunityMinScore] = useState<string>("70");
  const [opportunityJurisdiction, setOpportunityJurisdiction] = useState<string>("");
  const [opportunityNormalizedType, setOpportunityNormalizedType] = useState<string>("");
  const [companyJurisdictionFilter, setCompanyJurisdictionFilter] = useState<string>("");
  const [sourceHealth, setSourceHealth] = useState<SourceHealth[]>([]);
  const [runStatusFilter, setRunStatusFilter] = useState<string>("failed");
  const [sourceIncidents, setSourceIncidents] = useState<SourceIncident[]>([]);
  const [deadLetterSourceFilter, setDeadLetterSourceFilter] = useState<string>("");
  const [incidentOwner, setIncidentOwner] = useState<string>("ops@dip.local");
  const [currentUser, setCurrentUser] = useState<CurrentUser | null>(null);
  const [auditLogs, setAuditLogs] = useState<AuditLog[]>([]);
  const [proceedingDetail, setProceedingDetail] = useState<ProceedingDetail | null>(null);
  const [opportunityDetail, setOpportunityDetail] = useState<OpportunityDetail | null>(null);

  const refreshAll = () => {
    fetch(`${api}/api/v1/sources`).then((r) => r.json()).then(setSources).catch(() => undefined);
    fetch(`${api}/api/v1/extracted-records`).then((r) => r.json()).then(setRecords).catch(() => undefined);
    fetch(`${api}/api/v1/metrics/source-freshness`).then((r) => r.json()).then(setFreshness).catch(() => undefined);
    fetch(`${api}/api/v1/dead-letter`).then((r) => r.json()).then(setDeadLetters).catch(() => undefined);
    fetch(`${api}/api/v1/companies`).then((r) => r.json()).then(setCompanies).catch(() => undefined);
    fetch(`${api}/api/v1/proceedings`).then((r) => r.json()).then(setProceedings).catch(() => undefined);
    fetch(`${api}/api/v1/merge-candidates`).then((r) => r.json()).then(setMergeCandidates).catch(() => undefined);
    fetch(`${api}/api/v1/company-identifiers`).then((r) => r.json()).then(setCompanyIdentifiers).catch(() => undefined);
    fetch(`${api}/api/v1/opportunities`).then((r) => r.json()).then(setOpportunities).catch(() => undefined);
    fetch(`${api}/api/v1/alerts/deliveries`).then((r) => r.json()).then(setAlertDeliveries).catch(() => undefined);
    fetch(`${api}/api/v1/alerts/scoring-config`).then((r) => r.json()).then(setScoringRule).catch(() => undefined);
    fetch(`${api}/api/v1/search/capabilities`).then((r) => r.json()).then(setSearchCapabilities).catch(() => undefined);
    fetch(`${api}/api/v1/search/documents`).then((r) => r.json()).then(setSearchDocuments).catch(() => undefined);
    fetch(`${api}/api/v1/saved-searches`).then((r) => r.json()).then(setSavedSearches).catch(() => undefined);
    fetch(`${api}/api/v1/watchlists`).then((r) => r.json()).then(setWatchlists).catch(() => undefined);
    fetch(`${api}/api/v1/analyst-reviews`).then((r) => r.json()).then(setAnalystReviews).catch(() => undefined);
    fetch(`${api}/api/v1/operations/source-health`).then((r) => r.json()).then(setSourceHealth).catch(() => undefined);
    fetch(`${api}/api/v1/source-incidents`, { headers: authHeaders }).then((r) => r.json()).then(setSourceIncidents).catch(() => undefined);
    fetch(`${api}/api/v1/audit-logs`, { headers: { "X-User-Email": "admin@dip.local", "X-User-Role": "admin" } }).then((r) => r.json()).then(setAuditLogs).catch(() => undefined);
  };

  useEffect(() => { refreshAll(); }, []);
  useEffect(() => { if (selectedCompanyId) fetch(`${api}/api/v1/companies/${selectedCompanyId}`).then((r) => r.json()).then(setCompanyDetail).catch(() => undefined); }, [selectedCompanyId]);
  useEffect(() => { if (selectedProceedingId) fetch(`${api}/api/v1/proceedings/${selectedProceedingId}`).then((r) => r.json()).then(setProceedingDetail).catch(() => undefined); }, [selectedProceedingId]);
  useEffect(() => { if (selectedOpportunityId) fetch(`${api}/api/v1/opportunities/${selectedOpportunityId}`).then((r) => r.json()).then(setOpportunityDetail).catch(() => undefined); }, [selectedOpportunityId]);

  useEffect(() => {
    if (!tasks.some((task) => !task.ready)) return;
    const timer = window.setInterval(async () => {
      const updated = await Promise.all(tasks.map(async (task) => {
        if (task.ready) return task;
        const response = await fetch(`${api}/api/v1/tasks/${task.task_id}`);
        const body = await response.json();
        return { ...task, status: body.status, ready: body.ready };
      }));
      setTasks(updated);
    }, 3000);
    return () => window.clearInterval(timer);
  }, [tasks]);

  const summary = useMemo(() => ({ healthy: freshness.filter((item) => item.freshness_status === "healthy").length, stale: freshness.filter((item) => item.freshness_status === "stale").length, neverRun: freshness.filter((item) => item.freshness_status === "never_run").length }), [freshness]);
  const trackTask = (taskId: string, label: string) => setTasks((current) => [{ task_id: taskId, label, status: "PENDING", ready: false }, ...current].slice(0, 10));

  const triggerRun = async (sourceId: string) => { const response = await fetch(`${api}/api/v1/sources/${sourceId}/run`, { method: "POST", headers: authHeaders }); const body = await response.json(); setActionMessage(`Enqueued source run for ${body.source_id}`); trackTask(body.task_id, `Run source ${body.source_id}`); };
  const replayDeadLetter = async (deadLetterId: string) => { const response = await fetch(`${api}/api/v1/dead-letter/${deadLetterId}/replay`, { method: "POST" }); const body = await response.json(); setActionMessage(`Enqueued replay for ${body.dead_letter_id}`); trackTask(body.task_id, `Replay dead letter ${body.dead_letter_id}`); };
  const reviewMergeCandidate = async (candidateId: string, decision: string) => { const response = await fetch(`${api}/api/v1/merge-candidates/${candidateId}/review?decision=${decision}`, { method: "POST" }); const body = await response.json(); setActionMessage(`Merge candidate ${body.target_id} marked ${body.decision}`); refreshAll(); };
  const applyMergeCandidate = async (candidateId: string) => { const response = await fetch(`${api}/api/v1/merge-candidates/${candidateId}/apply`, { method: "POST" }); const body = await response.json(); setActionMessage(`Merge candidate ${body.id} applied`); refreshAll(); };
  const unlinkRecord = async (recordId: string) => { const response = await fetch(`${api}/api/v1/extracted-records/${recordId}/unlink-company`, { method: "POST" }); const body = await response.json(); setActionMessage(`Record ${body.id} unlinked from company/proceeding`); refreshAll(); };
  const acknowledgeAlert = async (alertId: string, action: "acknowledge" | "dismiss") => { const response = await fetch(`${api}/api/v1/alerts/deliveries/${alertId}/${action}`, { method: "POST" }); const body = await response.json(); setActionMessage(`Alert ${body.target_id} ${body.decision}`); refreshAll(); };
  const runSearch = async () => { const response = await fetch(`${api}/api/v1/search/records?q=${encodeURIComponent(searchQuery)}`); const body = await response.json(); setSearchResults(body); setActionMessage(`Search returned ${body.length} records`); };
  const saveCurrentSearch = async () => { const response = await fetch(`${api}/api/v1/saved-searches`, { method: "POST", headers: { "Content-Type": "application/json", ...authHeaders }, body: JSON.stringify({ name: searchQuery || "Untitled search", query: searchQuery }) }); const body = await response.json(); setSavedSearches([body, ...savedSearches]); setActionMessage(`Saved search ${body.name}`); };
  const createDefaultWatchlist = async () => { const response = await fetch(`${api}/api/v1/watchlists`, { method: "POST", headers: { "Content-Type": "application/json", ...authHeaders }, body: JSON.stringify({ name: "Analyst focus list" }) }); const body = await response.json(); setWatchlists([body, ...watchlists]); setActionMessage(`Created watchlist ${body.name}`); };
  const addTopOpportunityToWatchlist = async () => { if (!watchlists[0] || !opportunities[0]) return; const response = await fetch(`${api}/api/v1/watchlists/${watchlists[0].id}/items`, { method: "POST", headers: { "Content-Type": "application/json", ...authHeaders }, body: JSON.stringify({ entity_type: "opportunity", entity_id: opportunities[0].id, tag: "triage" }) }); const body = await response.json(); setWatchlistItems([body, ...watchlistItems]); setActionMessage(`Added opportunity to ${watchlists[0].name}`); };
  const addCompanyNote = async () => { if (!companies[0]) return; const response = await fetch(`${api}/api/v1/analyst-reviews`, { method: "POST", headers: { "Content-Type": "application/json", ...authHeaders }, body: JSON.stringify({ target_type: "company", target_id: companies[0].id, notes: "Follow up on restructuring posture", decision: "noted" }) }); const body = await response.json(); setAnalystReviews([body, ...analystReviews]); setActionMessage(`Added note to company ${companies[0].name}`); };
  const applyOpportunityFilters = async () => { const params = new URLSearchParams(); if (opportunityMinScore) params.set("min_score", opportunityMinScore); if (opportunityJurisdiction) params.set("jurisdiction", opportunityJurisdiction); if (opportunityNormalizedType) params.set("normalized_type", opportunityNormalizedType); const response = await fetch(`${api}/api/v1/opportunities?${params.toString()}`); const body = await response.json(); setOpportunities(body); setActionMessage(`Filtered opportunities to ${body.length} rows`); };
  const applyCompanyFilters = async () => { const params = new URLSearchParams(); if (companyJurisdictionFilter) params.set("jurisdiction", companyJurisdictionFilter); const response = await fetch(`${api}/api/v1/companies?${params.toString()}`); const body = await response.json(); setCompanies(body); setActionMessage(`Filtered companies to ${body.length} rows`); };
  const saveOpportunityFilterAsSearch = async () => { const payload = { name: `Opportunity triage ${opportunityJurisdiction || "all"}`, query: "", filters_json: { scope: "opportunities", min_score: Number(opportunityMinScore || 0), jurisdiction: opportunityJurisdiction || null, normalized_type: opportunityNormalizedType || null } }; const response = await fetch(`${api}/api/v1/saved-searches`, { method: "POST", headers: { "Content-Type": "application/json", ...authHeaders }, body: JSON.stringify(payload) }); const body = await response.json(); setSavedSearches([body, ...savedSearches]); setActionMessage(`Saved filtered triage search ${body.name}`); };
  const refreshFailedRuns = async () => { const response = await fetch(`${api}/api/v1/runs?run_status=${encodeURIComponent(runStatusFilter)}`); const body = await response.json(); setRuns(body); setActionMessage(`Loaded ${body.length} ${runStatusFilter} runs`); };
  const refreshSourceHealth = async () => { const response = await fetch(`${api}/api/v1/operations/source-health`); const body = await response.json(); setSourceHealth(body); setActionMessage(`Loaded ${body.length} source health rows`); };
  const bulkReplayDeadLetters = async () => { const params = new URLSearchParams(); if (deadLetterSourceFilter) params.set("source_id", deadLetterSourceFilter); const response = await fetch(`${api}/api/v1/dead-letter/replay-bulk?${params.toString()}`, { method: "POST", headers: authHeaders }); const body = await response.json(); setActionMessage(`Enqueued ${body.enqueued} dead-letter replays`); };
  const createIncidentForTopDeadLetter = async () => { if (!deadLetters[0]) return; const response = await fetch(`${api}/api/v1/source-incidents`, { method: "POST", headers: { "Content-Type": "application/json", ...authHeaders }, body: JSON.stringify({ source_id: deadLetters[0].source_id, dead_letter_id: deadLetters[0].id, owner: incidentOwner, status: "open", notes: "Operator review opened from dashboard" }) }); const body = await response.json(); setSourceIncidents([body, ...sourceIncidents]); setActionMessage(`Opened incident for ${body.source_id}`); };
  const drilldownTopDeadLetter = async () => { if (!deadLetters[0]) return; const response = await fetch(`${api}/api/v1/dead-letter/${deadLetters[0].id}`); const body = await response.json(); setActionMessage(`Dead-letter detail: ${body.dead_letter.failure_stage} / incident ${body.incident?.status ?? "none"}`); };
  const lowerPriorityThreshold = async () => {
    if (!scoringRule) return;
    const payload = { ...scoringRule.rule_json, priority_threshold: Math.max(10, scoringRule.rule_json.priority_threshold - 5) };
    const response = await fetch(`${api}/api/v1/alerts/scoring-config`, { method: "PUT", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload) });
    const body = await response.json();
    setScoringRule(body);
    setActionMessage(`Updated scoring threshold to ${body.rule_json.priority_threshold}`);
  };
  const fanoutNow = async () => { const response = await fetch(`${api}/api/v1/scheduler/fanout-now`, { method: "POST" }); const body = await response.json(); setActionMessage(`Scheduler fan-out task ${body.task_id} enqueued`); trackTask(body.task_id, "Fan out due sources"); };

  return (
    <div className="shell">
      <aside className="sidebar"><h1>DIP</h1><nav><a>Source Registry</a><a>Extracted Records</a><a>Source Health</a><a>Companies</a><a>Proceedings</a><a>Merge Queue</a><a>Opportunities</a></nav></aside>
      <main className="main">
        <section className="panel"><div className="panel-header"><h2>Source Health Dashboard</h2><div className="button-row"><button onClick={fanoutNow}>Fan out due sources</button><button onClick={refreshAll}>Refresh dashboard</button></div></div>{actionMessage ? <p className="status-banner">{actionMessage}</p> : null}<div className="stat-grid"><div className="stat-card"><strong>{summary.healthy}</strong><span>Healthy</span></div><div className="stat-card"><strong>{summary.stale}</strong><span>Stale</span></div><div className="stat-card"><strong>{summary.neverRun}</strong><span>Never run</span></div><div className="stat-card"><strong>{deadLetters.length}</strong><span>Dead-letter items</span></div></div><table><thead><tr><th>Source</th><th>Status</th><th>Last success</th><th>Lag (min)</th><th>Schedule</th><th>Tier</th><th>Action</th></tr></thead><tbody>{freshness.slice(0, 20).map((item) => (<tr key={item.source_id}><td>{item.name}</td><td>{item.freshness_status}</td><td>{item.last_success_at ?? "—"}</td><td>{item.minutes_since_last_success ?? "—"}</td><td>{item.interval_minutes ? `Every ${item.interval_minutes}m` : (item.sla_hours ? `SLA ${item.sla_hours}h` : "—")}</td><td>T{item.tier}</td><td><button onClick={() => triggerRun(item.source_id)}>Run now</button></td></tr>))}</tbody></table></section>

        <section className="panel"><div className="panel-header"><h2>Task Queue Status</h2><span>{tasks.length} tracked tasks</span></div><table><thead><tr><th>Task</th><th>Task ID</th><th>Status</th><th>Ready</th></tr></thead><tbody>{tasks.map((task) => (<tr key={task.task_id}><td>{task.label}</td><td className="mono">{task.task_id}</td><td>{task.status}</td><td>{task.ready ? "yes" : "no"}</td></tr>))}</tbody></table></section>

        <section className="panel"><div className="panel-header"><h2>Priority Alerts</h2><span>{alertDeliveries.length} alerts</span></div><table><thead><tr><th>Channel</th><th>Status</th><th>Action</th></tr></thead><tbody>{alertDeliveries.slice(0, 10).map((item) => (<tr key={item.id}><td>{item.channel}</td><td>{item.status ?? "new"}</td><td><div className="button-row"><button onClick={() => acknowledgeAlert(item.id, "acknowledge")}>Acknowledge</button><button onClick={() => acknowledgeAlert(item.id, "dismiss")}>Dismiss</button></div></td></tr>))}</tbody></table></section>

        <section className="panel"><div className="panel-header"><h2>Dead-letter Queue</h2><span>{deadLetters.length} items</span></div><table><thead><tr><th>Source</th><th>Stage</th><th>Status</th><th>Error</th><th>Action</th></tr></thead><tbody>{deadLetters.slice(0, 10).map((item) => (<tr key={item.id}><td>{item.source_id}</td><td>{item.failure_stage}</td><td>{item.status}</td><td>{item.error_message.slice(0, 80)}</td><td><button onClick={() => replayDeadLetter(item.id)}>Replay</button></td></tr>))}</tbody></table></section>

        <section className="panel"><div className="panel-header"><h2>Multilingual Search</h2><div className="button-row"><input value={searchQuery} onChange={(e) => setSearchQuery(e.target.value)} placeholder="Search original or translated text" /><button onClick={runSearch}>Search</button><button onClick={saveCurrentSearch}>Save search</button></div></div><p className="subtle">Active adapter: {searchCapabilities?.active_adapter ?? "—"} · Available: {(searchCapabilities?.adapters || []).join(", ")} · Translation provider: {searchCapabilities?.translation_provider ?? "—"}</p><p className="subtle">Projected search documents: {searchDocuments.length}</p><table><thead><tr><th>UID</th><th>Source</th><th>Search Doc</th><th>Index</th><th>Match</th><th>Original language</th><th>Confidence</th><th>Normalized terms</th><th>English translation</th><th>Provenance</th></tr></thead><tbody>{searchResults.slice(0, 10).map((r) => (<tr key={r.id}><td className="mono">{r.record_uid.slice(0, 12)}…</td><td>{r.source_id}</td><td className="mono">{(r as any).search_document_id?.slice(0, 8) ?? "—"}</td><td>{(r as any).index_version ?? "—"}</td><td>{r.matched_on ?? "—"}</td><td>{r.original_language ?? "—"}</td><td>{r.translation_confidence ?? "—"}</td><td>{(r as any).normalized_terms?.join(", ") ?? "—"}</td><td>{r.translated_english?.slice(0, 80) ?? "—"}</td><td>{r.translation_provenance?.service ?? "—"}</td></tr>))}</tbody></table></section>

        <section className="panel"><div className="panel-header"><h2>Workflow</h2><div className="button-row"><button onClick={createDefaultWatchlist}>New watchlist</button><button onClick={addTopOpportunityToWatchlist}>Watch top opportunity</button><button onClick={addCompanyNote}>Add company note</button></div></div><p>Saved searches: {savedSearches.map((s) => `${s.name} (${s.query || "filtered"})`).join(" | ") || "—"}</p><div className="button-row"><input value={opportunityMinScore} onChange={(e) => setOpportunityMinScore(e.target.value)} placeholder="Min score" /><input value={opportunityJurisdiction} onChange={(e) => setOpportunityJurisdiction(e.target.value)} placeholder="Opp jurisdiction" /><input value={opportunityNormalizedType} onChange={(e) => setOpportunityNormalizedType(e.target.value)} placeholder="Proceeding type" /><button onClick={applyOpportunityFilters}>Filter opportunities</button><button onClick={saveOpportunityFilterAsSearch}>Save triage filter</button></div><div className="button-row"><input value={companyJurisdictionFilter} onChange={(e) => setCompanyJurisdictionFilter(e.target.value)} placeholder="Company jurisdiction" /><button onClick={applyCompanyFilters}>Filter companies</button></div><p>Watchlists: {watchlists.map((w) => w.name).join(" | ") || "—"}</p><p>Watchlist items: {watchlistItems.map((w) => `${w.entity_type}:${w.tag ?? "—"}`).join(" | ") || "—"}</p><p>Recent notes: {analystReviews.slice(0, 5).map((r) => r.notes).join(" | ") || "—"}</p></section>

        <section className="panel"><div className="panel-header"><h2>Operations Triage</h2><div className="button-row"><input value={runStatusFilter} onChange={(e) => setRunStatusFilter(e.target.value)} placeholder="Run status" /><input value={deadLetterSourceFilter} onChange={(e) => setDeadLetterSourceFilter(e.target.value)} placeholder="Dead-letter source id" /><input value={incidentOwner} onChange={(e) => setIncidentOwner(e.target.value)} placeholder="Incident owner" /><button onClick={refreshFailedRuns}>Load runs</button><button onClick={refreshSourceHealth}>Refresh source health</button><button onClick={bulkReplayDeadLetters}>Bulk replay dead letters</button><button onClick={createIncidentForTopDeadLetter}>Open incident</button><button onClick={drilldownTopDeadLetter}>Drilldown dead letter</button></div></div><p>Incidents: {sourceIncidents.map((i) => `${i.source_id}:${i.status}:${i.owner ?? "unassigned"}`).join(" | ") || "—"}</p><table><thead><tr><th>Source</th><th>Tier</th><th>Last run</th><th>Dead letters</th><th>Freshness</th><th>Hours</th><th>Action</th></tr></thead><tbody>{sourceHealth.slice(0, 20).map((s) => <tr key={s.source_id}><td>{s.name}</td><td>{s.tier}</td><td>{s.last_run_status ?? "—"}</td><td>{s.pending_dead_letters}</td><td>{s.staleness_status}</td><td>{s.hours_since_success ?? "—"}</td><td><button onClick={() => enqueueSourceRun(s.source_id)}>Run now</button></td></tr>)}</tbody></table></section>

<section className="panel"><div className="panel-header"><h2>Company Registry</h2><span>{companies.length} companies</span></div><table><thead><tr><th>Name</th><th>Jurisdiction</th><th>ID</th><th>Action</th></tr></thead><tbody>{companies.slice(0, 20).map((c) => (<tr key={c.id}><td>{c.name}</td><td>{c.jurisdiction ?? "—"}</td><td className="mono">{c.id.slice(0, 12)}…</td><td><button onClick={() => setSelectedCompanyId(c.id)}>View</button></td></tr>))}</tbody></table>{companyDetail ? <div className="detail-card"><h3>{companyDetail.company.name}</h3><p>Jurisdiction: {companyDetail.company.jurisdiction ?? "—"}</p><p>Aliases: {companyDetail.aliases.map((a) => a.alias).join(", ") || "—"}</p><p>Identifiers: {companyDetail.identifiers.map((i) => `${i.scheme}:${i.value}`).join(", ") || "—"}</p><p>Proceedings: {companyDetail.proceedings.length}</p></div> : null}</section>

        <section className="panel"><div className="panel-header"><h2>Proceedings</h2><span>{proceedings.length} proceedings</span></div><table><thead><tr><th>Proceeding</th><th>Normalized</th><th>Company</th><th>Action</th></tr></thead><tbody>{proceedings.slice(0, 20).map((p) => (<tr key={p.id}><td>{p.local_label ?? "—"}</td><td>{p.normalized_type ?? "—"}</td><td className="mono">{p.company_id ? `${p.company_id.slice(0, 12)}…` : "—"}</td><td><button onClick={() => setSelectedProceedingId(p.id)}>View</button></td></tr>))}</tbody></table>{proceedingDetail ? <div className="detail-card"><h3>{proceedingDetail.proceeding.local_label ?? "Proceeding"}</h3><p>Normalized: {proceedingDetail.proceeding.normalized_type ?? "—"}</p><p>Events: {proceedingDetail.events.map((e) => `${e.description_original ?? ""} / ${e.description_en ?? ""}`).join(" | ") || "—"}</p><p>Documents: {proceedingDetail.documents.map((d) => `${d.raw_artifact_id ?? "—"} [${d.original_language ?? "—"} → ${(d.translated_english || "—").slice(0, 40)}]`).join(", ") || "—"}</p></div> : null}</section>

        <section className="panel"><div className="panel-header"><h2>Opportunity Inbox</h2><div className="button-row"><span>{opportunities.length} opportunities</span><button onClick={lowerPriorityThreshold}>Lower threshold</button></div></div><table><thead><tr><th>Score</th><th>Company</th><th>Proceeding</th><th>Reasons / Exclusions</th><th>Action</th></tr></thead><tbody>{opportunities.slice(0, 20).map((o) => (<tr key={o.id}><td>{o.score ?? "—"}</td><td className="mono">{o.company_id ? `${o.company_id.slice(0, 12)}…` : "—"}</td><td className="mono">{o.proceeding_id ? `${o.proceeding_id.slice(0, 12)}…` : "—"}</td><td>{o.explanation_json?.excluded ? `Excluded: ${(o.explanation_json?.exclusion_codes || []).join(", ")}` : (o.explanation_json?.reason_codes || []).join(", ")}</td><td><button onClick={() => setSelectedOpportunityId(o.id)}>View</button></td></tr>))}</tbody></table><p className="subtle">Priority alerts generated: {alertDeliveries.length} · Threshold: {scoringRule?.rule_json.priority_threshold ?? "—"}</p>{opportunityDetail ? <div className="detail-card"><h3>Opportunity {opportunityDetail.opportunity.id.slice(0, 12)}…</h3><p>Score: {opportunityDetail.opportunity.score ?? "—"}</p><p>Breakdown: {(opportunityDetail.opportunity.explanation_json?.score_breakdown || []).map((b) => `${b.code}:${b.weight}`).join(", ") || "—"}</p><p>Signals: {opportunityDetail.signals.map((s) => s.signal_type).join(", ") || "—"}</p><p>Related records: {opportunityDetail.related_records.length}</p></div> : null}</section>

        <section className="panel"><div className="panel-header"><h2>Merge Review Queue</h2><span>{mergeCandidates.length} candidates</span></div><table><thead><tr><th>Candidate name</th><th>Match score</th><th>Status</th><th>Proposed company</th><th>Action</th></tr></thead><tbody>{mergeCandidates.slice(0, 20).map((m) => (<tr key={m.id}><td>{m.candidate_name}</td><td>{m.match_score ?? "—"}</td><td>{m.status}</td><td className="mono">{m.proposed_company_id ? `${m.proposed_company_id.slice(0, 12)}…` : "—"}</td><td><div className="button-row"><button onClick={() => reviewMergeCandidate(m.id, "approved")}>Approve</button><button onClick={() => applyMergeCandidate(m.id)}>Apply merge</button><button onClick={() => reviewMergeCandidate(m.id, "rejected")}>Reject</button></div></td></tr>))}</tbody></table></section>

        <section className="panel"><div className="panel-header"><h2>Extracted Records</h2><span>{records.length} records</span></div><table><thead><tr><th>Record UID</th><th>Source</th><th>Lang</th><th>Parser</th><th>Status</th><th>Company</th><th>Proceeding</th><th>Action</th></tr></thead><tbody>{records.slice(0, 20).map((r) => (<tr key={r.id}><td className="mono">{r.record_uid.slice(0, 18)}…</td><td>{r.source_id}</td><td>{r.original_language ?? "—"}</td><td>{r.parser_version}</td><td>{r.extraction_status}</td><td className="mono">{r.company_id ? `${r.company_id.slice(0, 12)}…` : "—"}</td><td className="mono">{r.proceeding_id ? `${r.proceeding_id.slice(0, 12)}…` : "—"}</td><td><button onClick={() => unlinkRecord(r.id)}>Unlink</button></td></tr>))}</tbody></table></section>

        <section className="panel"><div className="panel-header"><h2>Company Identifiers</h2><span>{companyIdentifiers.length} identifiers</span></div><table><thead><tr><th>Scheme</th><th>Value</th><th>Company</th></tr></thead><tbody>{companyIdentifiers.slice(0, 20).map((i) => (<tr key={i.id}><td>{i.scheme}</td><td className="mono">{i.value}</td><td className="mono">{i.company_id ? `${i.company_id.slice(0, 12)}…` : "—"}</td></tr>))}</tbody></table></section>
      </main>
    </div>
  );
}
