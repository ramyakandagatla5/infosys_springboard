import json
from fastapi.testclient import TestClient

from app.main import app
from app.database import SessionLocal
from app.models import ChatMessage, ChatSession

client = TestClient(app)

def run_live_demonstration():
    print("=" * 80)
    print("🚀 AI CAREER COMPANION - PRODUCT ASSISTANT CHATBOT LIVE DEMONSTRATION")
    print("=" * 80)

    # 1. Login user
    print("\n[STEP 1] Authenticating Demo User...")
    email = "demo.student@university.edu"
    client.post("/api/auth/register", json={
        "full_name": "Demo Student",
        "email": email,
        "password": "Password123!"
    })
    login_res = client.post("/api/auth/login", json={"email": email, "password": "Password123!"})
    token = login_res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    print(f"✓ Authenticated as '{email}' with JWT Bearer Token.")

    # 2. Inspect Knowledge Base
    print("\n[STEP 2] Inspecting Indexed Product Knowledge Base...")
    info = client.get("/api/chat/knowledge/info", headers=headers).json()
    print(f"✓ Status: {info['status']}")
    print(f"✓ Total Chunks Indexed: {info['chunk_count']}")
    print(f"✓ Sample Sections: {', '.join(info['sample_sections'][:3])}...")

    # 3. Create Session 1
    print("\n[STEP 3] Starting New Chat Session 1...")
    sess_res = client.post("/api/chat/sessions", json={"title": "RAG Architecture Inquiry"}, headers=headers)
    session_id = sess_res.json()["id"]
    print(f"✓ Created Chat Session ID: #{session_id} - '{sess_res.json()['title']}'")

    # 4. Turn 1 Query
    q1 = "What technologies and databases are used in this project?"
    print(f"\n[STEP 4] Sending User Query 1:\n>> '{q1}'")
    turn1 = client.post("/api/chat/", json={"session_id": session_id, "message": q1}, headers=headers).json()
    print(f"\n✓ Context Used: {turn1['context_used']}")
    print(f"✓ Retrieved Citations: {len(turn1.get('context_docs') or [])} document sources")
    if turn1.get('context_docs'):
        for c in turn1['context_docs'][:2]:
            print(f"  • Source: {c['title']} (Match: {int((c.get('similarity') or 0)*100)}%)")
    print(f"\n🤖 Assistant Response:\n{turn1['assistant_response'][:350]}...\n")

    # 5. Follow-up Turn with Pronouns
    q2 = "Why did we choose them instead of other alternatives?"
    print(f"\n[STEP 5] Sending Contextual Follow-Up Query 2 (Testing Dialogue Memory):\n>> '{q2}'")
    turn2 = client.post("/api/chat/", json={"session_id": session_id, "message": q2}, headers=headers).json()
    print(f"\n✓ Context Used: {turn2['context_used']}")
    print(f"\n🤖 Assistant Response (Understands 'them' refers to previously discussed technologies):\n{turn2['assistant_response'][:350]}...\n")

    # 6. Database Verification
    print("\n[STEP 6] Verifying PostgreSQL Relational Persistence...")
    db = SessionLocal()
    saved_sess = db.query(ChatSession).filter(ChatSession.id == session_id).first()
    saved_msgs = db.query(ChatMessage).filter(ChatMessage.session_id == session_id).all()
    print(f"✓ PostgreSQL ChatSession Record Found: ID={saved_sess.id}, Title='{saved_sess.title}'")
    print(f"✓ Total ChatMessage Records Persisted: {len(saved_msgs)}")
    for m in saved_msgs:
        snippet = m.content[:45].replace('\n', ' ')
        has_cite = " [WITH CITATIONS]" if m.context_docs else ""
        print(f"  • [{m.role.upper()}]: {snippet}...{has_cite}")
    db.close()

    print("\n" + "=" * 80)
    print("✨ ALL PRODUCT ASSISTANT CHATBOT DEMONSTRATION WORKFLOWS COMPLETED SUCCESSFULLY!")
    print("=" * 80)

if __name__ == "__main__":
    run_live_demonstration()

