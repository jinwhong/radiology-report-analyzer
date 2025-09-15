#!/usr/bin/env python3
"""
Populate test entities and translations for testing the dashboard
"""

import asyncio
import sys
from pathlib import Path

# Add the backend directory to the path
sys.path.append(str(Path(__file__).parent.parent))

from database.connection import get_session, is_database_configured
from database.models import Entity, Translation
from services.ner.schemas import EntityType
from sqlalchemy import select
from uuid import uuid4
from datetime import datetime

async def populate_test_data():
    """Populate the database with test entities and translations"""
    
    if not is_database_configured():
        print("Database not configured!")
        return
    
    # Test entities data
    test_entities = [
        {"text": "Brain", "type": "BodyPart", "difficulty": 2},
        {"text": "Pneumonia", "type": "Disease_Syndrome_Disorder", "difficulty": 6},
        {"text": "CT Scan", "type": "ImagingTest", "difficulty": 4},
        {"text": "Left ventricle", "type": "BodyPart", "difficulty": 7},
        {"text": "Hemorrhage", "type": "ImagingFindings", "difficulty": 8},
        {"text": "Liver", "type": "BodyPart", "difficulty": 3},
        {"text": "Edema", "type": "ImagingFindings", "difficulty": 5},
        {"text": "MRI", "type": "ImagingTest", "difficulty": 3},
        {"text": "Fracture", "type": "ImagingFindings", "difficulty": 4},
        {"text": "Coronary artery", "type": "BodyPart", "difficulty": 8},
    ]
    
    # Test translations
    test_translations = [
        {"entity_text": "Brain", "translation": "The brain is the control center of your body, like a computer that runs everything.", "context": "General explanation"},
        {"entity_text": "Pneumonia", "translation": "Pneumonia means your lungs have an infection that makes them inflamed and filled with fluid.", "context": "Lung infection"},
        {"entity_text": "CT Scan", "translation": "A CT scan takes detailed pictures of the inside of your body using X-rays and a computer.", "context": "Imaging procedure"},
        {"entity_text": "Hemorrhage", "translation": "Hemorrhage means bleeding inside your body where it shouldn't be happening.", "context": "Bleeding explanation"},
        {"entity_text": "Edema", "translation": "Edema means swelling caused by extra fluid trapped in your body's tissues.", "context": "Swelling explanation"},
    ]
    
    async with get_session() as session:
        try:
            # Check if we already have entities
            stmt = select(Entity)
            result = await session.execute(stmt)
            existing_entities = result.scalars().all()
            
            if existing_entities:
                print(f"Database already has {len(existing_entities)} entities. Skipping population.")
                return
            
            print("Populating test entities...")
            
            # Create entities
            entity_map = {}
            for entity_data in test_entities:
                entity = Entity(
                    id=uuid4(),
                    text=entity_data["text"],
                    type=entity_data["type"],
                    base_difficulty=entity_data["difficulty"],
                    occurrence_count=1,
                    created_at=datetime.now(),
                    updated_at=datetime.now()
                )
                session.add(entity)
                entity_map[entity_data["text"]] = entity
                print(f"  Added entity: {entity.text} ({entity.type})")
            
            # Create translations
            for trans_data in test_translations:
                entity = entity_map.get(trans_data["entity_text"])
                if entity:
                    translation = Translation(
                        id=uuid4(),
                        entity_id=entity.id,
                        translation=trans_data["translation"],
                        context_notes=trans_data["context"],
                        usage_count=1,
                        created_at=datetime.now(),
                        updated_at=datetime.now()
                    )
                    session.add(translation)
                    print(f"  Added translation for: {entity.text}")
            
            await session.commit()
            print(f"\nSuccessfully populated {len(test_entities)} entities and {len(test_translations)} translations!")
            
        except Exception as e:
            await session.rollback()
            print(f"Error populating data: {e}")
            raise

if __name__ == "__main__":
    asyncio.run(populate_test_data())