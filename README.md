# Mini Bank API

REST API for basic banking functionality built with FastAPI and PostgreSQL.

## Features

- User registration and authentication with JWT
- Account management
- Money deposits
- Money transfers between accounts
- Transaction history

## Tech Stack

- FastAPI
- PostgreSQL (with asyncpg)
- SQLAlchemy ORM
- Pydantic for validation
- JWT authentication

## Setup

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Create a `.env` file based on `.env.example`:
```bash
cp .env.example .env
```

3. Update `.env` with your database credentials and secret key

4. Run the application:
```bash
python main.py
```

## API Documentation

Once running, visit:
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## Project Structure

```
app/
├── src/
│   ├── api/           # API route handlers
│   ├── auth/          # Authentication utilities
│   ├── core/          # Core configuration
│   ├── db/            # Database setup and session management
│   ├── models/        # SQLAlchemy ORM models
│   ├── repositories/  # Data access layer
│   ├── schemas/       # Pydantic schemas
│   └── services/      # Business logic layer
├── .env.example       # Environment variables template
├── main.py            # Application entrypoint
└── requirements.txt   # Project dependencies
```
