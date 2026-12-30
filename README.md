# Unify — Full-Stack Web & Mobile Platform

Unify is a full-stack social, publishing, and anonymous chat platform powered by **FastAPI**, **PostgreSQL**, **SQLAlchemy 2.0**, **Alembic**, **Redis**, and **AI Content Moderation**, connected to both **Next.js (Web)** and **Expo / React Native (Mobile & Tablet)** frontends.

## Architecture

- **`backend/`**: FastAPI modular backend (`app/api/v1/*`, `app/models/*`, `app/services/moderation_ai.py`, `alembic/`).
  - **PostgreSQL + SQLAlchemy + Alembic**: Relational models for users, settings, follows, friend requests, posts, articles, opinions, comments, reactions, saved items, history, groups, events, polls, direct messages, notifications, anonymous rooms, reports, support tickets, and moderation logs.
  - **Redis**: Feed & search caching, fixed-window rate limiting, JWT revocation blacklist, and anonymous random-match queuing (with graceful in-memory fallback when Redis is offline).
  - **AI & Moderation**: Real-time toxicity, spam, PII, and caps scoring on user-generated content, automatic flagging/rejection, moderator review queue (`/api/v1/moderation/queue`), and AI tag/summary suggestions (`/api/v1/moderation/ai/suggest`).
- **`frontend/web/`**: Next.js 16 web application integrated via `lib/api.ts`.
- **`frontend/mobile/`**: Expo Router mobile & tablet application integrated via `lib/api.ts`.

## Quick Start with Docker

```bash
docker compose up --build
```

Services:
- Backend API & Swagger Docs: `http://localhost:8000` (`http://localhost:8000/docs`)
- Web App (Next.js): `http://localhost:3000`
- PostgreSQL: `localhost:5432` (`unify` / `unify_password` / `unify_db`)
- Redis: `localhost:6379`

## Local Development Setup

### 1. Backend (FastAPI + Alembic)

```bash
cd backend
cp .env.example .env
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

### 2. Web Frontend (Next.js)

```bash
cd frontend/web
cp .env.example .env.local
npm install
npm run dev
```

### 3. Mobile & Tablet Frontend (Expo)

```bash
cd frontend/mobile
cp .env.example .env
npm install
npm run dev
```

## Demo Credentials (Seeded Automatically)

- **Admin / Demo User**: `john.doe@example.com` / `Password123!`
- **Moderator**: `alex.johnson@example.com` / `Password123!`
- **Standard User**: `sarah.williams@example.com` / `Password123!`

## Testing

```bash
# Backend unit & integration tests
cd backend && .venv/bin/pytest

# Web production build & type check
cd frontend/web && npm run build

# Mobile TypeScript check
cd frontend/mobile && npx tsc --noEmit
```
