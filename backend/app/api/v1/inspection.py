import uuid

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth import AuthContext, get_current_user, require_permission
from app.db.session import get_db_session
from app.services.inspection import InspectionReportGenerator, InspectionType

router = APIRouter(prefix="/inspection", tags=["Inspection"])


@router.post("/generate-report")
async def generate_inspection_report(
    raw_text: str = Form(None),
    file: UploadFile = File(None),
    inspection_type: str = Form("manufacturing"),
    site_name: str = Form("Unknown"),
    site_address: str = Form("Unknown"),
    inspector_name: str = Form("Unknown"),
    inspection_date: str = Form("Unknown"),
    auth: AuthContext = Depends(require_permission("documents:submit")),
):
    generator = InspectionReportGenerator()

    try:
        insp_type = InspectionType(inspection_type)
    except ValueError:
        raise HTTPException(status_code=400, detail=f"Invalid inspection type. Use: {[t.value for t in InspectionType]}")

    if file:
        import tempfile, os
        suffix = os.path.splitext(file.filename or ".png")[1]
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
            content = await file.read()
            tmp.write(content)
            tmp_path = tmp.name
        try:
            text = generator.extract_text_auto(tmp_path)
        finally:
            os.unlink(tmp_path)
    elif raw_text:
        text = raw_text
    else:
        raise HTTPException(status_code=400, detail="Provide either raw_text or file")

    metadata = {
        "site_name": site_name,
        "site_address": site_address,
        "inspector_name": inspector_name,
        "inspection_date": inspection_date,
    }

    report = generator.generate_report(text, insp_type, metadata)

    return {
        "id": str(report.id),
        "inspection_type": report.inspection_type.value,
        "site_name": report.site_name,
        "inspector_name": report.inspector_name,
        "inspection_date": report.inspection_date,
        "overall_compliance": report.overall_compliance,
        "observations": [
            {
                "category": o.category,
                "observation_text": o.observation_text,
                "severity": o.severity,
                "clause_reference": o.clause_reference,
                "corrective_action": o.corrective_action,
            }
            for o in report.observations
        ],
        "summary": report.summary,
    }
