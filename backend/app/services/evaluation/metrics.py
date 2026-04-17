import time
from collections import Counter
from dataclasses import dataclass, field
from typing import Any

import numpy as np
from rouge_score import rouge_scorer
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    matthews_corrcoef,
    precision_recall_fscore_support,
)


@dataclass
class MetricResult:
    name: str
    value: float
    benchmark: str | None = None
    details: dict[str, Any] = field(default_factory=dict)


class SummarisationMetrics:
    def __init__(self):
        self._scorer = rouge_scorer.RougeScorer(["rouge1", "rouge2", "rougeL"], use_stemmer=True)

    def compute(self, predictions: list[str], references: list[str]) -> list[MetricResult]:
        if len(predictions) != len(references):
            raise ValueError("predictions and references must have equal length")

        scores = {"rouge1": [], "rouge2": [], "rougeL": []}
        for pred, ref in zip(predictions, references):
            result = self._scorer.score(ref, pred)
            scores["rouge1"].append(result["rouge1"].fmeasure)
            scores["rouge2"].append(result["rouge2"].fmeasure)
            scores["rougeL"].append(result["rougeL"].fmeasure)

        return [
            MetricResult(name="ROUGE-1", value=float(np.mean(scores["rouge1"])), benchmark="CNN/DailyMail"),
            MetricResult(name="ROUGE-2", value=float(np.mean(scores["rouge2"])), benchmark="CNN/DailyMail"),
            MetricResult(name="ROUGE-L", value=float(np.mean(scores["rougeL"])), benchmark="CNN/DailyMail"),
        ]

    def compute_bertscore(self, predictions: list[str], references: list[str]) -> MetricResult:
        try:
            from bert_score import score as bert_score
            p, r, f1 = bert_score(predictions, references, lang="en", verbose=False)
            return MetricResult(name="BERTScore-F1", value=float(f1.mean()), benchmark="CNN/DailyMail")
        except ImportError:
            return MetricResult(name="BERTScore-F1", value=0.0, details={"note": "bert_score not installed"})


class ClassificationMetrics:
    def compute(
        self,
        y_true: list[str],
        y_pred: list[str],
        labels: list[str] | None = None,
    ) -> list[MetricResult]:
        labels = labels or sorted(set(y_true) | set(y_pred))
        macro_f1 = f1_score(y_true, y_pred, labels=labels, average="macro", zero_division=0)
        mcc = matthews_corrcoef(y_true, y_pred)
        accuracy = accuracy_score(y_true, y_pred)
        precision, recall, f1, support = precision_recall_fscore_support(
            y_true, y_pred, labels=labels, zero_division=0
        )
        cm = confusion_matrix(y_true, y_pred, labels=labels)

        tp_fp_fn = {}
        for i, label in enumerate(labels):
            tp = int(cm[i, i])
            fp = int(cm[:, i].sum() - cm[i, i])
            fn = int(cm[i, :].sum() - cm[i, i])
            tn = int(cm.sum() - tp - fp - fn)
            tp_fp_fn[label] = {"TP": tp, "FP": fp, "FN": fn, "TN": tn}

        return [
            MetricResult(name="Macro-F1", value=float(macro_f1), benchmark="SAE Classification"),
            MetricResult(name="MCC", value=float(mcc), benchmark="SAE Classification"),
            MetricResult(name="Accuracy", value=float(accuracy), details=tp_fp_fn),
        ]


class TextRecognitionMetrics:
    def character_error_rate(self, predictions: list[str], references: list[str]) -> MetricResult:
        total_edits = 0
        total_chars = 0
        for pred, ref in zip(predictions, references):
            dist = self._levenshtein_distance(pred, ref)
            total_edits += dist
            total_chars += len(ref)
        cer = total_edits / max(total_chars, 1)
        return MetricResult(name="CER", value=float(cer), benchmark="ICDAR 2019 ArT / SROIE")

    def word_error_rate(self, predictions: list[str], references: list[str]) -> MetricResult:
        total_edits = 0
        total_words = 0
        for pred, ref in zip(predictions, references):
            pred_words = pred.split()
            ref_words = ref.split()
            dist = self._levenshtein_distance(" ".join(pred_words), " ".join(ref_words))
            total_edits += dist
            total_words += len(ref_words)
        wer = total_edits / max(total_words, 1)
        return MetricResult(name="WER", value=float(wer), benchmark="ICDAR 2019 ArT / SROIE")

    @staticmethod
    def _levenshtein_distance(s1: str, s2: str) -> int:
        if len(s1) < len(s2):
            return TextRecognitionMetrics._levenshtein_distance(s2, s1)
        if len(s2) == 0:
            return len(s1)
        prev_row = list(range(len(s2) + 1))
        for i, c1 in enumerate(s1):
            curr_row = [i + 1]
            for j, c2 in enumerate(s2):
                insertions = prev_row[j + 1] + 1
                deletions = curr_row[j] + 1
                substitutions = prev_row[j] + (c1 != c2)
                curr_row.append(min(insertions, deletions, substitutions))
            prev_row = curr_row
        return prev_row[-1]


