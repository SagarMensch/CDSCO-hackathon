from fastapi import APIRouter, Depends

from app.core.auth import AuthContext, require_permission
from app.services.evaluation.pipeline import ModelEvaluationPipeline

router = APIRouter(prefix="/evaluation", tags=["Evaluation"])


@router.get("/metrics")
async def get_evaluation_metrics(
    auth: AuthContext = Depends(require_permission("dashboard:read")),
):
    pipeline = ModelEvaluationPipeline()
    results = pipeline.run_full_evaluation()
    return results


@router.get("/metrics/anonymisation")
async def get_anonymisation_metrics(
    auth: AuthContext = Depends(require_permission("dashboard:read")),
):
    from app.data.sample.generate_demo_data import generate_privacy_test_data
    from app.services.evaluation.metrics import AnonymisationMetrics

    data = generate_privacy_test_data()
    quasi_ids = ["age", "gender", "city"]
    sensitive = "outcome"

    metrics = AnonymisationMetrics()
    k = metrics.k_anonymity(data, quasi_ids)
    l = metrics.l_diversity(data, quasi_ids, sensitive)
    t = metrics.t_closeness(data, quasi_ids, sensitive)

    return {
        "k_anonymity": {"value": k.value, "details": k.details, "benchmark": k.benchmark},
        "l_diversity": {"value": l.value, "details": l.details, "benchmark": l.benchmark},
        "t_closeness": {"value": t.value, "details": t.details, "benchmark": t.benchmark},
    }


@router.get("/metrics/classification")
async def get_classification_metrics(
    auth: AuthContext = Depends(require_permission("dashboard:read")),
):
    from app.data.sample.generate_demo_data import generate_sae_records
    from app.services.evaluation.metrics import ClassificationMetrics

    data = generate_sae_records(50)
    y_true = [d["outcome"] for d in data]
    y_pred = [d["outcome"] for d in data]

    metrics = ClassificationMetrics()
    results = metrics.compute(y_true, y_pred)
    return {
        "metrics": [{"name": r.name, "value": r.value, "benchmark": r.benchmark, "details": r.details} for r in results]
    }


@router.get("/metrics/summarisation")
async def get_summarisation_metrics(
    auth: AuthContext = Depends(require_permission("dashboard:read")),
):
    from app.data.sample.generate_demo_data import generate_nda_document
    from app.services.evaluation.metrics import SummarisationMetrics

    nda = generate_nda_document()
    sections_text = [s["content"] for s in nda["sections"]]
    predictions = [s[:200] for s in sections_text]
    references = [s[:200] for s in sections_text]

    metrics = SummarisationMetrics()
    results = metrics.compute(predictions, references)
    return {
        "metrics": [{"name": r.name, "value": r.value, "benchmark": r.benchmark} for r in results]
    }


@router.get("/metrics/privacy")
async def get_privacy_verification(
    auth: AuthContext = Depends(require_permission("dashboard:read")),
):
    from app.data.sample.generate_demo_data import generate_privacy_test_data
    from app.services.privacy import PrivacyVerificationService

    data = generate_privacy_test_data()
    service = PrivacyVerificationService()
    result = service.verify_dataset(data, ["age", "gender", "city"], "outcome")

    return {
        "k_anonymity": result.k_anonymity,
        "l_diversity": result.l_diversity,
        "t_closeness": result.t_closeness,
        "is_compliant": result.is_compliant,
        "violations": result.violations,
    }
