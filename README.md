# Birhan (ብርሃን)

**Build a stronger resume. Present your potential. Move your career forward.**

Birhan is an AI-powered career platform with professional resume templates, PDF export, profile photos, AI resume analysis, cover-letter generation, and manual Premium payment verification.

## Stack

- Frontend: React 18, Vite, Tailwind CSS
- API: Python 3.12, Django, Django REST Framework
- Database: **MongoDB Atlas** via PyMongo (no PostgreSQL application database)
- Authentication: JWT access/refresh tokens, username/email and Google sign-in; passwords hashed with Django's PBKDF2 hasher
- AI: Groq
- Payments: Telebirr and CBE manual transfer with administrator verification
- Deployment: Docker, Render, Vercel

## Plans

- **Free:** Unlimited resume creation and editing; one PDF export every rolling 30 days; two resume analyses, two job matches, and two cover-letter generations per rolling 30 days.
- **Premium:** ETB 500 per 30 days, with unlimited resume creation, PDF exports, resume analyses, job matches, and cover-letter generations.
- Premium costs ETB 500 per 30 days. Users submit a Telebirr or CBE transaction reference and screenshot; an administrator must confirm the funds arrived before Premium is activated. Subscriptions do not renew automatically.

## Data collections

The backend creates these collections and indexes automatically after the first successful health check:

| Collection | Purpose |
| --- | --- |
| `users` | Account identity, password hash, and token version |
| `resumes` | Resume content and profile photo binary |
| `resume_analyses` | Private structured AI feedback (not source resume text) |
| `cover_letters` | Generated and edited cover letters |
| `subscriptions` | Free/Premium plan and current billing period |
| `usage` | Per-feature rolling 30-day Free plan allowances |
| `payment_transactions` | Manual payment references, private screenshot proofs, and administrator review status |

MongoDB document IDs are ObjectIds. User-owned resources are queried by both document ID and authenticated owner ID. Unique indexes protect normalized email, username, subscription owner, and payment transaction reference. The backend never uses Django ORM models or PostgreSQL for application data. The SQLite in-memory database alias exists only to satisfy Django's framework checks; it is not persisted or used by product endpoints.

## Run locally

### Requirements

- Python 3.12
- Node.js 20+
- MongoDB Atlas cluster (or local MongoDB)
- Groq API key for AI features

1. Clone the repository and create a Python environment:

```powershell
git clone https://github.com/Mebrie-Awoke/Prospira.git
cd Prospira/backend
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
```

2. Copy the root `.env.example` to `.env` and configure:
   - `DJANGO_DEBUG=True` for local development
   - `DJANGO_SECRET_KEY` to a long random value
   - `MONGODB_URI` to your Atlas connection string
   - `MONGODB_DATABASE=prospira`
   - `GROQ_API_KEY` for AI features

   In Atlas, add your current public IP to Network Access and create a database user with read/write access to the application database. URL-encode special characters in the database user's password. Never commit the real URI.

3. Start the API:

```powershell
py manage.py check
py manage.py test core
py manage.py runserver
```

4. In another terminal, install and start the frontend:

```powershell
cd frontend
npm install
```

Create `frontend/.env` with:

```env
VITE_API_BASE_URL=http://127.0.0.1:8000/api
```

Then run `npm run dev`.

## API overview

