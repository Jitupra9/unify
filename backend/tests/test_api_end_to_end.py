def _auth_header(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def test_health(client):
    res = client.get("/health")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "ok"
    assert data["database"] == "connected"


def test_auth_register_login_refresh_and_logout(client):
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Test User",
            "username": "testuser99",
            "email": "testuser99@example.com",
            "password": "Password123!",
        },
    )
    assert reg.status_code == 201
    tokens = reg.json()
    assert "access_token" in tokens
    assert tokens["user"]["username"] == "testuser99"

    me = client.get("/api/v1/auth/me", headers=_auth_header(tokens["access_token"]))
    assert me.status_code == 200
    assert me.json()["email"] == "testuser99@example.com"

    ref = client.post("/api/v1/auth/refresh", json={"refresh_token": tokens["refresh_token"]})
    assert ref.status_code == 200
    new_access = ref.json()["access_token"]

    logout = client.post("/api/v1/auth/logout", headers=_auth_header(new_access))
    assert logout.status_code == 200

    revoked = client.get("/api/v1/auth/me", headers=_auth_header(new_access))
    assert revoked.status_code == 401


def test_posts_articles_opinions_comments_saved_history(client):
    login = client.post(
        "/api/v1/auth/login",
        json={"email": "john.doe@example.com", "password": "Password123!"},
    )
    assert login.status_code == 200
    token = login.json()["access_token"]
    headers = _auth_header(token)

    # Create post + react + comment + share
    post_res = client.post(
        "/api/v1/posts",
        headers=headers,
        json={"content": "Integration test post on FastAPI!", "media_type": "text"},
    )
    assert post_res.status_code == 201
    post_id = post_res.json()["id"]

    like_res = client.post(f"/api/v1/posts/{post_id}/react", headers=headers, json={"reaction_type": "like"})
    assert like_res.status_code == 200
    assert like_res.json()["isLiked"] is True

    cmt_res = client.post(
        "/api/v1/comments",
        headers=headers,
        json={"target_type": "post", "target_id": post_id, "content": "Nice post!"},
    )
    assert cmt_res.status_code == 201

    # Create article + save toggle + read (records history)
    art_res = client.post(
        "/api/v1/articles",
        headers=headers,
        json={
            "title": "AI Moderation Architecture",
            "content": "This is a detailed engineering article about AI moderation and Redis caching.",
            "category": "Tech",
            "tags": ["AI", "Redis"],
        },
    )
    assert art_res.status_code == 201
    art_id = art_res.json()["id"]

    save_res = client.post("/api/v1/saved/toggle", headers=headers, json={"target_type": "article", "target_id": art_id})
    assert save_res.status_code == 200
    assert save_res.json()["saved"] is True

    read_res = client.get(f"/api/v1/articles/{art_id}", headers=headers)
    assert read_res.status_code == 200

    hist_res = client.get("/api/v1/history", headers=headers)
    assert hist_res.status_code == 200
    assert len(hist_res.json()) >= 1

    # Opinion + Poll
    op_res = client.post(
        "/api/v1/opinions",
        headers=headers,
        json={"title": "Unified Backends", "body": "FastAPI + Postgres + Redis scales cleanly.", "category": "tech"},
    )
    assert op_res.status_code == 201

    poll_res = client.get("/api/v1/community/poll", headers=headers)
    assert poll_res.status_code == 200
    poll = poll_res.json()
    vote_res = client.post(f"/api/v1/community/poll/{poll['id']}/vote/{poll['options'][0]['id']}", headers=headers)
    assert vote_res.status_code == 200


def test_ai_moderation_and_rbac_queue(client):
    # Regular user cannot access moderator queue
    user_login = client.post(
        "/api/v1/auth/login",
        json={"email": "sarah.williams@example.com", "password": "Password123!"},
    )
    user_headers = _auth_header(user_login.json()["access_token"])
    forbidden = client.get("/api/v1/moderation/queue", headers=user_headers)
    assert forbidden.status_code == 403

    # AI suggest & check
    suggest = client.post(
        "/api/v1/moderation/ai/suggest",
        json={"title": "Python FastAPI AI Guide", "body": "Building machine learning APIs with Python and Redis."},
    )
    assert suggest.status_code == 200
    assert suggest.json()["suggested_category"] in ("AI", "Tech")

    # Flagged post by user triggers moderation log
    flagged_post = client.post(
        "/api/v1/posts",
        headers=user_headers,
        json={"content": "This is a scam fraud phishing attack post!", "media_type": "text"},
    )
    assert flagged_post.status_code == 201
    assert flagged_post.json()["moderation_status"] in ("flagged", "rejected")

    # Admin/Moderator can inspect queue and decide
    admin_login = client.post(
        "/api/v1/auth/login",
        json={"email": "john.doe@example.com", "password": "Password123!"},
    )
    admin_headers = _auth_header(admin_login.json()["access_token"])
    queue = client.get("/api/v1/moderation/queue", headers=admin_headers)
    assert queue.status_code == 200
    assert len(queue.json()) >= 1
    log_id = queue.json()[0]["id"]
    decide = client.post(
        f"/api/v1/moderation/queue/{log_id}/decide",
        headers=admin_headers,
        json={"decision": "rejected", "review_note": "Confirmed spam/fraud"},
    )
    assert decide.status_code == 200
    assert decide.json()["decision"] == "rejected"


def test_anonymous_rooms_search_and_support(client):
    room = client.post("/api/v1/anonymous/rooms?anon_user_id=anon-1")
    assert room.status_code == 200
    code = room.json()["room_code"]

    msg = client.post(
        f"/api/v1/anonymous/rooms/{code}/messages",
        json={
            "room_code": code,
            "anon_user_id": "anon-1",
            "anon_name": "Traveler",
            "content": "Hello from anonymous mode!",
            "msg_type": "text",
        },
    )
    assert msg.status_code == 200

    msgs = client.get(f"/api/v1/anonymous/rooms/{code}/messages")
    assert msgs.status_code == 200
    assert any("Hello from anonymous mode!" in m["content"] for m in msgs.json())

    search = client.get("/api/v1/search/suggestions?q=AI")
    assert search.status_code == 200
    assert search.json()["success"] is True

    ticket = client.post(
        "/api/v1/support/tickets",
        json={"department": "Technical Support", "subject": "Help", "message": "Testing support ticket flow"},
    )
    assert ticket.status_code == 201
