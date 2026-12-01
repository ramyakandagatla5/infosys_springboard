import os
os.environ["DISABLE_SQLALCHEMY_CEXT"] = "1"
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

# Load environment variables from .env file
load_dotenv()

if os.getenv("TESTING") == "true":
    DATABASE_URL = os.getenv("TEST_DATABASE_URL", "sqlite:///./test_career.db")
else:
    DATABASE_URL = os.getenv(
        "DATABASE_URL",
        "postgresql://postgres:postgres@localhost:5432/ai_career_companion"
    )

# Standardize postgres driver URL if needed
if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql://", 1)

def _sanitize_db_url(url: str) -> str:
    """Safely handle passwords that contain special characters like '@' without editing .env."""
    from urllib.parse import quote_plus
    if not url.startswith("postgresql://") and not url.startswith("postgresql+"):
        return url
    try:
        prefix, rest = url.split("://", 1)
        if "@" in rest:
            user_pass, host_db = rest.rsplit("@", 1)
            if ":" in user_pass:
                user, password = user_pass.split(":", 1)
                return f"{prefix}://{user}:{quote_plus(password)}@{host_db}"
    except Exception:
        pass
    return url

DATABASE_URL = _sanitize_db_url(DATABASE_URL)

def _init_engine(url: str):
    connect_args = {}
    if url.startswith("sqlite"):
        connect_args["check_same_thread"] = False
    return create_engine(
        url,
        connect_args=connect_args,
        pool_pre_ping=True if not url.startswith("sqlite") else False
    )

try:
    engine = _init_engine(DATABASE_URL)
    # Test connection if not SQLite
    if not DATABASE_URL.startswith("sqlite"):
        with engine.connect() as conn:
            pass
except Exception as exc:
    print(f"[DATABASE NOTICE] Unable to connect to configured DATABASE_URL ({exc}). Falling back to persistent local database './career_companion_dev.db'. To use PostgreSQL, update your password/database in .env.")
    DATABASE_URL = "sqlite:///./career_companion_dev.db"
    engine = _init_engine(DATABASE_URL)

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
    expire_on_commit=False
)

Base = declarative_base()


def get_engine():
    """Return configured SQLAlchemy engine."""
    return engine


def get_db():
    """FastAPI database session dependency."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def create_tables():
    """Create all configured database tables and seed internships if empty."""
    Base.metadata.create_all(bind=engine)
    # Safely add username column to existing users table without dropping data
    try:
        from sqlalchemy import text
        with engine.begin() as conn:
            if DATABASE_URL.startswith("sqlite"):
                cols = [row[1] for row in conn.execute(text("PRAGMA table_info(users)")).fetchall()]
                if "username" not in cols:
                    conn.execute(text("ALTER TABLE users ADD COLUMN username VARCHAR(80)"))
            else:
                conn.execute(text("ALTER TABLE users ADD COLUMN IF NOT EXISTS username VARCHAR(80)"))
                conn.execute(text("CREATE UNIQUE INDEX IF NOT EXISTS ix_users_username ON users (username)"))
    except Exception as mig_err:
        print(f"[MIGRATION NOTICE] {mig_err}")

    try:
        from app.models import Internship
        import json
        db = SessionLocal()
        try:
            # Seed synthetic internships if table is empty
            if db.query(Internship).count() == 0:
                json_path = os.path.join(os.getcwd(), "data", "internships.json")
                if os.path.exists(json_path):
                    with open(json_path, "r", encoding="utf-8") as f:
                        records = json.load(f)
                    for item in records:
                        intern = Internship(
                            company_name=item.get("company_name", "Tech Company"),
                            role=item.get("internship_title", "Software Intern"),
                            description=item.get("description", ""),
                            required_skills=item.get("required_skills", []),
                            preferred_skills=item.get("preferred_skills", []),
                            location=item.get("location", "Remote"),
                            work_mode=item.get("work_mode", "Remote"),
                            duration=item.get("duration", "3-6 Months"),
                            stipend=item.get("stipend", "Competitive"),
                            education_requirements=item.get("education_requirements", ""),
                            experience_requirements=item.get("experience_requirements", ""),
                            is_sample_data=True
                        )
                        db.add(intern)
                    db.commit()
        except Exception as e:
            print(f"[SEED ERROR] {e}")
            db.rollback()
        finally:
            db.close()
    except Exception:
        pass

