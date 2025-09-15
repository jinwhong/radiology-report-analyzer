#!/usr/bin/env python3
"""
Database reset script for the Radiology Report Analyzer.

This script completely resets the database by:
1. Removing the existing database file
2. Removing alembic version tracking
3. Running fresh migrations to recreate the database schema

Usage:
    python reset_database.py
    # OR via make command:
    make db-reset
"""

import asyncio
import os
import sys
import argparse
from pathlib import Path

# Add the backend directory to the Python path
backend_dir = Path(__file__).parent.parent
sys.path.insert(0, str(backend_dir))

from app.config import settings
from database.connection import init_db, close_db, _engine
from database.models import Base
from core.logging_utils import setup_structured_logging
import logging

# Setup logging
setup_structured_logging(log_level="INFO")
logger = logging.getLogger(__name__)


async def reset_database(force: bool = False):
    """
    Reset the database completely by removing existing data and recreating schema.
    
    Args:
        force: If True, skip all interactive prompts and proceed with reset
    """
    try:
        logger.info("🗃️  Starting database reset process...")
        
        # Step 1: Remove existing database file (for SQLite)
        if settings.database_url.startswith("sqlite://"):
            db_path = settings.database_url.replace("sqlite:///", "").replace("sqlite://", "")
            if not db_path.startswith("/"):
                # Relative path - make it relative to backend directory
                db_path = backend_dir / db_path
            else:
                db_path = Path(db_path)
            
            if db_path.exists():
                logger.info(f"🗑️  Removing existing database file: {db_path}")
                db_path.unlink()
            else:
                logger.info("ℹ️  No existing database file found")
        
        # Step 2: Remove Alembic version table tracking
        alembic_dir = backend_dir / "alembic"
        if alembic_dir.exists():
            logger.info("🔧 Alembic migrations directory found")
        
        # Step 3: Initialize database connection and create tables
        logger.info("🏗️  Creating fresh database with current schema...")
        await init_db()
        logger.info("✅ Database tables created successfully")
        
        # Step 4: Clean up processed reports and uploads (optional)
        processed_dir = backend_dir / "processed"
        uploads_dir = backend_dir / "uploads"
        
        if processed_dir.exists():
            processed_files = list(processed_dir.glob("*.json"))
            if processed_files:
                logger.info(f"🧹 Found {len(processed_files)} processed report files")
                if force:
                    for file in processed_files:
                        file.unlink()
                    logger.info("✅ Processed reports removed (force mode)")
                else:
                    choice = input("🤔 Do you want to remove processed reports? (y/N): ").strip().lower()
                    if choice in ('y', 'yes'):
                        for file in processed_files:
                            file.unlink()
                        logger.info("✅ Processed reports removed")
                    else:
                        logger.info("ℹ️  Keeping processed reports")
        
        if uploads_dir.exists():
            upload_files = list(uploads_dir.glob("*.pdf"))
            if upload_files:
                logger.info(f"🧹 Found {len(upload_files)} uploaded PDF files")
                if force:
                    for file in upload_files:
                        file.unlink()
                    logger.info("✅ Uploaded PDFs removed (force mode)")
                else:
                    choice = input("🤔 Do you want to remove uploaded PDFs? (y/N): ").strip().lower()
                    if choice in ('y', 'yes'):
                        for file in upload_files:
                            file.unlink()
                        logger.info("✅ Uploaded PDFs removed")
                    else:
                        logger.info("ℹ️  Keeping uploaded PDFs")
        
        await close_db()
        logger.info("🎉 Database reset completed successfully!")
        logger.info("")
        logger.info("🚀 Next steps:")
        logger.info("   1. Start the backend server: make backend-run")
        logger.info("   2. Upload PDFs through the frontend")
        logger.info("   3. The database will be populated as you use the system")
        
    except Exception as e:
        logger.error(f"❌ Database reset failed: {e}", exc_info=True)
        sys.exit(1)


def main():
    """Main entry point for the database reset script."""
    parser = argparse.ArgumentParser(description="Reset the database completely")
    parser.add_argument("--force", action="store_true", 
                       help="Skip confirmation prompts and proceed with reset")
    args = parser.parse_args()
    
    print("🗃️  Radiology Report Analyzer - Database Reset")
    print("=" * 50)
    print("")
    
    if not args.force:
        print("⚠️  WARNING: This will completely reset your database!")
        print("   • All entities and translations will be lost")
        print("   • All database tables will be recreated")
        print("   • You may optionally remove processed reports and uploads")
        print("")
        
        # Confirm the reset
        choice = input("🤔 Are you sure you want to reset the database? (y/N): ").strip().lower()
        if choice not in ('y', 'yes'):
            print("ℹ️  Database reset cancelled")
            return
        
        print("")
        print("🔄 Proceeding with database reset...")
        print("")
    else:
        print("🔄 Force mode enabled - proceeding with database reset...")
        print("")
    
    # Run the async reset function
    asyncio.run(reset_database(force=args.force))


if __name__ == "__main__":
    main()