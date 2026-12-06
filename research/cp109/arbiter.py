"""Experimental CP109 shadow arbiter; never a production decision authority."""
import math
from dataclasses import dataclass
from typing import Mapping

QUESTIONS = {
    'error': 'Does the original English contain a grammatical error (not style)?',
    'necessary': 'Is the proposed edit necessary for grammatical correction rather than optional style?',
    'correct': 'Is the proposed English grammatically correct in context?',
    'meaning': 'Does the proposal preserve the original meaning, including negation, modality, names and quantities?',
    'explanation': 'Does the supplied Russian explanation accurately describe the actual correction?'
}

@dataclass(frozen=True)
class Result:
    decision: str
    reason: str
    confidence: float | None = None


def decide(answers: Mapping, *, threshold: float | None, calibrated: bool,
           complete: bool, anchor_safe: bool, explanation_present: bool) -> Result:
    """Only a held-out-calibrated shadow decision; missing evidence means abstain."""
    if not complete or not anchor_safe or not explanation_present:
        return Result('ABSTAIN', 'INCOMPLETE_OR_UNSAFE')
    if not calibrated or threshold is None or not 0.5 < threshold <= 1:
        return Result('ABSTAIN', 'UNCALIBRATED')
    checked = {}
    try:
        for name in QUESTIONS:
            a = answers[name]
            p = a['probabilities']
            if set(p) != {'yes', 'no', 'unclear'}:
                raise ValueError('bad labels')
            if any(type(v) not in (int, float) or not math.isfinite(v) or not 0 <= v <= 1 for v in p.values()):
                raise ValueError('bad probabilities')
            if abs(sum(p.values()) - 1) > 2e-4:
                raise ValueError('bad sum')
            ranked = sorted(p, key=p.get, reverse=True)
            if ranked[0] != a['choice'] or p[ranked[0]] == p[ranked[1]]:
                raise ValueError('inconsistent choice')
            if a.get('abstain') or a.get('unbound') or a.get('route', 'auto') != 'auto':
                return Result('ABSTAIN', 'BACKEND_REVIEW')
            checked[name] = (ranked[0], p[ranked[0]])
    except (KeyError, TypeError, ValueError, AttributeError):
        return Result('ABSTAIN', 'INVALID_BACKEND_OUTPUT')
    for name, (label, score) in checked.items():
        if label == 'no' and score >= threshold:
            return Result('REJECT', name.upper() + '_NEGATIVE', score)
    if all(label == 'yes' and score >= threshold for label, score in checked.values()):
        return Result('ACCEPT', 'ALL_CHECKS_POSITIVE', min(score for _, score in checked.values()))
    return Result('ABSTAIN', 'INSUFFICIENT_CONFIDENCE')


def question_set(reverse=False):
    options = [('yes', 'yes, supported'), ('no', 'no, contradicted'), ('unclear', 'insufficient evidence')]
    return {k: {'type': 'choice', 'instructions': v, 'criteria': dict(reversed(options) if reverse else options)} for k, v in QUESTIONS.items()}


def shadow_predict(agent, state: str, *, threshold=None, calibrated=False,
                   anchor_safe=False, explanation_present=False):
    """Inject an explicitly pinned local classic Laya agent. No implicit downloads."""
    if not isinstance(state, str) or not state.strip():
        return Result('ABSTAIN', 'EMPTY_STATE')
    decisions = []
    try:
        for reverse in (False, True):
            out = agent.predict(state, question_set(reverse))
            usage = out['usage']
            complete = usage.get('truncated') is False and not usage.get('collapsed_options') and usage.get('state_tokens_dropped') == 0
            decisions.append(decide(out['answers'], threshold=threshold, calibrated=calibrated,
                                    complete=complete, anchor_safe=anchor_safe, explanation_present=explanation_present))
    except Exception:
        return Result('ABSTAIN', 'BACKEND_FAILURE')
    a, b = decisions
    if a.decision != b.decision or a.reason != b.reason:
        return Result('ABSTAIN', 'OPTION_ORDER_DISAGREEMENT')
    return Result(a.decision, a.reason, min(a.confidence, b.confidence) if a.confidence is not None and b.confidence is not None else None)
