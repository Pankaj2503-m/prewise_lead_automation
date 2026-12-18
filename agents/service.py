"""Qualification validation with one bounded regenerate/repair retry."""
import logging
from collections.abc import Callable
from backend.models import Qualification
from agents.qualifier import qualify
from agents.providers import LocalProvider, configured_provider

logger = logging.getLogger(__name__)

def qualify_with_retry(text: str, supplied=None, *, provider=None, attempts: int = 2) -> Qualification:
    selected = provider or configured_provider()
    if selected is qualify:
        selected = LocalProvider()
    last_error = None
    for attempt in range(attempts):
        try:
            # The second pass is the repair pass: request a fresh structured result
            # using the stricter clarification prompt version.
            raw = selected.qualify(text, supplied, prompt_version='v1' if attempt == 0 else 'v2') if hasattr(selected,'qualify') else selected(text, supplied, prompt_version='v1' if attempt == 0 else 'v2')
            if isinstance(raw, Qualification):
                result=Qualification.model_validate(raw.model_dump())
            elif isinstance(raw, dict):
                result=Qualification.model_validate(raw)
            else:
                raise TypeError('Provider returned a non-structured qualification')
            if not isinstance(selected,LocalProvider):
                # Always use local deterministic rubric and explicit safety signals
                # as guardrails around the model's extracted fields and confidence.
                guard=qualify(text,supplied,'v1')
                result=result.model_copy(update={'score':guard.score,'classification':guard.classification,'signals':guard.signals,'explanation':guard.explanation,'sensitive':result.sensitive or guard.sensitive,'opt_out':result.opt_out or guard.opt_out})
            return result
        except Exception as exc:
            last_error = exc
            logger.warning('Qualification attempt %d failed (%s)', attempt + 1, type(exc).__name__)
    raise RuntimeError(f'Qualification failed after {attempts} attempts') from last_error
