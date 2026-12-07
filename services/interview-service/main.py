import asyncio
import json
import uuid
import sys
import os
from fastapi import FastAPI, HTTPException, status, Response, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any

try:
    from .generator import generate_interview_question, qbank
    from .scorer import score_candidate_answer
    from .summary import compute_session_summary
except ImportError:
    from generator import generate_interview_question, qbank
    from scorer import score_candidate_answer
    from summary import compute_session_summary

app = FastAPI(
    title="Interview Service",
    description="Mock interview session state, question generation, answer scoring, and SSE streaming",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# In-memory session store (shared or fallback)
_active_sessions: Dict[str, Dict[str, Any]] = {}

class StartSessionPayload(BaseModel):
    user_id: str
    company: Optional[str] = None
    role: Optional[str] = None
    mode: str = "mixed"  # behavioural, technical, resume deep-dive, JD-targeted, mixed
    difficulty: str = "medium"  # easy, medium, hard
    question_count: int = Field(default=5, ge=3, le=10)
    resume_data: Optional[Dict[str, Any]] = None
    jd_text: Optional[str] = None

class SubmitAnswerPayload(BaseModel):
    answer: str = Field(max_length=3000)

@app.get("/healthz")
def healthz():
    return {"status": "ok", "service": "interview-service"}

@app.post("/sessions", status_code=status.HTTP_201_CREATED)
async def start_session(payload: StartSessionPayload):
    """
    FR-INT-1, FR-INT-2:
    Start a practice interview session and generate the first question.
    """
    session_id = str(uuid.uuid4())
    first_q = await generate_interview_question(
        mode=payload.mode,
        difficulty=payload.difficulty,
        question_idx=1,
        total_questions=payload.question_count,
        company=payload.company,
        role=payload.role,
        resume_data=payload.resume_data,
        jd_text=payload.jd_text,
        asked_questions=[]
    )

    first_turn = {
        "turn_id": str(uuid.uuid4()),
        "idx": 1,
        "question": first_q["text"],
        "question_meta": first_q,
        "answer": None,
        "score": None,
        "feedback": None,
        "is_followup": False
    }

    session_record = {
        "id": session_id,
        "user_id": payload.user_id,
        "company": payload.company,
        "role": payload.role,
        "mode": payload.mode,
        "difficulty": payload.difficulty,
        "question_count": payload.question_count,
        "resume_data": payload.resume_data,
        "jd_text": payload.jd_text,
        "status": "in_progress",
        "current_idx": 1,
        "turns": [first_turn],
        "summary": None,
        "overall_score": None
    }

    _active_sessions[session_id] = session_record

    return {
        "session_id": session_id,
        "mode": payload.mode,
        "difficulty": payload.difficulty,
        "total_questions": payload.question_count,
        "current_turn": first_turn
    }

@app.get("/sessions/{session_id}")
def get_session(session_id: str):
    """FR-INT-8: Retrieve session state and full transcripts."""
    session = _active_sessions.get(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Interview session not found")
    return session

@app.post("/sessions/{session_id}/answer")
async def answer_question(session_id: str, payload: SubmitAnswerPayload):
    """
    FR-INT-4, FR-INT-5, FR-INT-6:
    Submit answer (up to 3000 chars), score it 0-5, and return feedback + follow-up or next question.
    """
    session = _active_sessions.get(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Interview session not found")

    if session["status"] != "in_progress":
        raise HTTPException(status_code=400, detail="This session has already ended.")

    current_idx = session["current_idx"]
    current_turn = None
    for t in session["turns"]:
        if t["idx"] == current_idx and t["answer"] is None:
            current_turn = t
            break

    if not current_turn:
        current_turn = session["turns"][-1]

    # Evaluate answer
    score_result = await score_candidate_answer(
        question_text=current_turn["question"],
        answer_text=payload.answer,
        mode=session["mode"],
        difficulty=session["difficulty"],
        has_prior_followup=current_turn.get("is_followup", False)
    )

    current_turn["answer"] = payload.answer
    current_turn["score"] = score_result["scores"]
    current_turn["feedback"] = {
        "strengths": score_result["strengths"],
        "improvements": score_result["improvements"],
        "model_answer_outline": score_result["model_answer_outline"],
        "model_answer_disclaimer": score_result["model_answer_disclaimer"]
    }

    followup = score_result.get("followup_question")
    next_turn = None

    # FR-INT-6: If follow-up triggered, create a follow-up turn
    if followup and not current_turn.get("is_followup", False):
        session["current_idx"] += 1
        next_turn = {
            "turn_id": str(uuid.uuid4()),
            "idx": session["current_idx"],
            "question": followup,
            "question_meta": {
                "id": f"q-fu-{session['current_idx']}",
                "topic": current_turn["question_meta"].get("topic", "follow-up"),
                "difficulty": session["difficulty"],
                "source": "llm",
                "provenance_label": "Interviewer Follow-Up (Deeper Inquiry)"
            },
            "answer": None,
            "score": None,
            "feedback": None,
            "is_followup": True
        }
        session["turns"].append(next_turn)
    else:
        # Check if more questions remain
        answered_count = len([t for t in session["turns"] if not t.get("is_followup")])
        if answered_count < session["question_count"]:
            session["current_idx"] += 1
            asked = [t["question"] for t in session["turns"]]
            next_q = await generate_interview_question(
                mode=session["mode"],
                difficulty=session["difficulty"],
                question_idx=session["current_idx"],
                total_questions=session["question_count"],
                company=session["company"],
                role=session["role"],
                resume_data=session["resume_data"],
                jd_text=session["jd_text"],
                asked_questions=asked
            )
            next_turn = {
                "turn_id": str(uuid.uuid4()),
                "idx": session["current_idx"],
                "question": next_q["text"],
                "question_meta": next_q,
                "answer": None,
                "score": None,
                "feedback": None,
                "is_followup": False
            }
            session["turns"].append(next_turn)

    return {
        "evaluated_turn": current_turn,
        "is_followup": bool(followup),
        "next_turn": next_turn,
        "session_completed": (next_turn is None)
    }

@app.post("/sessions/{session_id}/finish")
def finish_session(session_id: str):
    """
    FR-INT-7: Complete interview session and generate final summary:
    overall score, per-dimension averages, top 3 strengths, top 3 gaps, recommended practice topics.
    """
    session = _active_sessions.get(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Interview session not found")

    summary = compute_session_summary(session["turns"])
    session["status"] = "completed"
    session["summary"] = summary
    session["overall_score"] = summary["overall_score"]

    return {
        "session_id": session_id,
        "status": "completed",
        "overall_score": summary["overall_score"],
        "summary": summary
    }

@app.get("/sessions/{session_id}/stream")
async def stream_session_question(session_id: str, turn_idx: Optional[int] = None):
    """
    FR-INT-9: Stream interviewer output to the UI with Server-Sent Events (SSE).
    """
    session = _active_sessions.get(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Interview session not found")

    target_turn = None
    if turn_idx:
        for t in session["turns"]:
            if t["idx"] == turn_idx:
                target_turn = t
                break
    if not target_turn:
        target_turn = session["turns"][-1]

    text_to_stream = target_turn["question"]

    async def event_generator():
        words = text_to_stream.split(" ")
        for i, word in enumerate(words):
            chunk = word + (" " if i < len(words) - 1 else "")
            payload = json.dumps({"chunk": chunk, "done": (i == len(words) - 1)})
            yield f"data: {payload}\n\n"
            await asyncio.sleep(0.04)  # Natural typing latency

    return StreamingResponse(event_generator(), media_type="text/event-stream")
