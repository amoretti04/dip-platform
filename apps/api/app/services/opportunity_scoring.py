from __future__ import annotations
from dataclasses import dataclass
from sqlalchemy import select
from sqlalchemy.orm import Session
from packages.domain.src.models import AlertDelivery, AlertRule, AnalystReview, ExtractedRecord, Opportunity, OpportunitySignal

DEFAULT_SCORING_RULE = {
    'signal_weights': {
        'bankruptcy_filing': 35.0,
        'restructuring': 28.0,
        'administrator_appointment': 22.0,
        'asset_sale': 12.0,
    },
    'boosts': {
        'linked_proceeding': 10.0,
        'linked_company': 5.0,
        'special_situation_signal': 18.0,
    },
    'exclusions': {
        'residential_real_estate': ['residential', 'wohnung', 'appartement', 'foreclosure home'],
        'consumer_insolvency': ['consumer insolvency', 'personal bankruptcy', 'individual debtor'],
        'npl_workflow': ['npl', 'non-performing loan', 'loan portfolio'],
    },
    'priority_threshold': 60.0,
}

@dataclass(slots=True)
class OpportunityScoreResult:
    opportunity_id: str | None
    score: float
    excluded: bool
    reason_codes: list[str]
    priority_alert_created: bool

class OpportunityScoringService:
    def get_or_create_scoring_rule(self, db: Session) -> AlertRule:
        rule = db.scalar(select(AlertRule).where(AlertRule.name == 'opportunity_scoring_config'))
        if rule is None:
            rule = AlertRule(name='opportunity_scoring_config', rule_json=DEFAULT_SCORING_RULE)
            db.add(rule)
            db.flush()
        return rule

    def update_scoring_rule(self, db: Session, payload: dict) -> AlertRule:
        rule = self.get_or_create_scoring_rule(db)
        rule.rule_json = payload
        db.flush()
        return rule

    def score_record(self, db: Session, record: ExtractedRecord) -> OpportunityScoreResult:
        config = self.get_or_create_scoring_rule(db).rule_json
        signal_weights = config['signal_weights']
        boosts = config['boosts']
        exclusions_config = config['exclusions']
        priority_threshold = float(config['priority_threshold'])

        payload = record.payload_json or {}
        fields = payload.get('fields') or {}
        title = (fields.get('title') or payload.get('title') or '').lower()
        text_preview = (payload.get('text_preview') or '').lower()
        corpus = f'{title} {text_preview}'
        exclusions = [code for code, terms in exclusions_config.items() if any(term in corpus for term in terms)]
        reason_codes: list[str] = []
        if exclusions:
            opportunity = self._upsert_opportunity(db, record, score=0.0, explanation={'excluded': True, 'exclusion_codes': exclusions, 'reason_codes': [], 'config_version': self.get_or_create_scoring_rule(db).id})
            return OpportunityScoreResult(opportunity_id=opportunity.id, score=0.0, excluded=True, reason_codes=exclusions, priority_alert_created=False)
        score = 0.0
        signals = fields.get('signals') or {}
        for signal_type in signals.keys():
            weight = signal_weights.get(signal_type)
            if weight is not None:
                score += weight
                reason_codes.append(signal_type)
        if record.proceeding_id:
            score += boosts['linked_proceeding']
            reason_codes.append('linked_proceeding')
        if record.company_id:
            score += boosts['linked_company']
            reason_codes.append('linked_company')
        if 'investor search' in corpus or 'going concern' in corpus or 'dip financing' in corpus:
            score += boosts['special_situation_signal']
            reason_codes.append('special_situation_signal')
        score = min(score, 100.0)
        opportunity = self._upsert_opportunity(db, record, score=score, explanation={'excluded': False, 'reason_codes': reason_codes, 'score_breakdown': self._score_breakdown(reason_codes, signal_weights, boosts), 'priority_threshold': priority_threshold, 'config_version': self.get_or_create_scoring_rule(db).id, 'last_scored_record_uid': record.record_uid})
        self._sync_signals(db, opportunity.id, reason_codes, signal_weights)
        priority_alert_created = False
        if score >= priority_threshold:
            priority_alert_created = self._emit_priority_alert(db, opportunity.id)
        return OpportunityScoreResult(opportunity_id=opportunity.id, score=score, excluded=False, reason_codes=reason_codes, priority_alert_created=priority_alert_created)

    def alert_status(self, db: Session, alert_delivery_id: str) -> str:
        review = db.scalar(select(AnalystReview).where(AnalystReview.target_type == 'alert_delivery', AnalystReview.target_id == alert_delivery_id).order_by(AnalystReview.created_at.desc()))
        return review.decision if review and review.decision else 'new'

    def acknowledge_alert(self, db: Session, alert_delivery_id: str, decision: str, notes: str | None = None) -> AnalystReview:
        review = AnalystReview(target_type='alert_delivery', target_id=alert_delivery_id, decision=decision, notes=notes)
        db.add(review)
        db.flush()
        return review

    def _score_breakdown(self, reason_codes: list[str], signal_weights: dict, boosts: dict) -> list[dict]:
        items = []
        for code in reason_codes:
            if code in signal_weights:
                items.append({'code': code, 'weight': signal_weights[code]})
            elif code in boosts:
                items.append({'code': code, 'weight': boosts[code]})
        return items

    def _upsert_opportunity(self, db: Session, record: ExtractedRecord, *, score: float, explanation: dict) -> Opportunity:
        existing = db.scalar(select(Opportunity).where(Opportunity.company_id == record.company_id, Opportunity.proceeding_id == record.proceeding_id))
        if existing:
            existing.score = score
            existing.explanation_json = explanation
            return existing
        opportunity = Opportunity(company_id=record.company_id, proceeding_id=record.proceeding_id, score=score, explanation_json=explanation)
        db.add(opportunity)
        db.flush()
        return opportunity

    def _sync_signals(self, db: Session, opportunity_id: str, reason_codes: list[str], signal_weights: dict) -> None:
        for code in reason_codes:
            if code not in signal_weights:
                continue
            existing = db.scalar(select(OpportunitySignal).where(OpportunitySignal.opportunity_id == opportunity_id, OpportunitySignal.signal_type == code))
            if existing is None:
                db.add(OpportunitySignal(opportunity_id=opportunity_id, signal_type=code, weight=signal_weights[code]))

    def _emit_priority_alert(self, db: Session, opportunity_id: str) -> bool:
        rule = db.scalar(select(AlertRule).where(AlertRule.name == 'high_priority_opportunity'))
        if rule is None:
            rule = AlertRule(name='high_priority_opportunity', rule_json={'channel': 'in_app'})
            db.add(rule)
            db.flush()
        existing = db.scalar(select(AlertDelivery).where(AlertDelivery.alert_rule_id == rule.id, AlertDelivery.channel == f'in_app:{opportunity_id}'))
        if existing is not None:
            return False
        db.add(AlertDelivery(alert_rule_id=rule.id, channel=f'in_app:{opportunity_id}'))
        return True
