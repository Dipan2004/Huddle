# Huddle

**A workspace for teams to communicate, collaborate, and keep their work moving.**

Huddle is a team collaboration platform built around workspaces, channels, direct messages, and shared boards. It brings team conversations and task coordination into one place, with real-time updates and integrations that connect everyday collaboration to development workflows.

The idea behind Huddle is simple: teams shouldn't have to jump between multiple tools just to discuss work, share files, and keep track of what needs to get done.

## Features

### Workspaces and Members
- Create and manage separate workspaces.
- Invite members and manage workspace access.
- Role-based permissions for workspace members.
- Keep conversations and resources organized by team.

### Messaging
- Real-time messaging through Socket.IO.
- Channel-based team conversations.
- Direct messages between members.
- Typing indicators and online presence.
- Message history and searchable conversations.

### Boards and Task Management
- Kanban-style boards for organizing work.
- Create and manage cards within boards.
- Track work across different stages.
- Keep task discussions connected to the workspace.

### File Sharing
- Upload and share files within workspaces.
- Cloudflare R2-compatible object storage.
- Presigned URLs for file uploads and downloads.
- File type and size restrictions.

### GitHub Integration
- Connect GitHub repositories to workspaces.
- Track repository branches and synchronization progress.
- Receive GitHub webhook events.
- Process repository activity through background jobs.
- Upload project documentation to connected repositories.

### Search and Activity
- Search across workspace content.
- Maintain audit records for important actions.
- Keep workspace activity accessible to members.

## Tech Stack

| Layer | Technologies |
|---|---|
| Frontend | Next.js, React, TypeScript |
| Styling | Tailwind CSS |
| Backend | Python, FastAPI |
| Database | PostgreSQL, SQLAlchemy |
| Database Migrations | Alembic |
| Real-time Communication | Socket.IO |
| Background Processing | Celery |
| Message Broker / Cache | Redis |
| Object Storage | Cloudflare R2, Boto3 |
| Authentication | JWT, OAuth, Argon2 |
| Monitoring | Sentry |
| Containers | Docker |

## Architecture

Huddle follows a frontend/backend architecture with separate services for API requests, real-time communication, background processing, and persistent storage.

```text
                 Huddle Client
                Next.js / React
                       |
              HTTP API / Socket.IO
                       |
                FastAPI Backend
                       |
          +------------+------------+
          |            |            |
       PostgreSQL    Redis       Socket.IO
          |            |            |
       SQLAlchemy    Celery      Real-time
       + Alembic     Workers      Events
                       |
              External Services
          +------------+------------+
          |            |            |
       GitHub       Cloudflare    Resend
       API/Webhooks     R2         Email
```

The backend uses SQLAlchemy's asynchronous database support, while Alembic manages schema migrations. Redis is used as the broker for background tasks and rate-limiting infrastructure.

## Project Structure

```text
Huddle/
│
├── backend/
│   ├── alembic/
│   │   └── versions/
│   ├── app/
│   │   ├── api/
│   │   │   └── v1/
│   │   ├── core/
│   │   ├── db/
│   │   ├── integrations/
│   │   ├── models/
│   │   ├── schemas/
│   │   ├── services/
│   │   ├── sockets/
│   │   └── workers/
│   └── tests/
│
└── frontend/
    ├── app/
    ├── components/
    ├── hooks/
    ├── lib/
    └── types/
```

## Getting Started

### Prerequisites

Make sure you have the following installed:

- Python 3.12+
- Node.js and npm
- PostgreSQL
- Redis
- Git

You'll also need credentials for the external services you intend to enable, such as GitHub OAuth, email delivery, and Cloudflare R2.

### 1. Clone the repository

```bash
git clone https://github.com/Dipan2004/Huddle.git
cd Huddle
```

### 2. Backend Setup

Move into the backend directory:

```bash
cd backend
```

Install the backend and development dependencies:

```bash
pip install -e ".[dev]"
```

Create a `.env` file in the backend directory.

Configure the required environment variables:

```env
ENV=development

DATABASE_URL=postgresql+asyncpg://username:password@localhost:5432/huddle
REDIS_URL=redis://localhost:6379/0

JWT_SECRET=replace-with-a-long-random-secret
JWT_ALGORITHM=HS256

FRONTEND_URL=http://localhost:3000

GOOGLE_CLIENT_ID=
GOOGLE_CLIENT_SECRET=

GITHUB_CLIENT_ID=
GITHUB_CLIENT_SECRET=

OAUTH_REDIRECT_BASE_URL=http://localhost:8000

RESEND_API_KEY=
RESEND_FROM_EMAIL=

R2_ENDPOINT_URL=
R2_ACCESS_KEY_ID=
R2_SECRET_ACCESS_KEY=
R2_BUCKET_NAME=

GITHUB_APP_ID=
GITHUB_PRIVATE_KEY=
GITHUB_WEBHOOK_SECRET=

SENTRY_DSN=
```

The application also supports additional configuration for cookie settings, magic-link expiry, file upload limits, allowed MIME types, and storage URL expiry. Check `backend/app/config.py` for the complete configuration.

Run database migrations:

```bash
alembic upgrade head
```

Start the backend:

```bash
uvicorn app.main:app --reload --port 8000
```

The API will be available at:

```text
http://localhost:8000
```

API documentation:

```text
http://localhost:8000/docs
```

### 3. Start the Background Worker

In another terminal:

```bash
cd backend
celery -A app.workers.celery_app.celery_app worker --loglevel=info
```

Make sure Redis is running before starting the worker.

### 4. Frontend Setup

Open another terminal:

```bash
cd frontend
npm install
```

Start the development server:

```bash
npm run dev
```

The frontend will be available at:

```text
http://localhost:3000
```

## Security

Security is considered throughout the application rather than being handled as a single isolated feature.

Some of the implemented measures include:

- Password hashing with Argon2.
- JWT-based authentication.
- OAuth authentication integrations.
- Workspace-level role-based access control.
- Redis-backed rate limiting.
- Signed URLs for object storage access.
- GitHub webhook signature verification.
- File upload validation.
- Security-related HTTP response headers.
- Audit logging for important workspace actions.

**Deployment note:** Development defaults must be replaced with secure production configuration. Use HTTPS, secure cookies, strong secrets, restricted service credentials, and properly configured storage and database permissions before deploying publicly.

## Development and Testing

Backend tests use pytest and pytest-asyncio.

Run the test suite from the backend directory:

```bash
pytest
```

For frontend development:

```bash
npm run dev
```

Build the frontend:

```bash
npm run build
```

## Current Status

Huddle is an actively developed project. Its codebase includes the core collaboration modules, backend services, frontend interfaces, database models, integrations, and automated tests.

Some integrations require external credentials and service configuration before they can be used.

## Author

**Dipan Giri**

GitHub: [@Dipan2004](https://github.com/Dipan2004)

---

*Built to make team collaboration and project coordination a little less fragmented.*
