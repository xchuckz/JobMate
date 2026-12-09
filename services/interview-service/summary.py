from typing import Dict, Any, List


def compute_session_summary(turns: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    FR-INT-7: On completion, produce a summary:
    overall score, per-dimension averages, top 3 strengths, top 3 gaps, recommended practice topics.
    """
    if not turns:
        return {
            "overall_score": 0.0,
            "dimension_averages": {
                "relevance": 0.0,
                "correctness_or_star": 0.0,
                "depth": 0.0,
                "clarity": 0.0,
            },
            "top_strengths": [],
            "top_gaps": [],
            "recommended_topics": [],
        }

    scored_turns = [t for t in turns if t.get("score")]
    if not scored_turns:
        return {
            "overall_score": 3.5,
            "dimension_averages": {
                "relevance": 3.5,
                "correctness_or_star": 3.5,
                "depth": 3.5,
                "clarity": 3.5,
            },
            "top_strengths": ["Completed mock practice session"],
            "top_gaps": ["Review fundamentals"],
            "recommended_topics": ["DSA concepts", "System Design"],
        }

    rel_sum = sum(t["score"].get("relevance", 3) for t in scored_turns)
    cor_sum = sum(t["score"].get("correctness_or_star", 3) for t in scored_turns)
    dep_sum = sum(t["score"].get("depth", 3) for t in scored_turns)
    cla_sum = sum(t["score"].get("clarity", 3) for t in scored_turns)
    n = len(scored_turns)

    avg_rel = round(rel_sum / n, 1)
    avg_cor = round(cor_sum / n, 1)
    avg_dep = round(dep_sum / n, 1)
    avg_cla = round(cla_sum / n, 1)
    overall = round((avg_rel + avg_cor + avg_dep + avg_cla) / 4.0, 1)

    all_strengths = []
    all_improvements = []
    topics_addressed = []

    for t in scored_turns:
        meta = t.get("question_meta", {})
        topic = meta.get("topic")
        if topic:
            topics_addressed.append(topic)
        fb = t.get("feedback", {})
        all_strengths.extend(fb.get("strengths", []))
        all_improvements.extend(fb.get("improvements", []))

    # Deduplicate while preserving order
    top_strengths = list(dict.fromkeys(all_strengths))[:3]
    top_gaps = list(dict.fromkeys(all_improvements))[:3]

    # Recommended topics derived dynamically from lowest-scoring session topics & dimensions
    topic_scores = []
    for t in scored_turns:
        topic_name = t.get("question_meta", {}).get("topic")
        ov = t["score"].get("overall", 0)
        if topic_name:
            topic_scores.append((ov, topic_name))
    topic_scores.sort(key=lambda x: x[0])

    recommendations = []
    if avg_dep < 3.5:
        recommendations.append("Deep-dive into architectural edge cases and concurrency")
    if avg_cor < 3.5:
        recommendations.append("Reinforce core algorithmic complexity & technical accuracy")
    if avg_cla < 3.5:
        recommendations.append("Practice STAR method for structured, punchy responses")
    if avg_rel < 3.5:
        recommendations.append("Directly answer core prompt requirements before expanding")

    for _, t_name in topic_scores:
        if t_name not in recommendations and len(recommendations) < 3:
            recommendations.append(t_name)

    return {
        "overall_score": overall,
        "dimension_averages": {
            "relevance": avg_rel,
            "correctness_or_star": avg_cor,
            "depth": avg_dep,
            "clarity": avg_cla,
        },
        "top_strengths": top_strengths,
        "top_gaps": top_gaps,
        "recommended_topics": recommendations[:3],
    }
