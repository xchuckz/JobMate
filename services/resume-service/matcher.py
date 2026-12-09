import os
import json
import re
from typing import Dict, Any, List, Set
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

# Paths
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SKILLS_JSON_PATH = os.path.join(BASE_DIR, "data", "skills.json")


class SkillTaxonomy:
    def __init__(self, json_path: str = SKILLS_JSON_PATH):
        self.skills_list = []
        self.alias_to_canonical: Dict[str, str] = {}
        self.load(json_path)

    def load(self, json_path: str):
        if not os.path.exists(json_path):
            return
        with open(json_path, "r", encoding="utf-8") as f:
            self.skills_list = json.load(f)

        self.technical_skills: Set[str] = set()

        for item in self.skills_list:
            canonical = item["name"]
            category = item.get("category", "")
            if category != "Behavioral & Leadership":
                self.technical_skills.add(canonical)

            self.alias_to_canonical[canonical.lower()] = canonical
            for alias in item.get("aliases", []):
                self.alias_to_canonical[alias.lower().strip()] = canonical

    def normalize(self, term: str) -> str:
        t_low = term.lower().strip()
        return self.alias_to_canonical.get(t_low, term)

    def extract_from_text(self, text: str) -> List[str]:
        """Extract all known taxonomy skills mentioned in free text."""
        found: Set[str] = set()
        text_lower = " " + text.lower() + " "

        # Word boundary matching for aliases
        for alias, canonical in self.alias_to_canonical.items():
            pattern = r"(?<![a-zA-Z0-9_-])" + re.escape(alias) + r"(?![a-zA-Z0-9_-])"
            if re.search(pattern, text_lower):
                found.add(canonical)

        return sorted(list(found))


taxonomy = SkillTaxonomy()

# Configurable match score weights (FR-RES-7, Section 4.2.1)
WEIGHT_R = 0.50  # Required skills fraction
WEIGHT_P = 0.15  # Preferred skills fraction
WEIGHT_S = 0.25  # Cosine similarity of embeddings
WEIGHT_K = 0.10  # Top 20 JD keywords coverage


def compute_tfidf_keywords(jd_text: str, top_k: int = 20) -> List[str]:
    """Extract top 20 keywords from JD text by TF-IDF (FR-RES-7)."""
    try:
        vectorizer = TfidfVectorizer(stop_words="english", max_features=top_k, ngram_range=(1, 2))
        vectorizer.fit_transform([jd_text])
        feature_names = vectorizer.get_feature_names_out()
        return list(feature_names)
    except Exception:
        # Fallback to simple word frequency
        words = re.findall(r"\b[A-Za-z]{3,}\b", jd_text.lower())
        stop = {
            "and",
            "the",
            "for",
            "with",
            "you",
            "will",
            "our",
            "are",
            "that",
            "this",
            "from",
        }
        clean = [w for w in words if w not in stop]
        return list(dict.fromkeys(clean))[:top_k]


def compute_semantic_similarity(resume_text: str, jd_text: str) -> float:
    """
    Computes cosine similarity of text embeddings (S).
    Uses TF-IDF + Character N-Gram vectorizer as local high-speed embedding representation
    rescaled to 0.0 - 1.0 (calibrated min 0.10, max 0.85).
    """
    try:
        vec = TfidfVectorizer(ngram_range=(1, 3), min_df=1, analyzer="char_wb")
        matrix = vec.fit_transform([resume_text, jd_text])
        sim = float(cosine_similarity(matrix[0:1], matrix[1:2])[0][0])
        # Rescale calibrated 0.15 - 0.75 range to 0 - 1
        calibrated = max(0.0, min(1.0, (sim - 0.15) / (0.75 - 0.15)))
        return round(calibrated, 4)
    except Exception:
        return 0.50


def calculate_match_score(
    resume_skills: List[str],
    resume_text: str,
    required_jd_skills: List[str],
    preferred_jd_skills: List[str],
    jd_text: str,
) -> Dict[str, Any]:
    """
    Formula 4.2.1:
    score = 100 x (0.50 R + 0.15 P + 0.25 S + 0.10 K)
    """
    # Normalize resume skills via taxonomy
    norm_resume_skills = set(taxonomy.normalize(s) for s in resume_skills)
    # Also extract any skills present in the resume text
    in_text_skills = taxonomy.extract_from_text(resume_text)
    all_resume_skills = norm_resume_skills.union(set(in_text_skills))

    # Required skills fraction (R)
    norm_req_skills = [taxonomy.normalize(s) for s in required_jd_skills]
    matched_req = [s for s in norm_req_skills if s in all_resume_skills]
    R = len(matched_req) / len(norm_req_skills) if norm_req_skills else 1.0

    # Missing required skills
    missing_req = [s for s in norm_req_skills if s not in all_resume_skills]

    # Preferred skills fraction (P)
    norm_pref_skills = [taxonomy.normalize(s) for s in preferred_jd_skills]
    matched_pref = [s for s in norm_pref_skills if s in all_resume_skills]
    P = len(matched_pref) / len(norm_pref_skills) if norm_pref_skills else 1.0
    missing_pref = [s for s in norm_pref_skills if s not in all_resume_skills]

    # Cosine similarity (S)
    S = compute_semantic_similarity(resume_text, jd_text)

    # Top 20 keywords coverage (K)
    keywords = compute_tfidf_keywords(jd_text, top_k=20)
    resume_lower = resume_text.lower()
    matched_keywords = [kw for kw in keywords if kw.lower() in resume_lower]
    K = len(matched_keywords) / len(keywords) if keywords else 1.0

    # Composite score
    raw_score = 100.0 * ((WEIGHT_R * R) + (WEIGHT_P * P) + (WEIGHT_S * S) + (WEIGHT_K * K))
    final_score = round(max(0.0, min(100.0, raw_score)), 1)

    # FR-RES-11: Gap report for missing skills with honest guidance
    gap_report = []
    for skill in missing_req:
        gap_report.append(
            {
                "skill": skill,
                "type": "required",
                "action": "Hands-on project / study",
                "guidance": f"Review core documentation for {skill} and implement a concrete project milestone demonstrating usage. Never invent claims on your resume.",
            }
        )
    for skill in missing_pref:
        gap_report.append(
            {
                "skill": skill,
                "type": "preferred",
                "action": "Familiarity building",
                "guidance": f"Explore introductory concepts and practical tutorials for {skill} to discuss in technical interviews.",
            }
        )

    return {
        "score": final_score,
        "label_disclaimer": "Keyword and skills match, not an ATS score",
        "breakdown": {
            "R_required_skills_fraction": round(R, 3),
            "P_preferred_skills_fraction": round(P, 3),
            "S_embedding_similarity": round(S, 3),
            "K_keyword_coverage": round(K, 3),
            "matched_required_count": len(matched_req),
            "total_required_count": len(norm_req_skills),
            "matched_preferred_count": len(matched_pref),
            "total_preferred_count": len(norm_pref_skills),
            "top_keywords_found": matched_keywords,
        },
        "missing_skills": gap_report,
        "matched_skills": list(matched_req + matched_pref),
    }