class RetrievalMetrics:
    def precision_at_k(self, relevant: set[str], retrieved: list[str], k: int) -> float:
        retrieved_k = retrieved[:k]
        hits = sum(1 for r in retrieved_k if r in relevant)
        return hits / max(k, 1)

    def recall_at_k(self, relevant: set[str], retrieved: list[str], k: int) -> float:
        retrieved_k = retrieved[:k]
        hits = sum(1 for r in retrieved_k if r in relevant)
        return hits / max(len(relevant), 1)

    def mean_average_precision(self, queries: list[tuple[set[str], list[str]]]) -> MetricResult:
        aps = []
        for relevant, retrieved in queries:
            if not relevant:
                continue
            hits = 0
            precision_sum = 0.0
            for i, r in enumerate(retrieved):
                if r in relevant:
                    hits += 1
                    precision_sum += hits / (i + 1)
            aps.append(precision_sum / max(len(relevant), 1))
        return MetricResult(
            name="MAP",
            value=float(np.mean(aps)) if aps else 0.0,
            benchmark="RAG Retrieval",
        )

    def ndcg_at_k(self, relevant: set[str], retrieved: list[str], k: int) -> float:
        dcg = 0.0
        for i, r in enumerate(retrieved[:k]):
            if r in relevant:
                dcg += 1.0 / np.log2(i + 2)
        idcg = sum(1.0 / np.log2(i + 2) for i in range(min(len(relevant), k)))
        return dcg / max(idcg, 1e-10)


class AnonymisationMetrics:
    def k_anonymity(self, records: list[dict], quasi_identifiers: list[str]) -> MetricResult:
        groups: dict[tuple, int] = Counter()
        for record in records:
            key = tuple(record.get(qi) for qi in quasi_identifiers)
            groups[key] += 1
        min_k = min(groups.values()) if groups else 0
        avg_k = float(np.mean(list(groups.values()))) if groups else 0.0
        violated = sum(1 for v in groups.values() if v < 5)
        return MetricResult(
            name="k-Anonymity",
            value=float(min_k),
            benchmark="DPDP Act 2023",
            details={"min_k": min_k, "avg_k": avg_k, "groups": len(groups), "violated_under_5": violated},
        )

    def l_diversity(self, records: list[dict], quasi_identifiers: list[str], sensitive_attr: str) -> MetricResult:
        groups: dict[tuple, list] = {}
        for record in records:
            key = tuple(record.get(qi) for qi in quasi_identifiers)
            groups.setdefault(key, []).append(record.get(sensitive_attr))
        min_l = min(len(set(v)) for v in groups.values()) if groups else 0
        avg_l = float(np.mean([len(set(v)) for v in groups.values()])) if groups else 0.0
        return MetricResult(
            name="l-Diversity",
            value=float(min_l),
            benchmark="DPDP Act 2023",
            details={"min_l": min_l, "avg_l": avg_l, "groups": len(groups)},
        )

    def t_closeness(
        self, records: list[dict], quasi_identifiers: list[str], sensitive_attr: str
    ) -> MetricResult:
        global_dist = Counter(r.get(sensitive_attr) for r in records)
        total = len(records)
        global_freq = {k: v / total for k, v in global_dist.items()}

        groups: dict[tuple, list] = {}
        for record in records:
            key = tuple(record.get(qi) for qi in quasi_identifiers)
            groups.setdefault(key, []).append(record)

        max_distance = 0.0
        for key, group_records in groups.items():
            group_dist = Counter(r.get(sensitive_attr) for r in group_records)
            group_total = len(group_records)
            group_freq = {k: v / group_total for k, v in group_dist.items()}

            all_keys = set(global_freq.keys()) | set(group_freq.keys())
            distance = sum(abs(global_freq.get(k, 0) - group_freq.get(k, 0)) for k in all_keys) / 2
            max_distance = max(max_distance, distance)

        return MetricResult(
            name="t-Closeness",
            value=float(max_distance),
            benchmark="DPDP Act 2023",
            details={"max_t": max_distance, "groups": len(groups), "compliant": max_distance <= 0.15},
        )

    def pii_recall_precision(self, true_pii: list[dict], detected_pii: list[dict]) -> list[MetricResult]:
        true_set = {(p["entity_type"], p["start"], p["end"]) for p in true_pii}
        detected_set = {(p["entity_type"], p["start"], p["end"]) for p in detected_pii}
        tp = len(true_set & detected_set)
        fp = len(detected_set - true_set)
        fn = len(true_set - detected_set)
        precision = tp / max(tp + fp, 1)
        recall = tp / max(tp + fn, 1)
        f1 = 2 * precision * recall / max(precision + recall, 1e-10)
        return [
            MetricResult(name="PII Recall", value=float(recall), benchmark="i2b2/VA NER"),
            MetricResult(name="PII Precision", value=float(precision), benchmark="i2b2/VA NER"),
            MetricResult(name="PII F1", value=float(f1), benchmark="i2b2/VA NER"),
        ]


