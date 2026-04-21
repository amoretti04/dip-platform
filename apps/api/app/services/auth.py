from __future__ import annotations
from fastapi import Depends, Header, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session
from apps.api.app.db.session import get_db
from packages.domain.src.models import User

ALLOWED_ROLES = {'analyst', 'operator', 'admin'}

class AuthService:
    def get_or_create_user(self, db: Session, email: str | None, requested_role: str | None = None) -> User:
        resolved_email = email or 'dev@local'
        user = db.scalar(select(User).where(User.email == resolved_email))
        role = requested_role if requested_role in ALLOWED_ROLES else ('admin' if email is None and requested_role is None else None)
        if user is None:
            user = User(email=resolved_email, role=role or 'analyst')
            db.add(user)
            db.commit()
            db.refresh(user)
        return user

    def require_role(self, user: User, *allowed_roles: str) -> None:
        if user.role not in allowed_roles:
            raise HTTPException(status_code=403, detail=f'role {user.role} cannot access this action')

auth_service = AuthService()

def get_current_user(x_user_email: str | None = Header(default=None), x_user_role: str | None = Header(default=None), db: Session = Depends(get_db)) -> User:
    return auth_service.get_or_create_user(db, x_user_email, x_user_role)
