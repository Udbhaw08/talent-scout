import os
from langchain.chat_models import init_chat_model


def _models():
    names = [os.getenv("MODEL"), os.getenv("FALLBACK_MODEL")]
    if not names[0]:
        raise RuntimeError("Set MODEL in .env (provider:model)")
    return [init_chat_model(n, temperature=0) for n in names if n]


def _chain(runnables):
    first, *rest = [r.with_retry(stop_after_attempt=3) for r in runnables]
    return first.with_fallbacks(rest) if rest else first


def structured(schema):
    return _chain([m.with_structured_output(schema) for m in _models()])


def with_tools(tools):
    return _chain([m.bind_tools(tools) for m in _models()])
