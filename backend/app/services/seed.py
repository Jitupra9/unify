from sqlalchemy import select
from sqlalchemy.orm import Session
from app.core.security import hash_password
from app.models import (
    Article,
    Comment,
    DirectMessage,
    Event,
    Follow,
    FriendRequest,
    Group,
    HistoryItem,
    Notification,
    Opinion,
    Poll,
    PollOption,
    Post,
    Report,
    SavedItem,
    Story,
    User,
    UserSession,
    UserSettings,
)


def seed_database(db: Session) -> None:
    """Idempotently populate initial realistic data if the database is empty."""
    existing_user = db.scalar(select(User).limit(1))
    if existing_user:
        return

    # 1. Users (John Doe = demo user, plus community members & moderator/admin)
    users_data = [
        {
            "username": "johndoe",
            "email": "john.doe@example.com",
            "password": "Password123!",
            "first_name": "John",
            "last_name": "Doe",
            "role": "admin",
            "is_premium": True,
            "is_online": True,
            "job_role": "Full Stack Engineer",
            "company": "Typeora Inc.",
            "location": "San Francisco, CA",
            "bio": "Building unified social & knowledge platforms. Passionate about AI, architecture, and open communities.",
            "skills": ["React", "Next.js", "TypeScript", "Python", "FastAPI", "PostgreSQL"],
            "social_links": [
                {"key": "github", "platform": "github", "url": "https://github.com/johndoe"},
                {"key": "linkedin", "platform": "linkedin", "url": "https://linkedin.com/in/johndoe"},
            ],
        },
        {
            "username": "alexjohnson",
            "email": "alex.johnson@example.com",
            "password": "Password123!",
            "first_name": "Alex",
            "last_name": "Johnson",
            "role": "moderator",
            "is_premium": True,
            "is_online": True,
            "job_role": "Content Creator",
            "company": "Creative Labs",
            "location": "New York, NY",
            "bio": "Tech storyteller and product reviewer.",
            "skills": ["Video", "Storytelling", "AI Tools"],
        },
        {
            "username": "sarahwilliams",
            "email": "sarah.williams@example.com",
            "password": "Password123!",
            "first_name": "Sarah",
            "last_name": "Williams",
            "role": "user",
            "is_premium": False,
            "is_online": True,
            "job_role": "Journalist",
            "company": "Global Tech Daily",
            "location": "London, UK",
            "bio": "Covering AI ethics, privacy, and digital society.",
            "skills": ["Journalism", "Research", "AI Ethics"],
        },
        {
            "username": "michaelchen",
            "email": "michael.chen@example.com",
            "password": "Password123!",
            "first_name": "Michael",
            "last_name": "Chen",
            "role": "user",
            "is_premium": True,
            "is_online": False,
            "job_role": "Editor",
            "company": "Unify Press",
            "location": "Seattle, WA",
            "bio": "Senior technical editor & systems thinker.",
            "skills": ["Editing", "Distributed Systems", "Rust"],
        },
        {
            "username": "emmadavis",
            "email": "emma.davis@example.com",
            "password": "Password123!",
            "first_name": "Emma",
            "last_name": "Davis",
            "role": "user",
            "is_premium": False,
            "is_online": True,
            "job_role": "Photographer",
            "company": "Studio Davis",
            "location": "Austin, TX",
            "bio": "Visual storyteller capturing modern urban life.",
            "skills": ["Photography", "Lightroom", "Design"],
        },
    ]

    users: list[User] = []
    for u in users_data:
        user = User(
            username=u["username"],
            email=u["email"],
            password_hash=hash_password(u["password"]),
            first_name=u["first_name"],
            last_name=u["last_name"],
            role=u["role"],
            is_premium=u["is_premium"],
            is_online=u["is_online"],
            job_role=u["job_role"],
            company=u["company"],
            location=u["location"],
            bio=u["bio"],
            skills=u["skills"],
            social_links=u.get("social_links", []),
        )
        db.add(user)
        db.flush()
        db.add(
            UserSettings(
                user_id=user.id,
                backup_codes=["UNIFY-8492", "UNIFY-3910", "UNIFY-7741", "UNIFY-5208"],
            )
        )
        db.add(
            UserSession(
                user_id=user.id,
                device_name="Chrome on Linux",
                device_type="desktop",
                location=u["location"],
                ip_address="127.0.0.1",
                is_current=True,
            )
        )
        users.append(user)

    john, alex, sarah, michael, emma = users

    # 2. Follows & Friend Requests
    for target in [alex, sarah, michael, emma]:
        db.add(Follow(follower_id=john.id, following_id=target.id, is_close_friend=(target in [alex, sarah])))
    db.add(Follow(follower_id=alex.id, following_id=john.id, is_close_friend=True))
    db.add(Follow(follower_id=sarah.id, following_id=john.id))
    db.add(FriendRequest(sender_id=emma.id, receiver_id=john.id, status="pending"))
    db.add(FriendRequest(sender_id=michael.id, receiver_id=john.id, status="pending"))

    # 3. Stories
    db.add_all([
        Story(author_id=john.id, caption="Shipping Unify v2!", color="from-blue-500 to-cyan-500"),
        Story(author_id=alex.id, caption="Behind the scenes", color="from-purple-500 to-pink-500"),
        Story(author_id=sarah.id, caption="AI Ethics Summit", color="from-emerald-500 to-teal-500"),
        Story(author_id=emma.id, caption="Golden hour in Austin", color="from-amber-500 to-orange-500"),
    ])

    # 4. Posts (feed + videos + photos + reels)
    posts = [
        Post(
            author_id=alex.id,
            content="Just launched our new AI-moderated community feed on Unify! Cleaner discussions, zero spam, real-time insights.",
            media_type="text",
            category="Tech",
            tags=["AI", "Unify", "Community"],
            likes_count=42,
            comments_count=2,
            shares_count=7,
            views_count=310,
        ),
        Post(
            author_id=emma.id,
            content="Captured this skyline view right before sunset. Urban architecture hits differently in golden light.",
            media_type="image",
            media_url="https://images.unsplash.com/photo-1477959858617-67f85cf4f1df?w=900",
            category="Design",
            tags=["Photography", "City"],
            likes_count=89,
            comments_count=1,
            shares_count=12,
            views_count=640,
        ),
        Post(
            author_id=sarah.id,
            content="Quick 60-second breakdown of how real-time content moderation protects open forums without silencing nuance.",
            media_type="video",
            media_url="https://www.w3schools.com/html/mov_bbb.mp4",
            thumbnail_url="https://images.unsplash.com/photo-1518770660439-4636190af475?w=900",
            category="AI",
            tags=["Moderation", "Video", "Tech"],
            likes_count=64,
            comments_count=1,
            shares_count=9,
            views_count=1250,
        ),
        Post(
            author_id=john.id,
            content="FastAPI + PostgreSQL + Redis is still one of the cleanest stacks for high-throughput web and mobile backends.",
            media_type="reel",
            thumbnail_url="https://images.unsplash.com/photo-1555066931-4365d14bab8c?w=900",
            category="Tech",
            tags=["Python", "FastAPI", "PostgreSQL"],
            likes_count=118,
            comments_count=0,
            shares_count=19,
            views_count=2100,
        ),
    ]
    db.add_all(posts)
    db.flush()

    # 5. Articles
    articles = [
        Article(
            author_id=sarah.id,
            title="The Future of AI Moderation in Social Communities",
            sub_heading="Balancing safety, speed, and free expression at scale",
            excerpt="How hybrid AI scoring + human moderator queues keep online spaces healthy without heavy-handed censorship.",
            content="Modern social platforms face an unprecedented volume of user-generated content. Combining fast heuristic and AI toxicity/spam classifiers with transparent human moderator review queues allows communities to stay welcoming while preserving nuanced debate.",
            thumbnail_url="https://images.unsplash.com/photo-1677442136019-21780ecad995?w=900",
            category="Tech",
            tags=["AI", "Moderation", "Safety"],
            read_time="6 min read",
            views_count=4820,
            likes_count=312,
            upvotes_count=289,
            downvotes_count=12,
            comments_count=2,
            shares_count=45,
        ),
        Article(
            author_id=michael.id,
            title="Designing Resilient Distributed Feeds with Redis & PostgreSQL",
            sub_heading="Practical caching and rate-limiting patterns for 2026",
            excerpt="A deep dive into feed pagination, cache invalidation, and sliding-window rate limits using Redis.",
            content="When serving both Next.js web clients and Expo mobile apps from a single FastAPI service, predictable latency matters. Using PostgreSQL as the source of truth and Redis for hot feed caches and rate limiting gives you sub-20ms responses.",
            thumbnail_url="https://images.unsplash.com/photo-1558494949-ef010cbdcc31?w=900",
            category="Business",
            tags=["Architecture", "Redis", "PostgreSQL"],
            read_time="8 min read",
            views_count=3190,
            likes_count=205,
            upvotes_count=198,
            downvotes_count=6,
            comments_count=1,
            shares_count=31,
        ),
        Article(
            author_id=alex.id,
            title="Healthy Digital Habits for Always-On Creators",
            sub_heading="Sustaining creativity without burnout",
            excerpt="Practical routines for managing notifications, deep work blocks, and audience engagement.",
            content="Creators often feel pressured to be online 24/7. Structuring batch creation days, turning off non-essential push alerts, and leaning on community moderators helps keep creative energy sustainable.",
            thumbnail_url="https://images.unsplash.com/photo-1506126613408-eca07ce68773?w=900",
            category="Health",
            tags=["Wellness", "Creators", "Productivity"],
            read_time="5 min read",
            views_count=1840,
            likes_count=142,
            upvotes_count=130,
            downvotes_count=4,
            comments_count=0,
            shares_count=18,
        ),
        Article(
            author_id=emma.id,
            title="Analytics & Esports: How Data Transformed Modern Sports",
            sub_heading="Real-time telemetry from the pitch to the arena",
            excerpt="Exploring how computer vision and live tracking metrics reshaped coaching and fan engagement.",
            content="From expected goals to biometric recovery scores, sports organizations now rely on real-time data pipelines to make split-second tactical decisions.",
            thumbnail_url="https://images.unsplash.com/photo-1461896836934-ffe607ba8211?w=900",
            category="Sports",
            tags=["Sports", "Analytics", "Data"],
            read_time="4 min read",
            views_count=1420,
            likes_count=96,
            upvotes_count=91,
            downvotes_count=3,
            comments_count=0,
            shares_count=11,
        ),
    ]
    db.add_all(articles)
    db.flush()

    # 6. Opinions
    opinions = [
        Opinion(
            author_id=john.id,
            title="Open-weights AI models will power 80% of vertical SaaS by 2027",
            body="Fine-tuned domain models running close to your database beat generic giant models on latency, cost, and data privacy.",
            category="tech",
            tags=["AI", "OpenSource", "SaaS"],
            likes_count=156,
            dislikes_count=14,
            comments_count=1,
            shares_count=22,
            saves_count=41,
            views_count=2340,
            is_trending=True,
        ),
        Opinion(
            author_id=sarah.id,
            title="Anonymous spaces still matter—when paired with smart moderation",
            body="Ephemeral anonymous rooms encourage honest conversation, provided automated safety filters block abuse before it lands.",
            category="social",
            tags=["Privacy", "Moderation", "Community"],
            likes_count=98,
            dislikes_count=9,
            comments_count=0,
            shares_count=15,
            saves_count=27,
            views_count=1580,
            is_trending=True,
        ),
        Opinion(
            author_id=michael.id,
            title="Monolithic modular backends beat premature microservices",
            body="Start with a well-structured FastAPI modular monolith backed by PostgreSQL and Redis. Split services only when team boundaries demand it.",
            category="business",
            tags=["Engineering", "Architecture", "Startups"],
            likes_count=210,
            dislikes_count=11,
            comments_count=0,
            shares_count=34,
            saves_count=63,
            views_count=3120,
            is_trending=False,
        ),
    ]
    db.add_all(opinions)
    db.flush()

    # 7. Comments
    c1 = Comment(author_id=sarah.id, target_type="post", target_id=posts[0].id, content="Congrats on the launch! The moderation queue is super clean.")
    c2 = Comment(author_id=john.id, target_type="article", target_id=articles[0].id, content="Great breakdown of hybrid AI + human moderation.")
    c3 = Comment(author_id=alex.id, target_type="opinion", target_id=opinions[0].id, content="Latency and privacy are huge wins for vertical apps.")
    db.add_all([c1, c2, c3])

    # 8. Saved & History items for John
    db.add_all([
        SavedItem(user_id=john.id, target_type="article", target_id=articles[0].id),
        SavedItem(user_id=john.id, target_type="article", target_id=articles[1].id),
        SavedItem(user_id=john.id, target_type="video", target_id=posts[2].id),
        HistoryItem(
            user_id=john.id,
            target_type="article",
            target_id=articles[0].id,
            title=articles[0].title,
            preview=articles[0].excerpt,
            action="Read article",
            details="Completed 100% of article",
            category="Tech",
            thumbnail_url=articles[0].thumbnail_url,
            read_time="6 min read",
            views_count=4820,
            likes_count=312,
            comments_count=2,
            is_favorite=True,
            is_trending=True,
        ),
        HistoryItem(
            user_id=john.id,
            target_type="video",
            target_id=posts[2].id,
            title="Real-time Content Moderation Breakdown",
            preview=posts[2].content,
            action="Watched video",
            details="Watched 85%",
            category="AI",
            thumbnail_url=posts[2].thumbnail_url,
            duration="01:00",
            watched_percent=85,
            views_count=1250,
            likes_count=64,
            comments_count=1,
            is_favorite=False,
            is_trending=True,
        ),
        HistoryItem(
            user_id=john.id,
            target_type="opinion",
            target_id=opinions[1].id,
            title=opinions[1].title,
            preview=opinions[1].body,
            action="Viewed opinion",
            details="Engaged in discussion",
            category="Social",
            views_count=1580,
            likes_count=98,
            comments_count=0,
            is_favorite=False,
            is_trending=True,
        ),
    ])

    # 9. Community: Groups, Events, Poll of the Day
    db.add_all([
        Group(name="AI Builders & Moderators", description="Discussing LLM safety, moderation, and FastAPI backends.", category="Technology", members_count=1240),
        Group(name="Design & Product Craft", description="UI/UX critiques and cross-platform systems.", category="Design", members_count=890),
        Group(name="Founders & Indie Hackers", description="Shipping products and growing communities.", category="Business", members_count=1520),
    ])
    db.add_all([
        Event(title="Unify AI & Moderation Townhall", date_text="Jan 15, 2027 • 5:00 PM", location="Virtual Stage", interested_count=342),
        Event(title="Full-Stack Expo + Next.js Workshop", date_text="Jan 22, 2027 • 11:00 AM", location="San Francisco / Online", interested_count=215),
    ])
    poll = Poll(question="Which AI feature helps your community most?", is_active=True)
    db.add(poll)
    db.flush()
    db.add_all([
        PollOption(poll_id=poll.id, text="Automated toxicity & spam filtering", votes_count=142),
        PollOption(poll_id=poll.id, text="Smart tag & summary generation", votes_count=87),
        PollOption(poll_id=poll.id, text="Personalized topic ranking", votes_count=64),
    ])

    # 10. Notifications, Direct Messages, Reports
    db.add_all([
        Notification(user_id=john.id, actor_id=alex.id, type="like", title="New Like", content="Alex Johnson liked your opinion", target_type="opinion", target_id=opinions[0].id),
        Notification(user_id=john.id, actor_id=sarah.id, type="comment", title="New Comment", content="Sarah Williams commented on your post", target_type="post", target_id=posts[0].id),
        Notification(user_id=john.id, actor_id=emma.id, type="follow", title="Friend Request", content="Emma Davis sent you a friend request", target_type="user", target_id=emma.id),
    ])
    db.add_all([
        DirectMessage(sender_id=alex.id, receiver_id=john.id, content="Hey John! Ready for the v2 rollout?"),
        DirectMessage(sender_id=john.id, receiver_id=alex.id, content="Yes! Backend APIs and Redis caching are live."),
    ])
    db.add(
        Report(
            reporter_id=john.id,
            report_type="technical",
            category="Performance",
            priority="medium",
            message="Video thumbnail preview loads slowly on 3G connections.",
            status="In Progress",
            response="We added adaptive thumbnail caching in Redis.",
        )
    )

    db.commit()