| Method | Endpoint | Purpose |
| --- | --- | --- |
| POST | `/api/register/` | Register an account |
| POST | `/api/token/` | Obtain JWT tokens (username or email) |
| POST | `/api/auth/google/` | Verify a Google ID token and sign in or create an account |
| POST | `/api/token/refresh/` | Refresh JWT tokens |
| GET, POST | `/api/resumes/` | List/create resumes |
| GET, PATCH, DELETE | `/api/resumes/{id}/` | Read/update/delete an owned resume |
| GET | `/api/resumes/{id}/pdf/` | Export a PDF |
| POST, DELETE | `/api/resumes/{id}/photo/` | Upload/remove profile photo |
| POST | `/api/analyzer/analyze/` | Analyze a resume |
| GET | `/api/analyzer/history/` | List saved analyses |
| GET, DELETE | `/api/analyzer/history/{id}/` | Read/delete a saved analysis |
| POST | `/api/analyzer/cover-letters/generate/` | Generate a cover letter |
| GET | `/api/analyzer/cover-letters/` | List saved cover letters |
| GET, PATCH, DELETE | `/api/analyzer/cover-letters/{id}/` | Manage a cover letter |
| GET, PATCH | `/api/account/profile/` | Read/update profile |
| POST | `/api/account/password/` | Change password and revoke existing JWT sessions |
| GET | `/api/billing/subscription/` | Read subscription status |
| POST | `/api/billing/manual-payment/` | Submit Telebirr or CBE transfer reference and screenshot |
| GET | `/api/admin/payments/{id}/proof/` | View payment proof (administrator only) |
| PATCH | `/api/admin/payments/{id}/` | Approve or reject a pending payment (administrator only) |

AI source resume text, uploaded analysis files, and job descriptions are not persisted. Only structured feedback is saved to a user's private analysis history. Resume profile photos are stored as binary data in MongoDB (maximum 5 MB per photo); the API exposes short-lived signed photo URLs.

## Deploy on Render + Vercel

The root `render.yaml` now defines only the API service. It no longer provisions PostgreSQL or a persistent media disk because application records and profile photos are stored in Atlas.

1. Push the repository to GitHub and deploy the Blueprint on Render.
2. In Render environment variables, set `MONGODB_URI` to the Atlas connection string and `MONGODB_DATABASE=prospira`.
3. Set `CORS_ALLOWED_ORIGINS` to the exact Vercel frontend origin, without a trailing slash.
4. Set `GOOGLE_CLIENT_ID` to the Google OAuth **Web application** client ID.
5. Set `GROQ_API_KEY` for AI features.
5. Configure Telebirr and CBE receiving account names and numbers in Admin → Platform settings. Users submit transfer proofs from Billing; admins must verify actual receipt before approving. Premium is ETB 500 per 30 days.
6. In Vercel, set `VITE_API_BASE_URL=https://YOUR-RENDER-SERVICE.onrender.com/api` and `VITE_GOOGLE_CLIENT_ID` to the same Google Web client ID, then redeploy.
7. In Google Cloud Console → Google Auth Platform → Clients, add `https://prospira-src.vercel.app` to Authorized JavaScript origins (and `http://localhost:5173` for local development). The Google client ID must match in Render and Vercel.
8. For local frontend testing, add `VITE_GOOGLE_CLIENT_ID` to `frontend/.env`.
9. Confirm `https://YOUR-RENDER-SERVICE.onrender.com/api/health/` returns HTTP 200 with `"database":"mongodb"`.

Use a dedicated least-privilege Atlas database user, strong secrets, Atlas backups, and an IP access policy that permits the Render service to connect. Do not expose the MongoDB URI to Vercel or the browser. Test registration, login, resume CRUD, photo upload, PDF export, AI history, cover letters, and manual payment proof submission, duplicate-reference protection, administrator approval/rejection, and subscription expiry before considering the release production-ready.

## Docker

Build from the repository root:

```bash
docker build -t prospira .
docker run --env-file .env -p 8000:8000 prospira
```

## License

No license has been specified yet.


## Administrator control center

Create the first administrator from the backend environment after configuring MongoDB Atlas:

```powershell
cd backend
py manage.py create_admin --username Mebrie --email mebrieawoke941@gmail.com --first-name Mebrie --last-name Awoke
```

The command securely prompts for a password twice (minimum 14 characters; input is not echoed). It also sets the administrator's display name. Existing accounts can be promoted only when both the username and email match; doing so revokes existing sessions. Do not create administrator accounts by editing the database manually.

Administrators can use the protected `/admin` workspace to review users, resumes, AI analyses, cover letters, subscriptions, payment records, and audit history; enable/disable accounts; and manage registration and AI feature flags. Only a superuser can grant or revoke administrator access. Manual payment proofs are visible only to administrators. Approval is recorded in the audit log and grants Premium for 30 days; screenshot submission alone never grants access.
