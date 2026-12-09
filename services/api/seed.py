import json
import os
from sqlalchemy.orm import Session
from .database import SessionLocal, Base, engine
from .models import Company, Role, CompanyQuestion, User
from .security import hash_password

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
QBANK_PATH = os.path.join(BASE_DIR, "data", "question_bank.json")


def seed_database(db: Session = None):
    should_close = False
    if db is None:
        db = SessionLocal()
        should_close = True

    try:
        # 1. Create tables
        Base.metadata.create_all(bind=engine)

        # 2. Seed optional demo/operator accounts ONLY when explicitly configured via env vars
        op_email = os.getenv("OPERATOR_EMAIL", "").strip().lower()
        op_pass = os.getenv("OPERATOR_PASSWORD", "")
        if op_email and op_pass:
            operator = db.query(User).filter(User.email == op_email).first()
            if not operator:
                operator = User(
                    email=op_email,
                    password_hash=hash_password(op_pass),
                    is_operator=True,
                    profile={"title": "Platform Operator & Moderator"},
                )
                db.add(operator)

        cand_email = os.getenv("DEMO_CANDIDATE_EMAIL", "").strip().lower()
        cand_pass = os.getenv("DEMO_CANDIDATE_PASSWORD", "")
        if cand_email and cand_pass:
            candidate = db.query(User).filter(User.email == cand_email).first()
            if not candidate:
                candidate = User(
                    email=cand_email,
                    password_hash=hash_password(cand_pass),
                    is_operator=False,
                    profile={
                        "target_roles": ["Software Engineer", "Backend Developer"],
                        "experience_level": "Mid-Level",
                    },
                )
                db.add(candidate)

        # 3. Seed Companies, Roles & Questions from data/question_bank.json
        if os.path.exists(QBANK_PATH):
            with open(QBANK_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)

            # Companies & Aliases (FR-CQ-4)
            for comp_name, aliases in data.get("company_aliases", {}).items():
                existing_c = db.query(Company).filter(Company.name == comp_name).first()
                if not existing_c:
                    c_record = Company(name=comp_name, aliases=aliases, sector="Technology")
                    db.add(c_record)

            # Roles & Aliases (FR-CQ-4)
            for role_name, aliases in data.get("role_aliases", {}).items():
                existing_r = db.query(Role).filter(Role.canonical_title == role_name).first()
                if not existing_r:
                    r_record = Role(canonical_title=role_name, aliases=aliases, level="Mid-Level")
                    db.add(r_record)

            # Company Questions (FR-CQ-13: at least 100 questions across 10 company/role pairs)
            cq_count = db.query(CompanyQuestion).count()
            if cq_count < 50:
                for cq in data.get("company_questions", []):
                    existing_cq = db.query(CompanyQuestion).filter(CompanyQuestion.text == cq["text"]).first()
                    if not existing_cq:
                        item = CompanyQuestion(
                            company_name=cq["company"],
                            role_name=cq["role"],
                            round_type=cq.get("round_type", "technical"),
                            topic=cq.get("topic", "technical"),
                            difficulty=cq.get("difficulty", "medium"),
                            text=cq["text"],
                            source_type=cq.get("source_type", "curated_public"),
                            source_url=cq.get("source_url", ""),
                            year_reported=cq.get("year_reported", 2024),
                            report_count=cq.get("report_count", 1),
                            status="approved",
                        )
                        db.add(item)

        db.commit()
        print("Database initialized and seeded successfully.")
    except Exception as e:
        db.rollback()
        print(f"Error during database seed: {e}")
    finally:
        if should_close:
            db.close()


if __name__ == "__main__":
    seed_database()
