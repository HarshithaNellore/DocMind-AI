from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from auth.models import Base, User, Document, ChatSession, ChatMessage
from config.settings import MYSQL_URL
import bcrypt
from datetime import datetime, timezone
from utils.logger import get_logger

logger = get_logger(__name__)

# Create the SQLAlchemy engine
try:
    engine = create_engine(MYSQL_URL, pool_pre_ping=True, pool_recycle=1800, hide_parameters=True)
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
except Exception as e:
    logger.error(f"Failed to initialize database engine: {e}")
    # Fallback to sqlite if mysql is not available during dev/testing if needed, but we rely on MySQL
    # Just let it crash if DB is down.
    raise

def init_db():
    """Creates all tables in the database if they don't exist."""
    try:
        Base.metadata.create_all(bind=engine)
        logger.info("Database tables initialized successfully.")
    except Exception as e:
        logger.error(f"Error initializing database tables: {e}")
        raise

def get_db():
    """Dependency for getting a DB session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def create_user(db, username: str, email: str, password: str) -> User:
    """Creates a new user with a hashed password."""
    salt = bcrypt.gensalt()
    hashed_password = bcrypt.hashpw(password.encode('utf-8'), salt).decode('utf-8')
    
    new_user = User(
        username=username,
        email=email,
        password_hash=hashed_password
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return new_user

def authenticate_user(db, username: str, password: str) -> User:
    """Authenticates a user and updates last_login."""
    user = db.query(User).filter(User.username == username).first()
    if not user:
        return None
        
    if bcrypt.checkpw(password.encode('utf-8'), user.password_hash.encode('utf-8')):
        user.last_login = datetime.now(timezone.utc).replace(tzinfo=None)
        db.commit()
        return user
    return None

def authenticate_user_by_email(db, email: str, password: str) -> User | None:
    """Authenticates a user by email and updates last_login."""
    user = db.query(User).filter(User.email == email).first()
    if not user:
        return None

    if bcrypt.checkpw(password.encode('utf-8'), user.password_hash.encode('utf-8')):
        user.last_login = datetime.now(timezone.utc).replace(tzinfo=None)
        db.commit()
        db.refresh(user)
        return user
    return None

def get_user_by_id(db, user_id: int) -> User | None:
    return db.query(User).filter(User.id == user_id).first()

def get_user_by_username(db, username: str) -> User:
    return db.query(User).filter(User.username == username).first()

def get_user_by_email(db, email: str) -> User:
    return db.query(User).filter(User.email == email).first()
