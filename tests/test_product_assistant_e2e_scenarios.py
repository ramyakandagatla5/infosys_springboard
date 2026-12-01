import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.main import app
from app.models import ChatMessage, ChatSession, User
from app.database import get_db

client = TestClient(app)

def test_all_13_product_assistant_scenarios(db_session: Session):
    """
    Exhaustive E2E Test Suite for all 13 specified Product Assistant Chatbot scenarios:
    1. User logs in.
    2. User opens the Product Assistant Chatbot (inspects knowledge info / sessions).
    3. User asks about the AI Career Companion product.
    4. Chatbot retrieves relevant product information (context_used is True).
    5. Chatbot provides a grounded answer (answers based on documentation).
    6. User asks a follow-up question using pronouns.
    7. Chatbot remembers previous conversation (dialogue memory works).
    8. User creates a new session.
    9. User returns to an older session.
    10. Conversations persist in PostgreSQL database records.
    11. Different users have separate conversations (strict session & user isolation).
    12. Missing / out-of-scope product information is handled correctly without hallucinations.
    13. Invalid requests and error handling are handled properly.
    """

    # -------------------------------------------------------------
    # SCENARIO 1: User 1 registers and logs in
    # -------------------------------------------------------------
    user1_email = "alex.intern@techuniversity.edu"
    reg1 = client.post("/api/auth/register", json={
        "full_name": "Alex Mercer",
        "email": user1_email,
        "password": "SecurePassword123!"
    })
    assert reg1.status_code in [201, 400]

    login1 = client.post("/api/auth/login", json={
        "email": user1_email,
        "password": "SecurePassword123!"
    })
    assert login1.status_code == 200
    token1 = login1.json()["access_token"]
    headers1 = {"Authorization": f"Bearer {token1}"}

    # -------------------------------------------------------------
    # SCENARIO 2: User opens Product Assistant Chatbot
    # Inspects knowledge base metadata and loads session list
    # -------------------------------------------------------------
    info_res = client.get("/api/chat/knowledge/info", headers=headers1)
    assert info_res.status_code == 200
    info_data = info_res.json()
    assert info_data["status"] == "ready"
    assert info_data["chunk_count"] > 0
    assert len(info_data["sample_sections"]) > 0

    sessions_res = client.get("/api/chat/sessions", headers=headers1)
    assert sessions_res.status_code == 200
    initial_session_count = len(sessions_res.json())

    # -------------------------------------------------------------
    # SCENARIO 3 & 4 & 5: Ask about AI Career Companion product,
    # retrieve relevant knowledge, and provide grounded answer
    # -------------------------------------------------------------
    q1 = "What is the AI Career Companion Agent and what problems does it solve?"
    chat_res1 = client.post("/api/chat/", json={"message": q1}, headers=headers1)
    assert chat_res1.status_code == 200
    res1_data = chat_res1.json()

    session1_id = res1_data["session_id"]
    assert session1_id is not None
    assert res1_data["context_used"] is True, "Scenario 4: Must use retrieved context"
    assert len(res1_data["assistant_response"]) > 20
    assert any(term in res1_data["assistant_response"].lower() for term in ["career", "companion", "internship", "platform", "student"])

    # -------------------------------------------------------------
    # SCENARIO 6 & 7: User asks follow-up question,
    # Chatbot remembers previous conversation context
    # -------------------------------------------------------------
    q2 = "What are the main technologies used in its architecture?"
    chat_res2 = client.post("/api/chat/", json={
        "session_id": session1_id,
        "message": q2
    }, headers=headers1)
    assert chat_res2.status_code == 200
    res2_data = chat_res2.json()
    assert res2_data["session_id"] == session1_id
    assert res2_data["context_used"] is True
    ans2 = res2_data["assistant_response"].lower()
    assert any(tech in ans2 for tech in ["fastapi", "postgresql", "react", "chromadb", "python", "groq", "transformers"])

    # Follow-up using pronoun 'them' referencing technologies
    q3 = "Why did we choose them instead of alternatives?"
    chat_res3 = client.post("/api/chat/", json={
        "session_id": session1_id,
        "message": q3
    }, headers=headers1)
    assert chat_res3.status_code == 200
    res3_data = chat_res3.json()
    ans3 = res3_data["assistant_response"].lower()
    assert any(term in ans3 for term in ["fastapi", "postgresql", "chromadb", "speed", "performance", "acid", "technology", "selection"])

    # -------------------------------------------------------------
    # SCENARIO 8: User creates a new session explicitly
    # -------------------------------------------------------------
    create_sess_res = client.post("/api/chat/sessions", json={
        "title": "Interview Prep Discussion"
    }, headers=headers1)
    assert create_sess_res.status_code == 201
    session2_id = create_sess_res.json()["id"]
    assert session2_id != session1_id

    # Send message in new session
    q4 = "How are mock interviews scored and evaluated?"
    chat_res4 = client.post("/api/chat/", json={
        "session_id": session2_id,
        "message": q4
    }, headers=headers1)
    assert chat_res4.status_code == 200
    res4_data = chat_res4.json()
    assert res4_data["session_id"] == session2_id
    ans4 = res4_data["assistant_response"].lower()
    assert any(term in ans4 for term in ["interview", "score", "0 to 10", "10", "feedback", "technical"])

    # -------------------------------------------------------------
    # SCENARIO 9: User returns to older session and retrieves history
    # -------------------------------------------------------------
    hist1_res = client.get(f"/api/chat/history/{session1_id}", headers=headers1)
    assert hist1_res.status_code == 200
    hist1_data = hist1_res.json()
    assert hist1_data["session_id"] == session1_id
    assert len(hist1_data["messages"]) >= 6 # 3 user + 3 assistant
    assert hist1_data["messages"][0]["content"] == q1

    # -------------------------------------------------------------
    # SCENARIO 10: Verify persistence in PostgreSQL database records
    # -------------------------------------------------------------
    db_session_record = db_session.query(ChatSession).filter(ChatSession.id == session1_id).first()
    assert db_session_record is not None
    assert db_session_record.user_id is not None

    db_messages = (
        db_session.query(ChatMessage)
        .filter(ChatMessage.session_id == session1_id)
        .order_by(ChatMessage.created_at.asc())
        .all()
    )
    assert len(db_messages) >= 6
    user_msgs = [m for m in db_messages if m.role == "user"]
    asst_msgs = [m for m in db_messages if m.role == "assistant"]
    assert len(user_msgs) >= 3
    assert len(asst_msgs) >= 3
    # Check that context citations were saved in database
    assert asst_msgs[0].context_docs is not None
    assert len(asst_msgs[0].context_docs) > 0

    # -------------------------------------------------------------
    # SCENARIO 11: Different users have separate conversations (Isolation)
    # -------------------------------------------------------------
    user2_email = "samantha.dev@stanford.edu"
    client.post("/api/auth/register", json={
        "full_name": "Samantha Chen",
        "email": user2_email,
        "password": "Password456!"
    })
    login2 = client.post("/api/auth/login", json={
        "email": user2_email,
        "password": "Password456!"
    })
    token2 = login2.json()["access_token"]
    headers2 = {"Authorization": f"Bearer {token2}"}

    # User 2 list sessions -> User 1's session1_id MUST NOT appear
    u2_sessions = client.get("/api/chat/sessions", headers=headers2).json()
    u2_session_ids = [s["id"] for s in u2_sessions]
    assert session1_id not in u2_session_ids
    assert session2_id not in u2_session_ids

    # User 2 trying to read User 1's session must return 404
    leak_attempt = client.get(f"/api/chat/history/{session1_id}", headers=headers2)
    assert leak_attempt.status_code == 404

    # User 2 trying to delete User 1's session must return 404
    delete_leak_attempt = client.delete(f"/api/chat/history/{session1_id}", headers=headers2)
    assert delete_leak_attempt.status_code == 404

    # -------------------------------------------------------------
    # SCENARIO 12: Missing product information is handled correctly
    # -------------------------------------------------------------
    out_of_scope_query = "Can you purchase 5 flight tickets to Tokyo for next Monday?"
    oos_res = client.post("/api/chat/", json={"message": out_of_scope_query}, headers=headers1)
    assert oos_res.status_code == 200
    oos_ans = oos_res.json()["assistant_response"].lower()
    assert any(phrase in oos_ans for phrase in [
        "not currently available",
        "not part of",
        "knowledge base",
        "welcome to the ai career companion",
        "cannot assist with",
        "does not support",
        "unrelated"
    ])

    # -------------------------------------------------------------
    # SCENARIO 13: Invalid requests and error handling
    # -------------------------------------------------------------
    # Empty message validation
    bad_req1 = client.post("/api/chat/", json={"message": ""}, headers=headers1)
    assert bad_req1.status_code == 422

    # Non-existent session ID
    bad_req2 = client.post("/api/chat/", json={"message": "Hello", "session_id": 99999999}, headers=headers1)
    assert bad_req2.status_code == 404

    # Unauthenticated access
    unauth_req = client.post("/api/chat/", json={"message": "Hello without auth"})
    assert unauth_req.status_code == 401

    print("ALL 13 PRODUCT ASSISTANT SCENARIOS VERIFIED AND PASSED WITH 100% SUCCESS!")

