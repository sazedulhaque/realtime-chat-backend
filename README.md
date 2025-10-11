# Real-time Chat Backend

A production-ready real-time chat application built with Django, WebSockets, Redis, and PostgreSQL. Features JWT authentication, REST API endpoints, and comprehensive WebSocket support for instant messaging.

> ** Complete Documentation:** For detailed architecture, step-by-step message flow (User A → User B), and code examples, see **[apps/chat/CHAT_GUIDE.md](apps/chat/CHAT_GUIDE.md)**

[![Django](https://img.shields.io/badge/Django-5.0-green.svg)](https://www.djangoproject.com/)
[![Python](https://img.shields.io/badge/Python-3.12-blue.svg)](https://www.python.org/)
[![DRF](https://img.shields.io/badge/DRF-3.15-red.svg)](https://www.django-rest-framework.org/)
[![Channels](https://img.shields.io/badge/Channels-4.1-orange.svg)](https://channels.readthedocs.io/)
[![Redis](https://img.shields.io/badge/Redis-7.0-red.svg)](https://redis.io/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-blue.svg)](https://www.postgresql.org/)
[![Code style: black](https://img.shields.io/badge/code%20style-black-000000.svg)](https://github.com/psf/black)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

## Table of Contents

- [Features](#-features)
- [Tech Stack](#-tech-stack)
- [Quick Start](#-quick-start)
- [Complete Guide](#-complete-guide)
- [API Documentation](#-api-documentation)
- [Testing](#-testing)
- [License](#-license)

## ✨ Features

### Core Features
- **Real-time Messaging** - WebSocket-based instant messaging using Django Channels
- **Message Storage** - All messages stored in Redis for fast retrieval
- **Conversation Tracking** - PostgreSQL-backed conversation and user management


## 🛠 Tech Stack

### Backend Framework
- **Django 5.0** - High-level Python web framework
- **Django REST Framework 3.15** - Powerful API toolkit
- **Django Channels 4.1** - WebSocket support for Django
- **Daphne** - ASGI server for handling WebSockets

### Real-time & Caching
- **Redis 7.0** - Message storage and channel layer
- **Channels Redis** - Redis integration for Channels

### Database
- **PostgreSQL 16** - Primary database for users and conversations

### Authentication
- **dj-rest-auth** - REST API authentication
- **django-allauth** - User authentication and registration
- **djangorestframework-simplejwt** - JWT authentication

### Task Queue
- **Celery 5.4** - Distributed task queue
- **django-celery-beat** - Periodic task scheduler

### Development Tools
- **Black** - Code formatter
- **isort** - Import sorting
- **Flake8** - Linting
- **Bandit** - Security vulnerability scanner
- **pytest** - Testing framework
- **pre-commit** - Git hooks for code quality


##  Prerequisites

### For Docker (Recommended)
- **Docker** >= 20.10
- **Docker Compose** >= 2.0

### For Local Development
- **Python** >= 3.12
- **PostgreSQL** >= 16
- **Redis** >= 7.0
- **pip** >= 23.0

##  Installation

### Option 1: Docker Setup (Recommended)

1. **Clone the repository**
```bash
git clone https://github.com/sazedulhaque/realtime-chat-backend.git
cd realtime-chat-backend
```

2. **Create environment file**
```bash
cp .env.example .env
```

3. **Configure environment variables** (edit `.env`)


4. **Build and start containers**
```bash
docker-compose up -d --build
```

5. **Verify installation**
```bash
# Access the application
curl http://localhost:8000/admin/
```

## API Documentation

### Access API Documentation

Once the application is running, access the interactive API documentation:

- **Swagger UI**: http://localhost:8000/api/schema/swagger-ui/
- **ReDoc**: http://localhost:8000/api/schema/redoc/
- **OpenAPI Schema**: http://localhost:8000/api/schema/

### Admin Panel

- **URL**: http://localhost:8000/admin/
- **Default Credentials**: `admin@chat.com` / `admin123`

### REST API Endpoints

#### Authentication
```http
POST /auth/registration/    # User registration
POST /auth/login/           # User login
POST /auth/logout/          # User logout
POST /auth/token/refresh/   # Refresh JWT token
POST /auth/token/verify/    # Verify JWT token
GET  /auth/user/            # Get current user details
PUT  /auth/user/            # Update user details
```

#### Users
```http
GET    /api/users/                  # List users
```

#### Conversations
```http
GET    /api/chat/conversations/                          # List user's conversations
POST   /api/chat/conversations/                          # Create new conversation
GET    /api/chat/conversations/{id}/                     # Get conversation details
PUT    /api/chat/conversations/{id}/                     # Update conversation
PATCH  /api/chat/conversations/{id}/                     # Partial update conversation
DELETE /api/chat/conversations/{id}/                     # Delete conversation (soft delete)
POST   /api/chat/conversations/{id}/send_message/        # Send message via REST API
GET    /api/chat/conversations/{id}/messages/            # Get message history from Redis
POST   /api/chat/conversations/{id}/add_participant/     # Add participant to conversation
POST   /api/chat/conversations/{id}/remove_participant/  # Remove participant from conversation
```

#### Participants
```http
GET    /api/chat/participants/           # List all participants (admin only)
GET    /api/chat/participants/{id}/      # Get participant details
POST   /api/chat/participants/           # Add participant to conversation
DELETE /api/chat/participants/{id}/      # Remove participant from conversation
```

### WebSocket Endpoints

```http
WS     /ws/chat/{conversation_id}/       # Real-time chat WebSocket
```

**Authentication:** All WebSocket connections require JWT token in query string:
```
ws://localhost:8000/ws/chat/123/?token=your_jwt_token_here
```

## Note of improvement

1. For testing purpose we keep the live chat part simple.
2. We can add feature like Typing, unready/read message, update, delete message, online count .etc
3. We can use Redis OM more more robust ORM like query in Redis for avobe funtion to work.

## 🧪 Testing

### Running Tests with pytest

The project uses **pytest** with **pytest-django** for comprehensive testing. All tests run inside Docker containers with PostgreSQL and Redis automatically configured.

#### Quick Start - Run All Tests

```bash
# Run all tests in Docker (recommended)
docker-compose exec web pytest tests/ -v

# Run tests with coverage report
docker-compose exec web pytest tests/ --cov=apps

```

## 🧪 Manual Testing with Web Interface

The project includes a ready-to-use web interface for testing the real-time chat functionality.

#### Prerequisites

1. **Create Test Users** via Registration API:

```bash
# Create first user
curl -X POST http://localhost:8000/auth/registration/ \
  -H "Content-Type: application/json" \
  -d '{
    "email": "alice@test.com",
    "password1": "testpass123",
    "password2": "testpass123"
  }'

# Create second user
curl -X POST http://localhost:8000/auth/registration/ \
  -H "Content-Type: application/json" \
  -d '{
    "email": "bob@test.com",
    "password1": "testpass123",
    "password2": "testpass123"
  }'
```

2. **Open the Test Interface**:

```bash
# Open in your default browser
"$BROWSER" test_chat.html
```

Or manually open `test_chat.html` in your browser at `file:///path/to/project/test_chat.html`

#### Testing Real-time Chat

1. **Open Two Browser Windows/Tabs**
   - Window 1: Open `test_chat.html`
   - Window 2: Open `test_chat.html` in a different browser or incognito/private window

2. **Login as Different Users**
   - Window 1: Login as `alice@test.com` / `testpass123`
   - Window 2: Login as `bob@test.com` / `testpass123`

3. **Start Chatting**
   - In Window 1 (Alice): Click "Start New Chat" → Select Bob → Send messages
   - In Window 2 (Bob): You'll see Alice's conversation appear → Open it → Reply

This will simulate multiple concurrent users.
