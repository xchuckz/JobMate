import os
import sys
from typing import Dict, Any

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, BASE_DIR)
from libs.llm_client import default_llm_client, wrap_user_data


async def score_candidate_answer(
    question_text: str,
    answer_text: str,
    mode: str = "mixed",
    difficulty: str = "medium",
    has_prior_followup: bool = False,
) -> Dict[str, Any]:
    """
    FR-INT-5: Score each answer 0-5 on:
    relevance, correctness (technical) or STAR structure (behavioural), depth, and clarity.
    Return strengths, improvements, a model-answer outline and an optional follow-up question.
    FR-INT-6: Allow at most one follow-up per question, triggered when overall score <= 2 or answer is vague.
    FR-CQ-11: Model answer outlines labelled 'AI-generated guidance, never an official answer'.
    """
    clean_ans = answer_text.strip()
    char_len = len(clean_ans)

    prompt = (
        f"You are an expert technical interviewer evaluating a candidate's response.\n"
        f"Question:\n{wrap_user_data(question_text, 'QUESTION')}\n"
        f"Candidate Answer:\n{wrap_user_data(clean_ans, 'ANSWER')}\n"
        f"Mode: {mode}, Difficulty: {difficulty}\n\n"
        "Evaluate strictly on a scale of 0 to 5 integers for:\n"
        "1. relevance (0-5)\n"
        "2. correctness_or_star (0-5, technical correctness or STAR structure)\n"
        "3. depth (0-5, technical rigor and nuance)\n"
        "4. clarity (0-5, structure and conciseness)\n\n"
        "Also provide:\n"
        "- strengths (list of 2-3 specific bullet points)\n"
        "- improvements (list of 2-3 actionable tips)\n"
        "- model_answer_outline (a concise summary of what a top candidate response includes)\n"
        "- followup_question (provide a probing follow-up question ONLY if the score is low or vague, else null)"
    )

    res = await default_llm_client.generate(task="answer_scoring", prompt=prompt)

    relevance = int(res.get("relevance", 4))
    correctness_or_star = int(res.get("correctness_or_star", 4))
    depth = int(res.get("depth", 3))
    clarity = int(res.get("clarity", 4))

    # Clamp 0-5
    relevance = max(0, min(5, relevance))
    correctness_or_star = max(0, min(5, correctness_or_star))
    depth = max(0, min(5, depth))
    clarity = max(0, min(5, clarity))

    overall = round((relevance + correctness_or_star + depth + clarity) / 4.0, 1)

    # FR-INT-6: At most ONE follow-up per question
    followup = None
    if not has_prior_followup:
        if overall <= 2.5 or char_len < 100:
            followup = (
                res.get("followup_question")
                or "Could you elaborate on the technical tradeoffs or give a specific concrete example from your experience?"
            )

    return {
        "scores": {
            "relevance": relevance,
            "correctness_or_star": correctness_or_star,
            "depth": depth,
            "clarity": clarity,
            "overall": overall,
        },
        "strengths": res.get("strengths", ["Addressed the core concept"]),
        "improvements": res.get("improvements", ["Provide more quantitative detail"]),
        "model_answer_outline": res.get(
            "model_answer_outline",
            "A strong response outlines the mechanism and real-world considerations.",
        ),
        "model_answer_disclaimer": "AI-generated guidance, never an official answer",
        "followup_question": followup,
        "is_followup_triggered": bool(followup),
    }
