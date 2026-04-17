import hashlib
import re
from collections import Counter
from dataclasses import dataclass

from app.core.config import get_settings


@dataclass(frozen=True)
class PrivacyVerificationResult:
    k_anonymity: int
    l_diversity: int
    t_closeness: float
    is_compliant: bool
    violations: list[str]
    details: dict


class PrivacyVerificationService:
    def __init__(self):
        self._settings = get_settings()
        self._min_k = self._settings.SAE_K_ANONYMITY

    def verify_dataset(self, records: list[dict], quasi_identifiers: list[str], sensitive_attr: str) -> PrivacyVerificationResult:
        k_result = self._compute_k_anonymity(records, quasi_identifiers)
        l_result = self._compute_l_diversity(records, quasi_identifiers, sensitive_attr)
        t_result = self._compute_t_closeness(records, quasi_identifiers, sensitive_attr)

        violations = []
        if k_result["min_k"] < self._min_k:
            violations.append(f"k-Anonymity violation: minimum k={k_result['min_k']}, required k>={self._min_k}")
        if l_result["min_l"] < 2:
            violations.append(f"l-Diversity violation: minimum l={l_result['min_l']}, required l>=2")
        if t_result["max_t"] > 0.15:
            violations.append(f"t-Closeness violation: maximum t={t_result['max_t']:.4f}, required t<=0.15")

        is_compliant = len(violations) == 0

        return PrivacyVerificationResult(
            k_anonymity=k_result["min_k"],
            l_diversity=l_result["min_l"],
            t_closeness=t_result["max_t"],
            is_compliant=is_compliant,
            violations=violations,
            details={"k_anonymity": k_result, "l_diversity": l_result, "t_closeness": t_result},
        )

    def enforce_k_anonymity(
        self, records: list[dict], quasi_identifiers: list[str], k: int = 5
    ) -> list[dict]:
        groups: dict[tuple, list[dict]] = {}
        for record in records:
            key = tuple(self._generalise(record.get(qi)) for qi in quasi_identifiers)
            groups.setdefault(key, []).append(record)

        result = []
        for key, group in groups.items():
            if len(group) >= k:
                result.extend(group)
            else:
                for record in group:
                    generalised = dict(record)
                    for qi in quasi_identifiers:
                        generalised[qi] = self._suppress(record.get(qi))
                    result.append(generalised)
        return result

    def enforce_l_diversity(
        self, records: list[dict], quasi_identifiers: list[str], sensitive_attr: str, l: int = 2
    ) -> list[dict]:
        groups: dict[tuple, list[dict]] = {}
        for record in records:
            key = tuple(record.get(qi) for qi in quasi_identifiers)
            groups.setdefault(key, []).append(record)

        result = []
        for key, group in groups.items():
            unique_sensitive = len(set(r.get(sensitive_attr) for r in group))
            if unique_sensitive >= l:
                result.extend(group)
            else:
                for record in group:
                    generalised = dict(record)
                    generalised[sensitive_attr] = "[REDACTED]"
                    result.append(generalised)
        return result

    def two_step_anonymise(
        self, records: list[dict], identifiers: list[str], quasi_identifiers: list[str], sensitive_attr: str
    ) -> tuple[list[dict], list[dict]]:
        pseudonymised = []
        token_map = {}
        for record in records:
            pseudo_record = dict(record)
            for identifier in identifiers:
                raw_value = record.get(identifier)
                if raw_value is not None:
                    token = self._pseudonymise(str(raw_value), identifier)
                    token_map[token] = raw_value
                    pseudo_record[identifier] = token
            pseudonymised.append(pseudo_record)

        irreversible = self.enforce_k_anonymity(pseudonymised, quasi_identifiers, self._min_k)
        irreversible = self.enforce_l_diversity(irreversible, quasi_identifiers, sensitive_attr)
        for record in irreversible:
            for qi in quasi_identifiers:
                record[qi] = self._generalise(record.get(qi))

        return pseudonymised, irreversible

    def _compute_k_anonymity(self, records: list[dict], quasi_identifiers: list[str]) -> dict:
        groups: dict[tuple, int] = Counter()
        for record in records:
            key = tuple(record.get(qi) for qi in quasi_identifiers)
            groups[key] += 1
        counts = list(groups.values())
        return {
            "min_k": min(counts) if counts else 0,
            "avg_k": sum(counts) / len(counts) if counts else 0,
            "groups": len(groups),
            "violated_under_5": sum(1 for c in counts if c < 5),
            "distribution": dict(Counter(counts)),
        }

    def _compute_l_diversity(self, records: list[dict], quasi_identifiers: list[str], sensitive_attr: str) -> dict:
        groups: dict[tuple, list] = {}
        for record in records:
            key = tuple(record.get(qi) for qi in quasi_identifiers)
            groups.setdefault(key, []).append(record.get(sensitive_attr))

        l_values = [len(set(v)) for v in groups.values()]
        return {
            "min_l": min(l_values) if l_values else 0,
            "avg_l": sum(l_values) / len(l_values) if l_values else 0,
            "groups": len(groups),
            "distribution": dict(Counter(l_values)),
        }

    def _compute_t_closeness(self, records: list[dict], quasi_identifiers: list[str], sensitive_attr: str) -> dict:
        global_dist = Counter(r.get(sensitive_attr) for r in records)
        total = len(records)
        global_freq = {k: v / total for k, v in global_dist.items()}

        groups: dict[tuple, list] = {}
        for record in records:
            key = tuple(record.get(qi) for qi in quasi_identifiers)
            groups.setdefault(key, []).append(record)

        distances = []
        for key, group_records in groups.items():
            group_dist = Counter(r.get(sensitive_attr) for r in group_records)
            group_total = len(group_records)
            group_freq = {k: v / group_total for k, v in group_dist.items()}
            all_keys = set(global_freq.keys()) | set(group_freq.keys())
            distance = sum(abs(global_freq.get(k, 0) - group_freq.get(k, 0)) for k in all_keys) / 2
            distances.append(distance)

        return {
            "max_t": max(distances) if distances else 0.0,
            "avg_t": sum(distances) / len(distances) if distances else 0.0,
            "compliant": all(d <= 0.15 for d in distances),
            "group_distances": distances,
        }

    def _generalise(self, value) -> str:
        if value is None:
            return "N/A"
        if isinstance(value, (int, float)):
            bracket = int(value / 10) * 10
            return f"{bracket}-{bracket+9}"
        return str(value)

    def _suppress(self, value) -> str:
        return "[SUPPRESSED]"

    def _pseudonymise(self, value: str, field_type: str) -> str:
        key = f"{self._settings.JWT_SECRET_KEY}:{field_type}:{value}"
        token_hash = hashlib.sha256(key.encode()).hexdigest()[:8]
        return f"[{field_type.upper()}-{token_hash}]"
