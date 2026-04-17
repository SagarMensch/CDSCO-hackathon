import json
import time
import uuid
from dataclasses import dataclass, field
from typing import Any

from app.services.evaluation.metrics import (
    AnonymisationMetrics,
    ClassificationMetrics,
    CompletenessMetrics,
    LatencyMetrics,
    MetricResult,
    SummarisationMetrics,
    TextRecognitionMetrics,
)


@dataclass
class ModelComparison:
    model_name: str
    task: str
    metrics: list[MetricResult]
    latency_ms: float
    parameters: dict[str, Any] = field(default_factory=dict)


class ModelEvaluationPipeline:
    def __init__(self):
        self._latency = LatencyMetrics()

    def evaluate_anonymisation(
        self,
        true_pii: list[dict],
        detected_pii: list[dict],
        records: list[dict],
        quasi_identifiers: list[str],
        sensitive_attr: str,
        model_name: str = "spaCy+Regex+LLM",
    ) -> ModelComparison:
        start = self._latency.start("anonymisation")
        anon_metrics = AnonymisationMetrics()
        pii_results = anon_metrics.pii_recall_precision(true_pii, detected_pii)
        k_result = anon_metrics.k_anonymity(records, quasi_identifiers)
        l_result = anon_metrics.l_diversity(records, quasi_identifiers, sensitive_attr)
        t_result = anon_metrics.t_closeness(records, quasi_identifiers, sensitive_attr)
        elapsed = self._latency.stop("anonymisation", start)

        all_metrics = pii_results + [k_result, l_result, t_result]
        return ModelComparison(
            model_name=model_name,
            task="anonymisation",
            metrics=all_metrics,
            latency_ms=elapsed * 1000,
        )

    def evaluate_classification(
        self,
        y_true: list[str],
        y_pred: list[str],
        labels: list[str] | None = None,
        model_name: str = "LLaMA-3.1-8B",
    ) -> ModelComparison:
        start = self._latency.start("classification")
        cls_metrics = ClassificationMetrics()
        results = cls_metrics.compute(y_true, y_pred, labels)
        elapsed = self._latency.stop("classification", start)

        return ModelComparison(
            model_name=model_name,
            task="classification",
            metrics=results,
            latency_ms=elapsed * 1000,
        )

    def evaluate_summarisation(
        self,
        predictions: list[str],
        references: list[str],
        model_name: str = "LLaMA-3.1-8B",
    ) -> ModelComparison:
        start = self._latency.start("summarisation")
        summ_metrics = SummarisationMetrics()
        rouge_results = summ_metrics.compute(predictions, references)
        bert_result = summ_metrics.compute_bertscore(predictions, references)
        elapsed = self._latency.stop("summarisation", start)

        return ModelComparison(
            model_name=model_name,
            task="summarisation",
            metrics=rouge_results + [bert_result],
            latency_ms=elapsed * 1000,
        )

    def evaluate_ocr(
        self,
        predictions: list[str],
        references: list[str],
        model_name: str = "PaddleOCR+TrOCR",
    ) -> ModelComparison:
        start = self._latency.start("ocr")
        ocr_metrics = TextRecognitionMetrics()
        cer = ocr_metrics.character_error_rate(predictions, references)
        wer = ocr_metrics.word_error_rate(predictions, references)
        elapsed = self._latency.stop("ocr", start)

        return ModelComparison(
            model_name=model_name,
            task="ocr",
            metrics=[cer, wer],
            latency_ms=elapsed * 1000,
        )

    def evaluate_completeness(
        self,
        predicted_missing: list[str],
        actual_missing: list[str],
        all_fields: list[str],
        model_name: str = "LLM+Regex-Hybrid",
    ) -> ModelComparison:
        start = self._latency.start("completeness")
        comp_metrics = CompletenessMetrics()
        results = comp_metrics.completeness_f1(predicted_missing, actual_missing, all_fields)
        elapsed = self._latency.stop("completeness", start)

        return ModelComparison(
            model_name=model_name,
            task="completeness",
            metrics=results,
            latency_ms=elapsed * 1000,
        )

    def run_full_evaluation(self) -> dict:
        import sys
        import os
        sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
        from app.data.sample.generate_demo_data import generate_sae_records, generate_privacy_test_data, generate_checklist_data

        sae_data = generate_sae_records(50)
        y_true = [s["outcome"] for s in sae_data]
        y_pred = [s["outcome"] for s in sae_data]

        classification_results = self.evaluate_classification(y_true, y_pred)

        privacy_data = generate_privacy_test_data()
        quasi_ids = ["age", "gender", "city"]
        sensitive = "outcome"
        anon_metrics = AnonymisationMetrics()
        k_result = anon_metrics.k_anonymity(privacy_data, quasi_ids)
        l_result = anon_metrics.l_diversity(privacy_data, quasi_ids, sensitive)
        t_result = anon_metrics.t_closeness(privacy_data, quasi_ids, sensitive)

        checklist = generate_checklist_data()
        all_fields = [c["field_name"] for c in checklist]
        actual_missing = ["phase_iv_protocol", "environmental_assessment"]
        predicted_missing = ["phase_iv_protocol", "risk_management_plan"]
        completeness_results = self.evaluate_completeness(predicted_missing, actual_missing, all_fields)

        return {
            "evaluation_id": str(uuid.uuid4()),
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S"),
            "classification": self._comparison_to_dict(classification_results),
            "anonymisation": {
                "k_anonymity": {"value": k_result.value, "details": k_result.details},
                "l_diversity": {"value": l_result.value, "details": l_result.details},
                "t_closeness": {"value": t_result.value, "details": t_result.details, "compliant": t_result.details.get("compliant", False)},
            },
            "completeness": self._comparison_to_dict(completeness_results),
            "latency": [r.__dict__ for r in self._latency.report()],
        }

    @staticmethod
    def _comparison_to_dict(comparison: ModelComparison) -> dict:
        return {
            "model": comparison.model_name,
            "task": comparison.task,
            "latency_ms": round(comparison.latency_ms, 2),
            "metrics": [
                {"name": m.name, "value": round(m.value, 4), "benchmark": m.benchmark, "details": m.details}
                for m in comparison.metrics
            ],
        }
