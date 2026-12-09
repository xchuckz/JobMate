import os
import json
import random
from typing import Dict, Any, List, Optional
import sys

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
QBANK_PATH = os.path.join(BASE_DIR, "data", "question_bank.json")

sys.path.insert(0, BASE_DIR)
from libs.llm_client import default_llm_client, wrap_user_data, strip_contact_info


class QuestionBank:
    def __init__(self, path: str = QBANK_PATH):
        self.general_questions = []
        self.company_questions = []
        self.company_aliases = {}
        self.role_aliases = {}
        self.load(path)

    def load(self, path: str):
        if not os.path.exists(path):
            return
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
            self.general_questions = data.get("general_questions", [])
            self.company_questions = data.get("company_questions", [])
            self.company_aliases = data.get("company_aliases", {})
            self.role_aliases = data.get("role_aliases", {})

    def normalize_company(self, company: str) -> str:
        if not company:
            return ""
        c_low = company.lower().strip()
        for canonical, aliases in self.company_aliases.items():
            if c_low == canonical.lower() or any(c_low == a.lower() for a in aliases):
                return canonical
        return company.strip()

    def normalize_role(self, role: str) -> str:
        if not role:
            return ""
        r_low = role.lower().strip()
        for canonical, aliases in self.role_aliases.items():
            if r_low == canonical.lower() or any(r_low == a.lower() for a in aliases):
                return canonical
        return role.strip()


qbank = QuestionBank()


