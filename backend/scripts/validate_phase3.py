"""
Phase 3 Validation Script

Validates that Phase 3 implementation is complete and correct.
"""
import sys
from pathlib import Path


def validate_imports():
    """Validate all domain imports work."""
    print("✓ Validating imports...")
    
    try:
        # Value objects
        from app.domain.value_objects import (
            Email, Password, Score, Duration, FileInfo,
            UserRole, InterviewType, SessionStatus
        )
        
        # Entities
        from app.domain.entities import (
            User, Resume, InterviewSession, Question,
            Answer, AnswerScore, InterviewReport
        )
        
        # Events
        from app.domain.events import (
            UserRegistered, InterviewSessionStarted, ReportGenerated
        )
        
        # Exceptions
        from app.domain.exceptions import (
            DomainException, ValidationError, EntityNotFoundError
        )
        
        # Repository interfaces
        from app.domain.repositories import (
            IUserRepository, IResumeRepository, IInterviewSessionRepository
        )
        
        # Mappers
        from app.infrastructure.database.mappers import (
            UserMapper, ResumeMapper, InterviewSessionMapper
        )
        
        # Concrete repositories
        from app.infrastructure.database.repositories import (
            UserRepository, ResumeRepository, InterviewSessionRepository
        )
        
        print("  ✅ All imports successful")
        return True
        
    except ImportError as e:
        print(f"  ❌ Import failed: {e}")
        return False


def validate_value_objects():
    """Validate value objects work correctly."""
    print("✓ Validating value objects...")
    
    try:
        from app.domain.value_objects import Email, Score, Duration
        
        # Email
        email = Email("test@example.com")
        assert str(email) == "test@example.com"
        
        # Score
        score = Score(85.5)
        assert score.grade == "B"
        assert score.is_passing()
        
        # Duration
        duration = Duration(3665)
        assert duration.formatted == "01:01:05"
        
        print("  ✅ Value objects working correctly")
        return True
        
    except Exception as e:
        print(f"  ❌ Value object validation failed: {e}")
        return False


def validate_entities():
    """Validate entities work correctly."""
    print("✓ Validating entities...")
    
    try:
        from app.domain.entities import User, InterviewSession
        from app.domain.value_objects import Email, UserRole, InterviewType, SessionStatus
        from uuid import uuid4
        
        # User
        user = User(
            email=Email("test@example.com"),
            hashed_password="$2b$12$test",
            role=UserRole.CANDIDATE
        )
        assert user.can_take_interviews()
        
        # InterviewSession
        session = InterviewSession(
            user_id=uuid4(),
            interview_type=InterviewType.TECHNICAL,
            status=SessionStatus.PENDING
        )
        assert not session.is_in_progress()
        
        print("  ✅ Entities working correctly")
        return True
        
    except Exception as e:
        print(f"  ❌ Entity validation failed: {e}")
        return False


def validate_mappers():
    """Validate mappers work correctly."""
    print("✓ Validating mappers...")
    
    try:
        from app.domain.entities import User
        from app.domain.value_objects import Email, UserRole
        from app.infrastructure.database.mappers import UserMapper
        from uuid import uuid4
        
        # Create entity
        user = User(
            id=uuid4(),
            email=Email("test@example.com"),
            hashed_password="$2b$12$test",
            role=UserRole.CANDIDATE
        )
        
        # Convert to model
        model = UserMapper.to_model(user)
        assert model.email == "test@example.com"
        
        # Convert back to entity
        entity = UserMapper.to_entity(model)
        assert entity.id == user.id
        assert str(entity.email) == str(user.email)
        
        print("  ✅ Mappers working correctly")
        return True
        
    except Exception as e:
        print(f"  ❌ Mapper validation failed: {e}")
        return False


def validate_file_structure():
    """Validate file structure is correct."""
    print("✓ Validating file structure...")
    
    required_files = [
        # Domain - Value Objects
        "app/domain/value_objects/email.py",
        "app/domain/value_objects/score.py",
        "app/domain/value_objects/duration.py",
        
        # Domain - Entities
        "app/domain/entities/user.py",
        "app/domain/entities/interview_session.py",
        
        # Domain - Events
        "app/domain/events/base.py",
        "app/domain/events/user_events.py",
        
        # Domain - Exceptions
        "app/domain/exceptions/base.py",
        
        # Domain - Repositories
        "app/domain/repositories/user_repository.py",
        
        # Infrastructure - Mappers
        "app/infrastructure/database/mappers/user_mapper.py",
        
        # Infrastructure - Repositories
        "app/infrastructure/database/repositories/domain_user_repository.py",
    ]
    
    missing = []
    base_path = Path(__file__).parent.parent
    
    for file_path in required_files:
        full_path = base_path / file_path
        if not full_path.exists():
            missing.append(file_path)
    
    if missing:
        print(f"  ❌ Missing files:")
        for f in missing:
            print(f"     - {f}")
        return False
    
    print("  ✅ File structure correct")
    return True


def main():
    """Run all validations."""
    print("\n" + "="*60)
    print("Phase 3 Validation")
    print("="*60 + "\n")
    
    results = []
    
    results.append(("File Structure", validate_file_structure()))
    results.append(("Imports", validate_imports()))
    results.append(("Value Objects", validate_value_objects()))
    results.append(("Entities", validate_entities()))
    results.append(("Mappers", validate_mappers()))
    
    print("\n" + "="*60)
    print("Validation Summary")
    print("="*60 + "\n")
    
    for name, passed in results:
        status = "✅ PASS" if passed else "❌ FAIL"
        print(f"{name:.<40} {status}")
    
    all_passed = all(passed for _, passed in results)
    
    print("\n" + "="*60)
    if all_passed:
        print("✅ Phase 3 validation PASSED")
        print("="*60 + "\n")
        return 0
    else:
        print("❌ Phase 3 validation FAILED")
        print("="*60 + "\n")
        return 1


if __name__ == "__main__":
    sys.exit(main())
