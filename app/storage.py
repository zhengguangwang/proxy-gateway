import json
import os
import threading
import time
from typing import List, Optional

from .models import RouteRule


class RuleStore:
    def __init__(self, path: str):
        self.path = path
        self._lock = threading.RLock()
        self._mtime = 0.0
        self._rules: List[RouteRule] = []
        self._ensure_file()
        self._load()

    def _ensure_file(self):
        d = os.path.dirname(self.path)
        if d and not os.path.exists(d):
            os.makedirs(d, exist_ok=True)
        if not os.path.exists(self.path):
            with open(self.path, "w", encoding="utf-8") as f:
                json.dump([], f, ensure_ascii=False, indent=2)

    def _load(self):
        with self._lock:
            try:
                m = os.path.getmtime(self.path)
                if m <= self._mtime and self._rules:
                    return
                with open(self.path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                self._rules = [RouteRule(**item) for item in data]
                self._mtime = m
            except Exception:
                pass

    def _save(self):
        with self._lock:
            data = [r.model_dump() for r in self._rules]
            with open(self.path, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            self._mtime = os.path.getmtime(self.path)

    def list(self) -> List[RouteRule]:
        self._load()
        return list(sorted(self._rules, key=lambda r: (r.priority, r.source_url)))

    def get(self, rule_id: str) -> Optional[RouteRule]:
        self._load()
        for r in self._rules:
            if r.id == rule_id:
                return r
        return None

    def add(self, rule: RouteRule) -> RouteRule:
        with self._lock:
            ts = time.time()
            rule.created_at = ts
            rule.updated_at = ts
            self._rules.append(rule)
            self._save()
            return rule

    def update(self, rule_id: str, patch: dict) -> Optional[RouteRule]:
        with self._lock:
            for i, r in enumerate(self._rules):
                if r.id == rule_id:
                    data = r.model_dump()
                    data.update(patch)
                    data["updated_at"] = time.time()
                    nr = RouteRule(**data)
                    self._rules[i] = nr
                    self._save()
                    return nr
        return None

    def delete(self, rule_id: str) -> bool:
        with self._lock:
            for i, r in enumerate(self._rules):
                if r.id == rule_id:
                    del self._rules[i]
                    self._save()
                    return True
        return False

    def set_enabled(self, rule_id: str, enabled: bool) -> Optional[RouteRule]:
        return self.update(rule_id, {"enabled": enabled})

    def set_priority(self, rule_id: str, priority: int) -> Optional[RouteRule]:
        return self.update(rule_id, {"priority": priority})

