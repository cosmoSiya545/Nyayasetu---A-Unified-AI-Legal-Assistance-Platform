"""Seed the database with domains, curated legal information, portals and demo users.

Run from the backend/ directory:  python seed.py
Idempotent: it will not create duplicates on repeated runs.
"""
from app.auth.security import hash_password
from app.config import settings
from app.database import Base, SessionLocal, engine
from app.models.legal import LegalDomain, LegalInformation
from app.models.portal import Portal
from app.models.user import ROLE_ADMIN, ROLE_USER, User
from app.services.seed_data import DOMAINS, LEGAL_INFORMATION, PORTALS

# Ensure tables exist.
import app.models  # noqa: F401

Base.metadata.create_all(bind=engine)


def seed():
    db = SessionLocal()
    try:
        # Domains
        if db.query(LegalDomain).count() == 0:
            for d in DOMAINS:
                db.add(LegalDomain(**d))
            print(f"Seeded {len(DOMAINS)} legal domains.")

        # Legal information
        if db.query(LegalInformation).count() == 0:
            for item in LEGAL_INFORMATION:
                db.add(LegalInformation(**item))
            print(f"Seeded {len(LEGAL_INFORMATION)} legal-information entries.")

        # Portals
        if db.query(Portal).count() == 0:
            for p in PORTALS:
                db.add(Portal(**p))
            print(f"Seeded {len(PORTALS)} government portals.")

        # Admin user
        admin = db.query(User).filter(User.email == settings.SEED_ADMIN_EMAIL.lower()).first()
        if not admin:
            db.add(
                User(
                    name=settings.SEED_ADMIN_NAME,
                    email=settings.SEED_ADMIN_EMAIL.lower(),
                    password_hash=hash_password(settings.SEED_ADMIN_PASSWORD),
                    role=ROLE_ADMIN,
                )
            )
            print(f"Created admin user: {settings.SEED_ADMIN_EMAIL}")

        # Demo user
        demo = db.query(User).filter(User.email == settings.SEED_USER_EMAIL.lower()).first()
        if not demo:
            db.add(
                User(
                    name=settings.SEED_USER_NAME,
                    email=settings.SEED_USER_EMAIL.lower(),
                    password_hash=hash_password(settings.SEED_USER_PASSWORD),
                    role=ROLE_USER,
                )
            )
            print(f"Created demo user: {settings.SEED_USER_EMAIL}")

        db.commit()
        print("Seeding complete.")
    finally:
        db.close()


if __name__ == "__main__":
    seed()
