#!/usr/bin/env python3
"""
Migration script to move existing JSON reports to database.

This script reads all JSON files from the processed/ directory and inserts them
into the new reports table in the database.
"""

import asyncio
import json
import logging
from pathlib import Path
from typing import Dict, Any

# Add the backend directory to the Python path
import sys
sys.path.append(str(Path(__file__).parent.parent))

from app.config import settings
from database.connection import init_db
from database.service import DatabaseService

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def migrate_json_reports():
    """Migrate existing JSON reports to database."""
    
    logger.info("Starting report migration to database...")
    
    # Initialize database connection
    await init_db()
    
    processed_dir = settings.processed_dir
    if not processed_dir.exists():
        logger.warning(f"Processed directory does not exist: {processed_dir}")
        return
    
    json_files = list(processed_dir.glob("*.json"))
    if not json_files:
        logger.info("No JSON files found to migrate")
        return
    
    logger.info(f"Found {len(json_files)} JSON files to migrate")
    
    migrated_count = 0
    failed_count = 0
    
    for json_file in json_files:
        try:
            logger.info(f"Migrating: {json_file.name}")
            
            # Read JSON file
            with open(json_file, 'r') as f:
                report_data = json.load(f)
            
            # Ensure report has an ID
            metadata = report_data.get("_metadata", {})
            if not metadata.get("report_id"):
                # Use filename as report ID
                report_id = json_file.stem
                if "_metadata" not in report_data:
                    report_data["_metadata"] = {}
                report_data["_metadata"]["report_id"] = report_id
                logger.info(f"Added missing report_id: {report_id}")
            
            # Save to database
            db_report_id = await DatabaseService.save_report(report_data)
            
            if db_report_id:
                migrated_count += 1
                logger.info(f"Successfully migrated report: {db_report_id}")
            else:
                failed_count += 1
                logger.error(f"Failed to migrate report from {json_file.name}")
                
        except Exception as e:
            failed_count += 1
            logger.error(f"Error migrating {json_file.name}: {str(e)}")
            continue
    
    logger.info(f"Migration completed: {migrated_count} successful, {failed_count} failed")


async def verify_migration():
    """Verify that reports were migrated correctly."""
    
    logger.info("Verifying migration...")
    
    # Get reports from database
    db_reports = await DatabaseService.list_reports(limit=1000)
    
    # Get JSON files count
    processed_dir = settings.processed_dir
    json_files = list(processed_dir.glob("*.json"))
    
    logger.info(f"Database reports: {len(db_reports)}")
    logger.info(f"JSON files: {len(json_files)}")
    
    if len(db_reports) == len(json_files):
        logger.info("✅ Migration verification successful - counts match")
    else:
        logger.warning("⚠️ Migration verification failed - counts don't match")
    
    # Show sample of migrated reports
    if db_reports:
        logger.info("Sample migrated reports:")
        for i, report in enumerate(db_reports[:3]):
            logger.info(f"  {i+1}. {report['filename']} - {report['patient_name']} - {report['upload_timestamp']}")


async def main():
    """Main migration function."""
    try:
        await migrate_json_reports()
        await verify_migration()
        logger.info("Migration script completed successfully")
    except Exception as e:
        logger.error(f"Migration script failed: {str(e)}")
        raise


if __name__ == "__main__":
    asyncio.run(main())