async def generate_interview_question(
    mode: str,
    difficulty: str,
    question_idx: int,
    total_questions: int,
    company: Optional[str] = None,
    role: Optional[str] = None,
    resume_data: Optional[Dict[str, Any]] = None,
    jd_text: Optional[str] = None,
    asked_questions: Optional[List[str]] = None,
    extra_company_questions: Optional[List[Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    """
    FR-INT-2, FR-INT-10, FR-CQ-2, FR-CQ-3:
    Question generation with tiered retrieval, provenance badges, mode filtering,
    and resume deep-dive referencing.
    """
    asked_set = set(q.strip().lower() for q in (asked_questions or []))
    norm_comp = qbank.normalize_company(company or "")
    norm_role = qbank.normalize_role(role or "")

    # Mode: Resume Deep-Dive (FR-INT-10: at least 40% of questions reference specific resume item)
    if mode == "resume deep-dive" and resume_data:
        resume_items = []
        for exp in resume_data.get("experience", []):
            title = exp.get("title", "role")
            for b in exp.get("bullets", []):
                resume_items.append((f"{title}: {b[:60]}...", b))
        for proj in resume_data.get("projects", []):
            pname = proj.get("name", "Project")
            resume_items.append((pname, proj.get("description", "")))

        if resume_items and (question_idx % 2 == 1 or question_idx == 1):
            ref_label, ref_content = resume_items[(question_idx - 1) % len(resume_items)]
            clean_ref = strip_contact_info(ref_content)

            prompt = (
                f"You are a Senior Technical Interviewer conducting a resume deep-dive.\n"
                f"Focus on this specific candidate project/experience item:\n"
                f"{wrap_user_data(clean_ref, 'RESUME_ITEM')}\n"
                f"Generate a rigorous technical or behavioral interview question probing architecture decisions, "
                f"tradeoffs, or metrics mentioned in this item. Keep it concise and direct."
            )
            res = await default_llm_client.generate(task="question_generation", prompt=prompt)
            q_text = res.get(
                "text",
                f"Could you elaborate on the architecture and key challenges you faced in: {ref_label}?",
            )
            if q_text.strip().lower() in asked_set:
                q_text = f"In your work on '{ref_label}', what alternative design tradeoffs did you evaluate and why?"
            return {
                "id": f"q-resume-{question_idx}",
                "text": q_text,
                "topic": "resume deep-dive",
                "difficulty": difficulty,
                "source": "llm",
                "resume_item_ref": ref_label,
                "provenance_label": "Resume Deep-Dive (Grounded in your experience)",
            }

    # Tier 1 & 2: Company-specific Question Intelligence (FR-CQ-2)
    # Combines live DB approved/self-reported questions + curated question_bank.json
    if norm_comp:
        combined_cq = []
        seen_texts = set()
        for src in (extra_company_questions or []) + qbank.company_questions:
            txt = src.get("text", "").strip()
            tlow = txt.lower()
            if not txt or tlow in asked_set or tlow in seen_texts:
                continue
            seen_texts.add(tlow)
            combined_cq.append(src)

        role_priority = []
        comp_only = []
        for cq in combined_cq:
            cq_comp = qbank.normalize_company(cq.get("company", ""))
            if cq_comp.lower() != norm_comp.lower():
                continue
            cq_role = qbank.normalize_role(cq.get("role", ""))
            if norm_role and cq_role.lower() == norm_role.lower():
                role_priority.append(cq)
            else:
                comp_only.append(cq)

        company_candidates = sorted(
            role_priority,
            key=lambda x: (x.get("report_count", 1), x.get("year_reported", 2024)),
            reverse=True,
        ) + sorted(
            comp_only,
            key=lambda x: (x.get("report_count", 1), x.get("year_reported", 2024)),
            reverse=True,
        )

        # Filter by interview mode when possible
        if mode == "behavioural":
            mode_matched = [
                c
                for c in company_candidates
                if c.get("topic") == "behavioural" or c.get("round_type") in ("behavioural", "HR", "managerial")
            ]
            if mode_matched:
                company_candidates = mode_matched
        elif mode == "technical":
            mode_matched = [
                c
                for c in company_candidates
                if c.get("topic") != "behavioural" and c.get("round_type") in ("technical", "OA")
            ]
            if mode_matched:
                company_candidates = mode_matched

        if company_candidates:
            matched_diff = [c for c in company_candidates if c.get("difficulty") == difficulty]
            selected = matched_diff[0] if matched_diff else company_candidates[0]
            rc = selected.get("report_count", 1)
            yr = selected.get("year_reported", 2024)
            return {
                "id": str(selected["id"]),
                "text": selected["text"],
                "topic": selected.get("topic", "technical"),
                "difficulty": selected.get("difficulty", difficulty),
                "source": "bank",
                "resume_item_ref": None,
                "provenance_label": selected.get("provenance_label", f"Reported by {rc} candidates ({yr})"),
            }

    # Tier 3: Curated General Question Bank (FR-INT-3: 164 curated questions)
    topic_filter = None
    if mode == "behavioural":
        topic_filter = ["behavioural"]
    elif mode == "technical":
        topic_filter = [
            "DSA concepts",
            "OS",
            "DBMS",
            "networks",
            "Python",
            "system design basics",
            "cloud",
            "security",
        ]

    bank_candidates = []
    for gq in qbank.general_questions:
        if gq["text"].lower().strip() in asked_set:
            continue
        if topic_filter and gq["topic"] not in topic_filter:
            continue
        if gq.get("difficulty") == difficulty:
            bank_candidates.append(gq)

    # If JD-targeted mode has JD text, rank curated questions that overlap JD keywords first
    if jd_text and bank_candidates:
        jd_low = jd_text.lower()
        jd_matched = [
            q
            for q in bank_candidates
            if any(
                tok in q["text"].lower()
                for tok in (
                    "python",
                    "docker",
                    "kubernetes",
                    "sql",
                    "postgres",
                    "redis",
                    "api",
                    "kafka",
                    "security",
                    "cloud",
                )
                if tok in jd_low
            )
        ]
        if jd_matched:
            bank_candidates = jd_matched

    if not bank_candidates and qbank.general_questions:
        bank_candidates = [q for q in qbank.general_questions if q["text"].lower().strip() not in asked_set]

    if bank_candidates:
        chosen = random.choice(bank_candidates[:10])
        return {
            "id": chosen["id"],
            "text": chosen["text"],
            "topic": chosen["topic"],
            "difficulty": chosen["difficulty"],
            "source": "bank",
            "resume_item_ref": None,
            "provenance_label": "Curated Question Bank",
        }

    # Tier 4: LLM Predicted from JD & Stack (FR-CQ-2 Tier 5)
    prompt = (
        f"Generate a {difficulty} {mode} interview question for a {role or 'Software Engineer'} position "
        f"at {company or 'a top tech company'}.\n"
        f"Context from Job Description:\n{wrap_user_data(jd_text or 'Modern distributed cloud applications', 'JD')}\n"
        "Return a single realistic interview question."
    )
    llm_res = await default_llm_client.generate(task="question_generation", prompt=prompt)
    return {
        "id": f"q-llm-{question_idx}",
        "text": llm_res.get(
            "text",
            "Explain how you troubleshoot high latency in distributed backend services.",
        ),
        "topic": llm_res.get("topic", "system design basics"),
        "difficulty": difficulty,
        "source": "llm",
        "resume_item_ref": None,
        "provenance_label": "Predicted from the job description",
    }
