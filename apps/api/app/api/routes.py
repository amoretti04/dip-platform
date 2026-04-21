from celery.result import AsyncResult
from fastapi import APIRouter, Depends, UploadFile, File, Response, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from apps.api.app.core.schemas import SourceOut, ExtractedRecordOut, SearchRecordOut, SearchCapabilitiesOut, SearchDocumentOut, SavedSearchCreateIn, SavedSearchOut, WatchlistCreateIn, WatchlistOut, WatchlistItemCreateIn, WatchlistItemOut, AnalystNoteCreateIn, SourceIncidentCreateIn, SourceIncidentOut, DeadLetterDetailOut, ConnectorRunOut, DeadLetterOut, SourceFreshnessOut, StaleSourceOut, SourceHealthOverviewOut, CompanyOut, ProceedingOut, MergeCandidateOut, AnalystReviewOut, ProceedingEventOut, ProceedingDocumentOut, CompanyIdentifierOut, CompanyAliasOut, CompanyDetailOut, ProceedingDetailOut, OpportunityOut, OpportunitySignalOut, AlertRuleOut, AlertDeliveryOut, OpportunityDetailOut, CompanyFilterSummaryOut, OpportunityFilterSummaryOut, UserOut, AuditLogOut, ScoringRuleUpdateIn
from apps.api.app.db.session import get_db
from apps.api.app.services.entity_resolution import EntityResolutionService
from apps.api.app.services.freshness import SourceFreshnessService
from apps.api.app.services.opportunity_scoring import OpportunityScoringService
from apps.api.app.services.multilingual import MultilingualService
from apps.api.app.services.prometheus_metrics import PrometheusMetricsService
from apps.api.app.services.source_importer import import_workbook
from apps.api.app.services.workflow import WorkflowService
from apps.api.app.services.triage import TriageService
from apps.api.app.services.operations import OperationsService
from apps.api.app.services.incidents import IncidentService
from apps.api.app.services.auth import auth_service, get_current_user
from apps.api.app.services.audit import AuditService
from apps.scheduler.app.tasks import fanout_due_sources_task
from apps.worker.app.tasks import replay_dead_letter_task, run_source_task
from apps.worker.app.celery_app import celery_app as worker_celery_app
from packages.common.src.config import get_settings
from packages.domain.src.models import Source, ExtractedRecord, ConnectorRun, DeadLetterItem, Company, Proceeding, MergeCandidate, AnalystReview, ProceedingEvent, ProceedingDocument, CompanyIdentifier, CompanyAlias, Opportunity, OpportunitySignal, AlertRule, AlertDelivery, SearchDocument, SavedSearch, Watchlist, WatchlistItem, SourceIncident, AuditLog, User

router = APIRouter()
resolver = EntityResolutionService()
scoring = OpportunityScoringService()
multilingual = MultilingualService()
workflow = WorkflowService()
triage = TriageService()
operations = OperationsService()
incidents = IncidentService()
audit = AuditService()

@router.get('/health')
def health() -> dict:
    return {'ok': True}

@router.get('/me', response_model=UserOut)
def me(current_user: User = Depends(get_current_user)):
    return current_user

