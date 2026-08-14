"""
Authentication utilities for user registration, login, and session management.
"""

import json
from pathlib import Path
from datetime import datetime
from passlib.context import CryptContext
import secrets
import re

# Password hashing context
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# Path to users data file
USERS_FILE = Path(__file__).parent / "data" / "users.json"

# Path to sessions file
SESSIONS_FILE = Path(__file__).parent / "data" / "sessions.json"

# Path to password reset tokens file
RESET_TOKENS_FILE = Path(__file__).parent / "data" / "reset_tokens.json"


def ensure_data_files_exist():
    """Ensure data directory and JSON files exist."""
    data_dir = Path(__file__).parent / "data"
    data_dir.mkdir(exist_ok=True)
    
    if not USERS_FILE.exists():
        USERS_FILE.write_text(json.dumps({}))
    
    if not SESSIONS_FILE.exists():
        SESSIONS_FILE.write_text(json.dumps({}))
    
    if not RESET_TOKENS_FILE.exists():
        RESET_TOKENS_FILE.write_text(json.dumps({}))


def hash_password(password: str) -> str:
    """Hash a password using bcrypt."""
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a plain password against a hashed password."""
    return pwd_context.verify(plain_password, hashed_password)


def load_users() -> dict:
    """Load all users from the users.json file."""
    ensure_data_files_exist()
    try:
        return json.loads(USERS_FILE.read_text())
    except (json.JSONDecodeError, FileNotFoundError):
        return {}


def save_users(users: dict):
    """Save users to the users.json file."""
    ensure_data_files_exist()
    USERS_FILE.write_text(json.dumps(users, indent=2))


def load_sessions() -> dict:
    """Load all sessions from the sessions.json file."""
    ensure_data_files_exist()
    try:
        return json.loads(SESSIONS_FILE.read_text())
    except (json.JSONDecodeError, FileNotFoundError):
        return {}


def save_sessions(sessions: dict):
    """Save sessions to the sessions.json file."""
    ensure_data_files_exist()
    SESSIONS_FILE.write_text(json.dumps(sessions, indent=2))


def load_reset_tokens() -> dict:
    """Load all password reset tokens from the reset_tokens.json file."""
    ensure_data_files_exist()
    try:
        return json.loads(RESET_TOKENS_FILE.read_text())
    except (json.JSONDecodeError, FileNotFoundError):
        return {}


def save_reset_tokens(tokens: dict):
    """Save reset tokens to the reset_tokens.json file."""
    ensure_data_files_exist()
    RESET_TOKENS_FILE.write_text(json.dumps(tokens, indent=2))


def validate_email(email: str) -> bool:
    """Validate email format."""
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(pattern, email) is not None


def validate_password(password: str) -> tuple[bool, str]:
    """
    Validate password strength.
    Returns (is_valid, message)
    """
    if len(password) < 6:
        return False, "Password must be at least 6 characters long"
    return True, "Password is valid"


def register_user(email: str, password: str, name: str = "") -> tuple[bool, str]:
    """
    Register a new user.
    Returns (success, message)
    """
    # Validate email format
    if not validate_email(email):
        return False, "Invalid email format"
    
    # Validate password strength
    is_valid, message = validate_password(password)
    if not is_valid:
        return False, message
    
    # Load existing users
    users = load_users()
    
    # Check if user already exists
    if email in users:
        return False, "User already exists with this email"
    
    # Create new user
    users[email] = {
        "email": email,
        "name": name or email.split("@")[0],
        "password_hash": hash_password(password),
        "created_at": datetime.now().isoformat()
    }
    
    # Save updated users
    save_users(users)
    
    return True, "User registered successfully"


def login_user(email: str, password: str) -> tuple[bool, str, str]:
    """
    Authenticate a user and create a session.
    Returns (success, message, session_token)
    """
    users = load_users()
    
    # Check if user exists
    if email not in users:
        return False, "Invalid email or password", ""
    
    user = users[email]
    
    # Verify password
    if not verify_password(password, user["password_hash"]):
        return False, "Invalid email or password", ""
    
    # Create session token
    session_token = secrets.token_urlsafe(32)
    
    sessions = load_sessions()
    sessions[session_token] = {
        "email": email,
        "created_at": datetime.now().isoformat(),
        "last_activity": datetime.now().isoformat()
    }
    save_sessions(sessions)
    
    return True, "Login successful", session_token


def verify_session(session_token: str) -> tuple[bool, str]:
    """
    Verify a session token.
    Returns (is_valid, email)
    """
    sessions = load_sessions()
    
    if session_token not in sessions:
        return False, ""
    
    return True, sessions[session_token]["email"]


def logout_user(session_token: str) -> bool:
    """Logout a user by removing their session."""
    sessions = load_sessions()
    
    if session_token in sessions:
        del sessions[session_token]
        save_sessions(sessions)
        return True
    
    return False


def request_password_reset(email: str) -> tuple[bool, str, str]:
    """
    Request a password reset for a user.
    Returns (success, message, reset_token)
    """
    users = load_users()
    
    if email not in users:
        # For security, don't reveal whether email exists
        return True, "If email exists, a reset link has been sent", ""
    
    # Create reset token
    reset_token = secrets.token_urlsafe(32)
    
    tokens = load_reset_tokens()
    tokens[reset_token] = {
        "email": email,
        "created_at": datetime.now().isoformat(),
        "used": False
    }
    save_reset_tokens(tokens)
    
    return True, "Password reset link sent to email", reset_token


def reset_password(reset_token: str, new_password: str) -> tuple[bool, str]:
    """
    Reset a user's password using a reset token.
    Returns (success, message)
    """
    # Validate new password
    is_valid, message = validate_password(new_password)
    if not is_valid:
        return False, message
    
    tokens = load_reset_tokens()
    
    if reset_token not in tokens:
        return False, "Invalid or expired reset token"
    
    token_data = tokens[reset_token]
    
    if token_data["used"]:
        return False, "Reset token has already been used"
    
    # Update user password
    users = load_users()
    email = token_data["email"]
    
    if email not in users:
        return False, "User not found"
    
    users[email]["password_hash"] = hash_password(new_password)
    save_users(users)
    
    # Mark token as used
    token_data["used"] = True
    save_reset_tokens(tokens)
    
    return True, "Password reset successfully"
