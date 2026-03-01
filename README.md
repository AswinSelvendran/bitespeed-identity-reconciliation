# Bitespeed Identity Reconciliation

A Python-based FastAPI service that tracks and reconciles customer identities across multiple purchases based on email and phone numbers.

## Features
- Provides an `/identify` POST endpoint.
- Uses SQLAlchemy as ORM.
- Stores data in SQLite by default (can be swapped for PostgreSQL logic via `DATABASE_URL` env variable).
- Fully handles complex primary/secondary relationships, merging different trees into a single identity group.

## Quick Start (Local)

1. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```
2. **Run Server**:
   ```bash
   uvicorn main:app --reload
   ```
3. **Test Endpoint**:
   Use cURL, Postman, or the built-in generated docs at `http://localhost:8000/docs`.

### Example Request
```json
{
  "email": "mcfly@hillvalley.edu",
  "phoneNumber": "123456"
}
```

## Cloud Deployment

This project includes a `Dockerfile` and a `render.yaml` suitable for instant deployment to [Render.com](https://render.com).

To deploy:
1. Push this repository to GitHub.
2. Go to your Render Dashboard.
3. Click **New +** -> **Blueprint**.
4. Connect the repository, and Render will automatically parse `render.yaml` to deploy your Web Service.