@router.get('/audit-logs', response_model=list[AuditLogOut])
def list_audit_logs(action: str | None = None, target_type: str | None = None, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    auth_service.require_role(current_user, 'admin')
    return audit.list_logs(db, action=action, target_type=target_type)

@router.get('/sources', response_model=list[SourceOut])
def list_sources(db: Session = Depends(get_db)):
    return list(db.scalars(select(Source).order_by(Source.tier, Source.country, Source.name)))

@router.post('/sources/import')
async def import_sources(file: UploadFile = File(...), db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    auth_service.require_role(current_user, 'admin')
    temp_path = f'/tmp/{file.filename}'
    with open(temp_path, 'wb') as fh:
        fh.write(await file.read())
    stats = import_workbook(db, temp_path, get_settings().source_card_root)
    audit.log(db, actor=current_user, action='import_sources', target_type='source_workbook', target_id=file.filename or 'upload', metadata_json=stats.__dict__)
    db.commit()
    return stats.__dict__

@router.post('/sources/import-default')
def import_sources_default(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    auth_service.require_role(current_user, 'admin')
    stats = import_workbook(db, '/mnt/data/Distressed_Investment_Sources_Implementation_Blueprint.xlsx', get_settings().source_card_root)
    audit.log(db, actor=current_user, action='import_sources_default', target_type='source_workbook', target_id='default', metadata_json=stats.__dict__)
    db.commit()
    return stats.__dict__

@router.post('/sources/{source_id}/run')
def enqueue_source_run(source_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    auth_service.require_role(current_user, 'operator', 'admin')
    task = run_source_task.apply_async(args=[source_id])
    audit.log(db, actor=current_user, action='enqueue_source_run', target_type='source', target_id=source_id, metadata_json={'task_id': task.id})
    db.commit()
    return {'enqueued': True, 'task_id': task.id, 'source_id': source_id}

@router.post('/scheduler/fanout-now')
def fanout_now(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    auth_service.require_role(current_user, 'operator', 'admin')
    task = fanout_due_sources_task.apply_async()
    audit.log(db, actor=current_user, action='fanout_due_sources', target_type='scheduler', target_id='fanout', metadata_json={'task_id': task.id})
    db.commit()
    return {'enqueued': True, 'task_id': task.id}

@router.get('/tasks/{task_id}')
def task_status(task_id: str):
    result = AsyncResult(task_id, app=worker_celery_app)
    payload = {'task_id': task_id, 'status': result.status, 'ready': result.ready(), 'successful': result.successful() if result.ready() else False}
    if result.ready():
        payload['result'] = result.result if not isinstance(result.result, Exception) else str(result.result)
    return payload

@router.get('/runs', response_model=list[ConnectorRunOut])
def list_runs(source_id: str | None = None, run_status: str | None = None, db: Session = Depends(get_db)):
    return operations.filter_runs(db, source_id=source_id, run_status=run_status)

@router.get('/dead-letter', response_model=list[DeadLetterOut])
def list_dead_letters(source_id: str | None = None, status: str | None = None, failure_stage: str | None = None, db: Session = Depends(get_db)):
    return operations.filter_dead_letters(db, source_id=source_id, status=status, failure_stage=failure_stage)

@router.post('/dead-letter/{dead_letter_id}/replay')
def replay_dead_letter(dead_letter_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    auth_service.require_role(current_user, 'operator', 'admin')
    task = replay_dead_letter_task.apply_async(args=[dead_letter_id])
    audit.log(db, actor=current_user, action='replay_dead_letter', target_type='dead_letter', target_id=dead_letter_id, metadata_json={'task_id': task.id})
    db.commit()
    return {'enqueued': True, 'task_id': task.id, 'dead_letter_id': dead_letter_id}

@router.post('/dead-letter/replay-bulk')
def replay_dead_letter_bulk(source_id: str | None = None, status: str = 'pending', failure_stage: str | None = None, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    auth_service.require_role(current_user, 'operator', 'admin')
    rows = operations.filter_dead_letters(db, source_id=source_id, status=status, failure_stage=failure_stage, limit=200)
    enqueued = []
    for row in rows:
        task = replay_dead_letter_task.apply_async(args=[row.id])
        enqueued.append({'dead_letter_id': row.id, 'task_id': task.id})
    audit.log(db, actor=current_user, action='replay_dead_letter_bulk', target_type='dead_letter_batch', target_id=source_id or 'all', metadata_json={'count': len(enqueued), 'status': status, 'failure_stage': failure_stage})
    db.commit()
    return {'enqueued': len(enqueued), 'items': enqueued}

@router.get('/dead-letter/{dead_letter_id}', response_model=DeadLetterDetailOut)
def dead_letter_detail(dead_letter_id: str, db: Session = Depends(get_db)):
    try:
        return incidents.dead_letter_detail(db, dead_letter_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))

@router.get('/metrics/source-freshness', response_model=list[SourceFreshnessOut])
def source_freshness(db: Session = Depends(get_db)):
    return SourceFreshnessService().list_metrics(db)

@router.get('/operations/stale-sources', response_model=list[StaleSourceOut])
def stale_sources(overdue_hours: int = 24, db: Session = Depends(get_db)):
    return operations.stale_sources(db, overdue_hours=overdue_hours)

@router.get('/operations/source-health', response_model=list[SourceHealthOverviewOut])
def source_health(overdue_hours: int = 24, db: Session = Depends(get_db)):
    return operations.source_health_overview(db, overdue_hours=overdue_hours)

@router.get('/metrics/prometheus')
def prometheus_metrics(db: Session = Depends(get_db)):
    body = PrometheusMetricsService().render(db)
    return Response(content=body, media_type='text/plain; version=0.0.4; charset=utf-8')

@router.get('/extracted-records', response_model=list[ExtractedRecordOut])
def list_extracted_records(db: Session = Depends(get_db)):
    return list(db.scalars(select(ExtractedRecord).order_by(ExtractedRecord.created_at.desc()).limit(200)))

@router.get('/search/records', response_model=list[SearchRecordOut])
def search_records(q: str, db: Session = Depends(get_db)):
    return multilingual.search_records(db, q)

@router.get('/search/capabilities', response_model=SearchCapabilitiesOut)
def search_capabilities():
    return {'adapters': multilingual.available_search_adapters(), 'active_adapter': multilingual.search_index.adapter_name, 'translation_provider': multilingual.translation_provider.provider_name}

@router.get('/search/documents', response_model=list[SearchDocumentOut])
def list_search_documents(db: Session = Depends(get_db)):
    return list(db.scalars(select(SearchDocument).order_by(SearchDocument.indexed_at.desc()).limit(200)))

@router.get('/saved-searches', response_model=list[SavedSearchOut])
def list_saved_searches(db: Session = Depends(get_db)):
    return list(db.scalars(select(SavedSearch).order_by(SavedSearch.created_at.desc()).limit(100)))

@router.post('/saved-searches', response_model=SavedSearchOut)
def create_saved_search(payload: SavedSearchCreateIn, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    saved = workflow.create_saved_search(db, payload.name, payload.query, payload.filters_json)
    audit.log(db, actor=current_user, action='create_saved_search', target_type='saved_search', target_id=saved.id, metadata_json=payload.model_dump())
    db.commit(); db.refresh(saved)
    return saved

@router.get('/saved-searches/{saved_search_id}/run')
def run_saved_search(saved_search_id: str, db: Session = Depends(get_db)):
    saved = db.get(SavedSearch, saved_search_id)
    if saved is None:
        raise HTTPException(status_code=404, detail='saved search not found')
    triaged = triage.run_saved_search(db, saved_search_id)
    if triaged is not None:
        return {'mode': (saved.filters_json or {}).get('scope'), 'results': [getattr(x, '__dict__', {}) for x in triaged]}
    return {'mode': 'search_records', 'results': multilingual.search_records(db, saved.query)}

@router.get('/watchlists', response_model=list[WatchlistOut])
def list_watchlists(db: Session = Depends(get_db)):
    return list(db.scalars(select(Watchlist).order_by(Watchlist.created_at.desc()).limit(100)))

@router.post('/watchlists', response_model=WatchlistOut)
def create_watchlist(payload: WatchlistCreateIn, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    watchlist = workflow.create_watchlist(db, payload.name)
    audit.log(db, actor=current_user, action='create_watchlist', target_type='watchlist', target_id=watchlist.id, metadata_json=payload.model_dump())
    db.commit(); db.refresh(watchlist)
    return watchlist

@router.get('/watchlists/{watchlist_id}/items', response_model=list[WatchlistItemOut])
def list_watchlist_items(watchlist_id: str, db: Session = Depends(get_db)):
    return list(db.scalars(select(WatchlistItem).where(WatchlistItem.watchlist_id == watchlist_id).order_by(WatchlistItem.created_at.desc())))

@router.post('/watchlists/{watchlist_id}/items', response_model=WatchlistItemOut)
def add_watchlist_item(watchlist_id: str, payload: WatchlistItemCreateIn, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    try:
        item = workflow.add_watchlist_item(db, watchlist_id, payload.entity_type, payload.entity_id, payload.tag)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    audit.log(db, actor=current_user, action='add_watchlist_item', target_type='watchlist_item', target_id=item.id, metadata_json=payload.model_dump())
    db.commit(); db.refresh(item)
    return item

@router.get('/source-incidents', response_model=list[SourceIncidentOut])
def list_source_incidents(source_id: str | None = None, owner: str | None = None, status: str | None = None, db: Session = Depends(get_db)):
    return incidents.list_incidents(db, source_id=source_id, owner=owner, status=status)

@router.post('/source-incidents', response_model=SourceIncidentOut)
def create_or_update_source_incident(payload: SourceIncidentCreateIn, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    auth_service.require_role(current_user, 'operator', 'admin')
    incident = incidents.create_or_update_incident(db, source_id=payload.source_id, dead_letter_id=payload.dead_letter_id, owner=payload.owner, status=payload.status, notes=payload.notes)
    audit.log(db, actor=current_user, action='upsert_source_incident', target_type='source_incident', target_id=incident.id, metadata_json=payload.model_dump())
    db.commit(); db.refresh(incident)
    return incident

@router.get('/analyst-reviews', response_model=list[AnalystReviewOut])
def list_analyst_reviews(target_type: str | None = None, target_id: str | None = None, db: Session = Depends(get_db)):
    stmt = select(AnalystReview).order_by(AnalystReview.created_at.desc()).limit(200)
    if target_type:
        stmt = stmt.where(AnalystReview.target_type == target_type)
    if target_id:
        stmt = stmt.where(AnalystReview.target_id == target_id)
    return list(db.scalars(stmt))

@router.post('/analyst-reviews', response_model=AnalystReviewOut)
def create_analyst_note(payload: AnalystNoteCreateIn, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    review = workflow.add_note(db, payload.target_type, payload.target_id, payload.notes, payload.decision)
    audit.log(db, actor=current_user, action='create_analyst_note', target_type=payload.target_type, target_id=payload.target_id, metadata_json={'decision': payload.decision})
    db.commit(); db.refresh(review)
    return review

@router.post('/extracted-records/{record_id}/unlink-company', response_model=ExtractedRecordOut)
def unlink_record_company(record_id: str, db: Session = Depends(get_db)):
    try:
        record = resolver.unlink_record(db, record_id)
        review = AnalystReview(target_type='extracted_record', target_id=record_id, decision='unlinked', notes='Analyst manual split')
        db.add(review)
        db.commit()
        db.refresh(record)
        return record
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))

@router.get('/companies', response_model=list[CompanyOut])
def list_companies(jurisdiction: str | None = None, name_q: str | None = None, watchlist_id: str | None = None, db: Session = Depends(get_db)):
    return triage.filter_companies(db, jurisdiction=jurisdiction, name_q=name_q, watchlist_id=watchlist_id)

@router.get('/companies/filter-summary', response_model=CompanyFilterSummaryOut)
def companies_filter_summary(jurisdiction: str | None = None, watchlist_id: str | None = None, db: Session = Depends(get_db)):
    rows = triage.filter_companies(db, jurisdiction=jurisdiction, watchlist_id=watchlist_id)
    return {'count': len(rows), 'jurisdiction': jurisdiction, 'watchlist_id': watchlist_id}

@router.get('/companies/{company_id}', response_model=CompanyDetailOut)
def company_detail(company_id: str, db: Session = Depends(get_db)):
    company = db.get(Company, company_id)
    if company is None:
        raise HTTPException(status_code=404, detail='company not found')
    aliases = list(db.scalars(select(CompanyAlias).where(CompanyAlias.company_id == company_id)))
    identifiers = list(db.scalars(select(CompanyIdentifier).where(CompanyIdentifier.company_id == company_id)))
    proceedings = list(db.scalars(select(Proceeding).where(Proceeding.company_id == company_id)))
    return {'company': company, 'aliases': aliases, 'identifiers': identifiers, 'proceedings': proceedings}

@router.get('/company-aliases', response_model=list[CompanyAliasOut])
def list_company_aliases(db: Session = Depends(get_db)):
    return list(db.scalars(select(CompanyAlias).order_by(CompanyAlias.created_at.desc()).limit(200)))

@router.get('/company-identifiers', response_model=list[CompanyIdentifierOut])
def list_company_identifiers(db: Session = Depends(get_db)):
    return list(db.scalars(select(CompanyIdentifier).order_by(CompanyIdentifier.created_at.desc()).limit(200)))

@router.get('/proceedings', response_model=list[ProceedingOut])
def list_proceedings(db: Session = Depends(get_db)):
    return list(db.scalars(select(Proceeding).order_by(Proceeding.created_at.desc()).limit(200)))

@router.get('/proceedings/{proceeding_id}', response_model=ProceedingDetailOut)
def proceeding_detail(proceeding_id: str, db: Session = Depends(get_db)):
    proceeding = db.get(Proceeding, proceeding_id)
    if proceeding is None:
        raise HTTPException(status_code=404, detail='proceeding not found')
    events = list(db.scalars(select(ProceedingEvent).where(ProceedingEvent.proceeding_id == proceeding_id)))
    documents = list(db.scalars(select(ProceedingDocument).where(ProceedingDocument.proceeding_id == proceeding_id)))
    enriched_documents = []
    for doc in documents:
        record = db.scalar(select(ExtractedRecord).where(ExtractedRecord.proceeding_id == proceeding_id, ExtractedRecord.raw_artifact_id == doc.raw_artifact_id))
        payload = (record.payload_json or {}) if record else {}
        multi = payload.get('multilingual') or {}
        enriched_documents.append({'id': doc.id, 'proceeding_id': doc.proceeding_id, 'document_type': doc.document_type, 'raw_artifact_id': doc.raw_artifact_id, 'original_language': getattr(record, 'original_language', None), 'translated_english': getattr(record, 'translated_english', None), 'translation_confidence': multi.get('translation_confidence'), 'translation_provenance': multi.get('translation_provenance')})
    return {'proceeding': proceeding, 'events': events, 'documents': enriched_documents}

@router.get('/proceeding-events', response_model=list[ProceedingEventOut])
def list_proceeding_events(db: Session = Depends(get_db)):
    return list(db.scalars(select(ProceedingEvent).order_by(ProceedingEvent.created_at.desc()).limit(200)))

@router.get('/proceeding-documents', response_model=list[ProceedingDocumentOut])
def list_proceeding_documents(db: Session = Depends(get_db)):
    return list(db.scalars(select(ProceedingDocument).order_by(ProceedingDocument.created_at.desc()).limit(200)))

@router.get('/merge-candidates', response_model=list[MergeCandidateOut])
def list_merge_candidates(db: Session = Depends(get_db)):
    return list(db.scalars(select(MergeCandidate).order_by(MergeCandidate.created_at.desc()).limit(200)))

@router.post('/merge-candidates/{candidate_id}/review', response_model=AnalystReviewOut)
def review_merge_candidate(candidate_id: str, decision: str, notes: str | None = None, db: Session = Depends(get_db)):
    candidate = db.get(MergeCandidate, candidate_id)
    if candidate is None:
        raise HTTPException(status_code=404, detail='merge candidate not found')
    candidate.status = decision
    review = AnalystReview(target_type='merge_candidate', target_id=candidate_id, decision=decision, notes=notes)
    db.add(review)
    db.commit()
    db.refresh(review)
    return review

@router.post('/merge-candidates/{candidate_id}/apply', response_model=MergeCandidateOut)
def apply_merge_candidate(candidate_id: str, db: Session = Depends(get_db)):
    try:
        candidate = resolver.apply_merge_candidate(db, candidate_id)
        review = AnalystReview(target_type='merge_candidate', target_id=candidate_id, decision='applied', notes='Analyst explicit merge')
        db.add(review)
        db.commit()
        db.refresh(candidate)
        return candidate
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))

@router.get('/opportunities', response_model=list[OpportunityOut])
def list_opportunities(min_score: float | None = None, jurisdiction: str | None = None, normalized_type: str | None = None, watchlist_id: str | None = None, db: Session = Depends(get_db)):
    return triage.filter_opportunities(db, min_score=min_score, jurisdiction=jurisdiction, normalized_type=normalized_type, watchlist_id=watchlist_id)

@router.get('/opportunities/filter-summary', response_model=OpportunityFilterSummaryOut)
def opportunities_filter_summary(min_score: float | None = None, jurisdiction: str | None = None, normalized_type: str | None = None, watchlist_id: str | None = None, db: Session = Depends(get_db)):
    rows = triage.filter_opportunities(db, min_score=min_score, jurisdiction=jurisdiction, normalized_type=normalized_type, watchlist_id=watchlist_id)
    return {'count': len(rows), 'min_score': min_score, 'jurisdiction': jurisdiction, 'normalized_type': normalized_type, 'watchlist_id': watchlist_id}

@router.get('/opportunities/{opportunity_id}', response_model=OpportunityDetailOut)
def opportunity_detail(opportunity_id: str, db: Session = Depends(get_db)):
    opportunity = db.get(Opportunity, opportunity_id)
    if opportunity is None:
        raise HTTPException(status_code=404, detail='opportunity not found')
    signals = list(db.scalars(select(OpportunitySignal).where(OpportunitySignal.opportunity_id == opportunity_id)))
    related_records = list(db.scalars(select(ExtractedRecord).where(ExtractedRecord.company_id == opportunity.company_id, ExtractedRecord.proceeding_id == opportunity.proceeding_id).limit(20)))
    return {'opportunity': opportunity, 'signals': signals, 'related_records': related_records}

@router.get('/opportunity-signals', response_model=list[OpportunitySignalOut])
def list_opportunity_signals(db: Session = Depends(get_db)):
    return list(db.scalars(select(OpportunitySignal).order_by(OpportunitySignal.created_at.desc()).limit(200)))

@router.get('/alerts/rules', response_model=list[AlertRuleOut])
def list_alert_rules(db: Session = Depends(get_db)):
    return list(db.scalars(select(AlertRule).order_by(AlertRule.created_at.desc()).limit(50)))

@router.get('/alerts/scoring-config', response_model=AlertRuleOut)
def get_scoring_config(db: Session = Depends(get_db)):
    rule = scoring.get_or_create_scoring_rule(db)
    audit.log(db, actor=current_user, action='update_scoring_config', target_type='alert_rule', target_id=rule.id, metadata_json=payload.model_dump())
    db.commit(); db.refresh(rule)
    return rule

@router.put('/alerts/scoring-config', response_model=AlertRuleOut)
def update_scoring_config(payload: ScoringRuleUpdateIn, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    auth_service.require_role(current_user, 'admin')
    rule = scoring.update_scoring_rule(db, payload.model_dump())
    db.commit(); db.refresh(rule)
    return rule

@router.get('/alerts/deliveries', response_model=list[AlertDeliveryOut])
def list_alert_deliveries(db: Session = Depends(get_db)):
    rows = list(db.scalars(select(AlertDelivery).order_by(AlertDelivery.created_at.desc()).limit(50)))
    return [AlertDeliveryOut.model_validate({**row.__dict__, 'status': scoring.alert_status(db, row.id)}) for row in rows]

@router.post('/alerts/deliveries/{alert_delivery_id}/acknowledge', response_model=AnalystReviewOut)
def acknowledge_alert(alert_delivery_id: str, notes: str | None = None, db: Session = Depends(get_db)):
    review = scoring.acknowledge_alert(db, alert_delivery_id, 'acknowledged', notes)
    db.commit(); db.refresh(review)
    return review

@router.post('/alerts/deliveries/{alert_delivery_id}/dismiss', response_model=AnalystReviewOut)
def dismiss_alert(alert_delivery_id: str, notes: str | None = None, db: Session = Depends(get_db)):
    review = scoring.acknowledge_alert(db, alert_delivery_id, 'dismissed', notes)
    db.commit(); db.refresh(review)
    return review