class SegmentationMetrics:
    def mean_iou(self, predictions: list[dict], references: list[dict], num_classes: int) -> MetricResult:
        ious = []
        for cls in range(num_classes):
            tp = fp = fn = 0
            for pred, ref in zip(predictions, references):
                pred_mask = pred.get("mask", {}).get(str(cls), [])
                ref_mask = ref.get("mask", {}).get(str(cls), [])
                pred_set = set(map(tuple, pred_mask))
                ref_set = set(map(tuple, ref_mask))
                tp += len(pred_set & ref_set)
                fp += len(pred_set - ref_set)
                fn += len(ref_set - pred_set)
            iou = tp / max(tp + fp + fn, 1)
            ious.append(iou)
        return MetricResult(
            name="mIoU",
            value=float(np.mean(ious)) if ious else 0.0,
            benchmark="PubLayNet / DocLayNet",
        )


class CompletenessMetrics:
    def completeness_f1(
        self, predicted_missing: list[str], actual_missing: list[str], all_fields: list[str]
    ) -> list[MetricResult]:
        pred_set = set(predicted_missing)
        actual_set = set(actual_missing)
        all_set = set(all_fields)
        tp = len(pred_set & actual_set)
        fp = len(pred_set - actual_set)
        fn = len(actual_set - pred_set)
        tn = len(all_set - pred_set - actual_set)
        precision = tp / max(tp + fp, 1)
        recall = tp / max(tp + fn, 1)
        f1 = 2 * precision * recall / max(precision + recall, 1e-10)
        return [
            MetricResult(name="Completeness Precision", value=float(precision), benchmark="Schedule Y Checklist"),
            MetricResult(name="Completeness Recall", value=float(recall), benchmark="Schedule Y Checklist"),
            MetricResult(name="Completeness F1", value=float(f1), benchmark="Schedule Y Checklist"),
            MetricResult(
                name="Confusion Matrix",
                value=float(f1),
                details={"TP": tp, "FP": fp, "FN": fn, "TN": tn},
            ),
        ]


class LatencyMetrics:
    def __init__(self):
        self._timers: dict[str, list[float]] = {}

    def start(self, task_name: str) -> float:
        return time.perf_counter()

    def stop(self, task_name: str, start_time: float) -> float:
        elapsed = time.perf_counter() - start_time
        self._timers.setdefault(task_name, []).append(elapsed)
        return elapsed

    def report(self, task_name: str | None = None) -> list[MetricResult]:
        results = []
        tasks = {task_name: self._timers[task_name]} if task_name else self._timers
        for name, times in tasks.items():
            arr = np.array(times)
            results.append(MetricResult(
                name=f"Latency-{name}",
                value=float(np.mean(arr)),
                details={
                    "p50": float(np.percentile(arr, 50)),
                    "p95": float(np.percentile(arr, 95)),
                    "p99": float(np.percentile(arr, 99)),
                    "min": float(arr.min()),
                    "max": float(arr.max()),
                    "samples": len(arr),
                },
            ))
        return results
