"""
User Entity-ORM Mapper

Converts between User domain entity and UserModel ORM model.
ORM field names: email, full_name, password_hash, is_active, is_verified, role (str ENUM)
"""
from app.domain.entities.user import User
from app.domain.value_objects.email import Email
from app.domain.value_objects.user_role import UserRole
from app.infrastructure.database.models.user import UserModel


# Mapping between domain UserRole values and ORM role strings
_DOMAIN_TO_ORM_ROLE: dict[str, str] = {
    "candidate": "user",
    "admin": "admin",
}
_ORM_TO_DOMAIN_ROLE: dict[str, str] = {
    "user": "candidate",
    "premium": "candidate",  # treat premium as candidate for now
    "admin": "admin",
}


class UserMapper:
    """Bidirectional mapper for User entity ↔ UserModel."""

    @staticmethod
    def to_entity(model: UserModel) -> User:
        """Convert ORM model → domain entity."""
        orm_role = model.role if isinstance(model.role, str) else model.role.value
        domain_role_str = _ORM_TO_DOMAIN_ROLE.get(orm_role, "candidate")

        return User(
            id=model.id,
            email=Email(model.email),
            hashed_password=model.password_hash or "$2b$12$placeholder",
            role=UserRole(domain_role_str),
            full_name=model.full_name,
            is_active=model.is_active,
            is_verified=model.is_verified,
            last_login_at=None,  # not stored on ORM model
            created_at=model.created_at,
            updated_at=model.updated_at,
            version=model.version,
        )

    @staticmethod
    def to_model(entity: User) -> UserModel:
        """Convert domain entity → ORM model."""
        orm_role = _DOMAIN_TO_ORM_ROLE.get(entity.role.value, "user")

        return UserModel(
            id=entity.id,
            email=str(entity.email),
            full_name=entity.full_name or "",
            password_hash=entity.hashed_password,
            is_active=entity.is_active,
            is_verified=entity.is_verified,
            role=orm_role,
            created_at=entity.created_at,
            updated_at=entity.updated_at,
            version=entity.version,
        )

    @staticmethod
    def update_model(entity: User, model: UserModel) -> None:
        """Update existing ORM model in-place from domain entity."""
        orm_role = _DOMAIN_TO_ORM_ROLE.get(entity.role.value, "user")
        model.email = str(entity.email)
        model.full_name = entity.full_name or ""
        model.password_hash = entity.hashed_password
        model.is_active = entity.is_active
        model.is_verified = entity.is_verified
        model.role = orm_role
        model.updated_at = entity.updated_at
        model.version = entity.version
