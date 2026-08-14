"""
High School Management System API

A super simple FastAPI application that allows students to view and sign up
for extracurricular activities at Mergington High School.
"""

from fastapi import FastAPI, HTTPException, Cookie
from fastapi.staticfiles import StaticFiles
from fastapi.responses import RedirectResponse, JSONResponse
from pydantic import BaseModel
import os
from pathlib import Path
from auth import (
    register_user, login_user, logout_user, verify_session, 
    request_password_reset, reset_password, ensure_data_files_exist
)

app = FastAPI(title="Mergington High School API",
              description="API for viewing and signing up for extracurricular activities")

# Initialize authentication data files
ensure_data_files_exist()

# Mount the static files directory
current_dir = Path(__file__).parent
app.mount("/static", StaticFiles(directory=os.path.join(Path(__file__).parent,
          "static")), name="static")


# ==================== Request Models ====================

class RegisterRequest(BaseModel):
    email: str
    password: str
    name: str = ""


class LoginRequest(BaseModel):
    email: str
    password: str


class ResetPasswordRequest(BaseModel):
    reset_token: str
    new_password: str


class RequestResetRequest(BaseModel):
    email: str

# In-memory activity database
activities = {
    "Chess Club": {
        "description": "Learn strategies and compete in chess tournaments",
        "schedule": "Fridays, 3:30 PM - 5:00 PM",
        "max_participants": 12,
        "participants": ["michael@mergington.edu", "daniel@mergington.edu"]
    },
    "Programming Class": {
        "description": "Learn programming fundamentals and build software projects",
        "schedule": "Tuesdays and Thursdays, 3:30 PM - 4:30 PM",
        "max_participants": 20,
        "participants": ["emma@mergington.edu", "sophia@mergington.edu"]
    },
    "Gym Class": {
        "description": "Physical education and sports activities",
        "schedule": "Mondays, Wednesdays, Fridays, 2:00 PM - 3:00 PM",
        "max_participants": 30,
        "participants": ["john@mergington.edu", "olivia@mergington.edu"]
    },
    "Soccer Team": {
        "description": "Join the school soccer team and compete in matches",
        "schedule": "Tuesdays and Thursdays, 4:00 PM - 5:30 PM",
        "max_participants": 22,
        "participants": ["liam@mergington.edu", "noah@mergington.edu"]
    },
    "Basketball Team": {
        "description": "Practice and play basketball with the school team",
        "schedule": "Wednesdays and Fridays, 3:30 PM - 5:00 PM",
        "max_participants": 15,
        "participants": ["ava@mergington.edu", "mia@mergington.edu"]
    },
    "Art Club": {
        "description": "Explore your creativity through painting and drawing",
        "schedule": "Thursdays, 3:30 PM - 5:00 PM",
        "max_participants": 15,
        "participants": ["amelia@mergington.edu", "harper@mergington.edu"]
    },
    "Drama Club": {
        "description": "Act, direct, and produce plays and performances",
        "schedule": "Mondays and Wednesdays, 4:00 PM - 5:30 PM",
        "max_participants": 20,
        "participants": ["ella@mergington.edu", "scarlett@mergington.edu"]
    },
    "Math Club": {
        "description": "Solve challenging problems and participate in math competitions",
        "schedule": "Tuesdays, 3:30 PM - 4:30 PM",
        "max_participants": 10,
        "participants": ["james@mergington.edu", "benjamin@mergington.edu"]
    },
    "Debate Team": {
        "description": "Develop public speaking and argumentation skills",
        "schedule": "Fridays, 4:00 PM - 5:30 PM",
        "max_participants": 12,
        "participants": ["charlotte@mergington.edu", "henry@mergington.edu"]
    }
}


@app.get("/")
def root():
    return RedirectResponse(url="/static/index.html")


# ==================== Authentication Endpoints ====================

@app.post("/auth/register")
def register(request: RegisterRequest):
    """Register a new user."""
    success, message = register_user(request.email, request.password, request.name)
    
    if not success:
        raise HTTPException(status_code=400, detail=message)
    
    return {"message": message, "email": request.email}


@app.post("/auth/login")
def login(request: LoginRequest):
    """Login a user and return session token."""
    success, message, session_token = login_user(request.email, request.password)
    
    if not success:
        raise HTTPException(status_code=401, detail=message)
    
    response = JSONResponse(
        content={"message": message, "email": request.email, "session_token": session_token}
    )
    response.set_cookie(
        key="session_token",
        value=session_token,
        httponly=True,
        max_age=86400 * 7  # 7 days
    )
    return response


@app.post("/auth/logout")
def logout(session_token: str = Cookie(None)):
    """Logout a user by clearing their session."""
    if not session_token:
        raise HTTPException(status_code=400, detail="No session token provided")
    
    if logout_user(session_token):
        response = JSONResponse(content={"message": "Logged out successfully"})
        response.delete_cookie("session_token")
        return response
    
    raise HTTPException(status_code=400, detail="Invalid session token")


@app.get("/auth/verify")
def verify(session_token: str = Cookie(None)):
    """Verify if a session is valid."""
    if not session_token:
        return {"authenticated": False}
    
    is_valid, email = verify_session(session_token)
    
    if is_valid:
        return {"authenticated": True, "email": email}
    
    return {"authenticated": False}


@app.post("/auth/request-reset")
def request_reset(request: RequestResetRequest):
    """Request a password reset."""
    success, message, reset_token = request_password_reset(request.email)
    
    # Always return success for security (don't reveal if email exists)
    return {
        "message": message,
        "reset_token": reset_token  # In production, send via email
    }


@app.post("/auth/reset-password")
def reset_pwd(request: ResetPasswordRequest):
    """Reset a user's password using a reset token."""
    success, message = reset_password(request.reset_token, request.new_password)
    
    if not success:
        raise HTTPException(status_code=400, detail=message)
    
    return {"message": message}


# ==================== Activity Endpoints ====================

def get_activities():
    return activities


@app.post("/activities/{activity_name}/signup")
def signup_for_activity(activity_name: str, email: str):
    """Sign up a student for an activity"""
    # Validate activity exists
    if activity_name not in activities:
        raise HTTPException(status_code=404, detail="Activity not found")

    # Get the specific activity
    activity = activities[activity_name]

    # Validate student is not already signed up
    if email in activity["participants"]:
        raise HTTPException(
            status_code=400,
            detail="Student is already signed up"
        )

    # Add student
    activity["participants"].append(email)
    return {"message": f"Signed up {email} for {activity_name}"}


@app.delete("/activities/{activity_name}/unregister")
def unregister_from_activity(activity_name: str, email: str):
    """Unregister a student from an activity"""
    # Validate activity exists
    if activity_name not in activities:
        raise HTTPException(status_code=404, detail="Activity not found")

    # Get the specific activity
    activity = activities[activity_name]

    # Validate student is signed up
    if email not in activity["participants"]:
        raise HTTPException(
            status_code=400,
            detail="Student is not signed up for this activity"
        )

    # Remove student
    activity["participants"].remove(email)
    return {"message": f"Unregistered {email} from {activity_name}"}
