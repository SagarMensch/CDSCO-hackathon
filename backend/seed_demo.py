import asyncio
import sys
import os
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.chdir(os.path.dirname(os.path.abspath(__file__)))


async def seed():
    from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
    from sqlalchemy import text
    from app.models.models import Sponsor, User, Document, SeriousAdverseEvent, ChecklistTemplate
    from app.core.security import hash_password
    from app.data.sample.generate_demo_data import generate_sae_records, generate_checklist_data

    engine = create_async_engine("postgresql+asyncpg://regintel:AIKosh%402026@127.0.0.1:5432/cdsco_regintel")
    Session = async_sessionmaker(engine, expire_on_commit=False)

    async with Session() as session:
        result = await session.execute(text("SELECT id FROM sponsors WHERE code='BIOVISTA'"))
        row = result.fetchone()
        if row is None:
            sponsor = Sponsor(name="BioVista Therapeutics", code="BIOVISTA")
            session.add(sponsor)
            await session.flush()
            sponsor_id = sponsor.id
        else:
            sponsor_id = row[0]

        result = await session.execute(text("SELECT id FROM users WHERE username='officer1'"))
        if result.fetchone() is None:
            session.add(User(
                username="officer1", email="officer@cdsco.gov.in",
                full_name="Dr. Rajesh Kumar", hashed_password=hash_password("AIKosh@2026"),
                role="CDSCO_OFFICER", is_active=True,
            ))

        result = await session.execute(text("SELECT id FROM users WHERE username='sponsor1'"))
        if result.fetchone() is None:
            session.add(User(
                username="sponsor1", email="reg@biovista.com",
                full_name="Dr. Kavita Nair", hashed_password=hash_password("AIKosh@2026"),
                role="SPONSOR", sponsor_id=sponsor_id, is_active=True,
            ))

        result = await session.execute(text("SELECT COUNT(*) FROM documents"))
        if result.scalar() == 0:
            drugs = ["Molnupiravir-400", "Baricitinib-2mg", "Remdesivir-200", "Favipiravir-400", "Tocilizumab-400mg"]
            configs = [
                ("NDA-2024-1143", "NDA", 0.94, "READY"),
                ("CTA-2024-0256", "CTA", 0.87, "READY"),
                ("SAE-2024-0891", "SAE", None, "PROCESSING"),
                ("PSUR-2024-0012", "PSUR", 0.65, "FLAGGED"),
                ("NDA-2024-1156", "NDA", 0.91, "READY"),
                ("NDA-2024-1189", "AMENDMENT", 0.78, "REVIEWED"),
            ]
            for i, (sub_id, dtype, score, status) in enumerate(configs):
                session.add(Document(
                    submission_id=sub_id, doc_type=dtype,
                    drug_name=drugs[i % len(drugs)], sponsor_id=sponsor_id,
                    status=status, completeness_score=score,
                    pii_cleared=(status != "PROCESSING"), version_no=1,
                ))

        result = await session.execute(text("SELECT COUNT(*) FROM serious_adverse_events"))
        if result.scalar() == 0:
            for s in generate_sae_records(25):
                onset = str(s.get("onset_date", "2024-06-15"))
                report = str(s.get("report_date", "2024-06-20"))
                session.add(SeriousAdverseEvent(
                    drug_name=s["drug_name"], atc_code=s.get("atc_code"),
                    meddra_soc=s.get("meddra_soc"), meddra_pt=s.get("meddra_pt"),
                    outcome=s.get("outcome"), causality=s.get("causality"),
                    onset_date=date.fromisoformat(onset),
                    report_date=date.fromisoformat(report),
                    reporter_type=s.get("reporter_type"),
                    severity_label=s.get("severity_label"),
                    severity_confidence=s.get("severity_confidence"),
                    signal_detected=(s.get("severity_label") == "DEATH"),
                    requires_review=s.get("severity_label") in ("DEATH", "LIFE_THREATENING"),
                    prr_score=3.2 if s.get("severity_label") == "DEATH" else None,
                ))

        result = await session.execute(text("SELECT COUNT(*) FROM checklist_templates"))
        if result.scalar() == 0:
            for item in generate_checklist_data():
                session.add(ChecklistTemplate(**item))

        await session.commit()
        print("Database seeded successfully!")

    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(seed())
