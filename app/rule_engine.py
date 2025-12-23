from urllib.parse import urlparse
from typing import Optional, Tuple

from .models import RouteRule


def _parse_source(source_url: str) -> Tuple[Optional[str], str]:
    p = urlparse(source_url if "://" in source_url else f"//{source_url}", allow_fragments=True)
    host = p.hostname
    path = p.path or ""
    return host, path.rstrip("/")


def _parse_target(target_url: str) -> Tuple[str, str, str]:
    p = urlparse(target_url)
    scheme = p.scheme or "http"
    host = p.netloc
    base_path = (p.path or "").rstrip("/")
    return scheme, host, base_path


class RuleEngine:
    def __init__(self, rules_provider):
        self.rules_provider = rules_provider

    def match(self, host: Optional[str], path: str) -> Optional[RouteRule]:
        rules = self.rules_provider.list()
        for r in rules:
            if not r.enabled:
                continue
            shost, spath = _parse_source(r.source_url)
            if shost and host and shost.lower() != host.lower():
                continue
            if spath and not path.startswith(spath):
                continue
            return r
        return None

    def build_target(self, rule: RouteRule, src_path: str, query: str) -> str:
        scheme, host, base = _parse_target(rule.target_url)
        shost, spath = _parse_source(rule.source_url)
        rest = src_path[len(spath) :] if spath and src_path.startswith(spath) else src_path
        path = f"{base}{rest}"
        url = f"{scheme}://{host}{path}"
        if query:
            url = f"{url}?{query}"
        return url

