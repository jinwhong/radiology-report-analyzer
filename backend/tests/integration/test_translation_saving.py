#!/usr/bin/env python3
"""
Test script to verify that new translations are being saved to the database.
This test checks the complete flow from entity extraction to translation saving.
"""

import asyncio
import sys
import logging
from pathlib import Path

# Add the backend directory to the Python path
sys.path.insert(0, str(Path(__file__).parent))

from services.llm.enhanced_translation import DatabaseEnhancedTranslationService
from database.service import DatabaseService
from database.connection import get_session, init_db
from database.models import Entity, Translation
from sqlalchemy import select
from app.config import settings


async def test_translation_saving():
    """Test that new translations are properly saved to the database."""
    print("🧪 TESTING TRANSLATION SAVING TO DATABASE")
    print("=" * 60)
    
    # Configure logging to see what's happening
    logging.basicConfig(level=logging.DEBUG)
    logger = logging.getLogger(__name__)
    
    # Get settings to check configuration
    print(f"📊 Configuration: database_url={settings.database_url}")
    print(f"📊 Difficulty threshold: {settings.entity_difficulty_threshold}")
    print()
    
    # Sample findings that would generate entities needing translation
    test_findings = {
        "Brain": [
            {
                "description": "There is mild cerebral edema with periventricular T2 hyperintensity.",
                "context": "Findings suggest possible chronic microvascular changes."
            }
        ],
        "Chest": [
            {
                "description": "Bilateral pulmonary nodules with ground-glass opacities.",
                "context": "Multiple small nodules scattered throughout both lung fields."
            }
        ]
    }
    
    print("📝 Test findings:")
    for body_part, findings in test_findings.items():
        print(f"   {body_part}: {len(findings)} finding(s)")
        for i, finding in enumerate(findings, 1):
            print(f"      {i}. {finding['description']}")
    print()
    
    # Initialize the translation service
    translation_service = DatabaseEnhancedTranslationService(
        translation_mode="grouped",
        difficulty_threshold=6
    )
    
    print("🔄 Step 1: Initialize database and check initial state")
    print("-" * 40)
    
    # Initialize database
    await init_db()
    print("   Database initialized")
    
    # Check current translation count
    async with get_session() as session:
        entity_count_stmt = select(Entity)
        entity_result = await session.execute(entity_count_stmt)
        initial_entity_count = len(entity_result.scalars().all())
        
        translation_count_stmt = select(Translation)
        translation_result = await session.execute(translation_count_stmt)
        initial_translation_count = len(translation_result.scalars().all())
    
    print(f"   Initial entities in database: {initial_entity_count}")
    print(f"   Initial translations in database: {initial_translation_count}")
    print()
    
    print("🔄 Step 2: Perform translation")
    print("-" * 40)
    
    try:
        # Perform translation
        result = await translation_service.translate_findings(test_findings)
        
        print(f"   Translation success: {result.success}")
        if result.success:
            print(f"   Provider used: {result.provider_used}")
            print(f"   Entities total: {result.entities_total}")
            print(f"   Entities cached: {result.entities_cached}")
            print(f"   New translations saved: {result.new_translations_saved}")
            print(f"   Entity translations from LLM: {len(result.entity_translations) if result.entity_translations else 0}")
            
            if result.entity_translations:
                print("   Entity translations received from LLM:")
                for entity_text, translation in result.entity_translations.items():
                    print(f"      '{entity_text}' → '{translation}'")
        else:
            print(f"   Error: {result.error_message}")
            
    except Exception as e:
        print(f"   ❌ Translation failed with exception: {e}")
        import traceback
        traceback.print_exc()
        return
    
    print()
    
    print("🔄 Step 3: Check database state after translation")
    print("-" * 40)
    
    # Check final database state
    async with get_session() as session:
        entity_count_stmt = select(Entity)
        entity_result = await session.execute(entity_count_stmt)
        final_entity_count = len(entity_result.scalars().all())
        
        translation_count_stmt = select(Translation)
        translation_result = await session.execute(translation_count_stmt)
        final_translation_count = len(translation_result.scalars().all())
        
        # Get the latest entities with translations
        entities_with_translations = await session.execute(
            select(Entity, Translation)
            .outerjoin(Translation, Entity.id == Translation.entity_id)
            .order_by(Entity.updated_at.desc())
            .limit(10)
        )
        recent_entities = entities_with_translations.fetchall()
    
    print(f"   Final entities in database: {final_entity_count}")
    print(f"   Final translations in database: {final_translation_count}")
    print(f"   Entities added: {final_entity_count - initial_entity_count}")
    print(f"   Translations added: {final_translation_count - initial_translation_count}")
    print()
    
    print("🔄 Step 4: Show recent entities and translations")
    print("-" * 40)
    
    if recent_entities:
        print("   Recent entities with translations:")
        for entity, translation in recent_entities[:5]:  # Show top 5
            translation_text = translation.translation if translation else "No translation"
            print(f"      '{entity.text}' ({entity.type}, difficulty: {entity.base_difficulty}) → {translation_text}")
    else:
        print("   No entities found in database")
    
    print()
    
    print("🔄 Step 5: Verify specific entity translations in database")
    print("-" * 40)
    
    # Check if specific entity translations from LLM response exist in database
    if 'result' in locals() and result.success and result.entity_translations:
        print("   Entity translations from LLM response:")
        for entity_text, translation in result.entity_translations.items():
            print(f"      '{entity_text}' → '{translation}'")
            
            # Check if this specific translation exists in database
            async with get_session() as session:
                entity_stmt = select(Entity).where(Entity.text == entity_text)
                entity_result = await session.execute(entity_stmt)
                entity = entity_result.scalar_one_or_none()
                
                if entity:
                    translation_stmt = select(Translation).where(Translation.entity_id == entity.id)
                    translation_result = await session.execute(translation_stmt)
                    db_translation = translation_result.scalar_one_or_none()
                    
                    if db_translation:
                        print(f"         ✅ Found in database: '{db_translation.translation}'")
                    else:
                        print(f"         ❌ NOT found in database!")
                else:
                    print(f"         ❌ Entity not found in database!")
        print()
    
    print("📊 TRANSLATION SAVING TEST RESULTS")
    print("=" * 60)
    
    success = result.success if 'result' in locals() else False
    entities_added = final_entity_count - initial_entity_count
    translations_added = final_translation_count - initial_translation_count
    
    if success:
        print("✅ Translation process completed successfully")
        if entities_added > 0:
            print(f"✅ New entities added to database: {entities_added}")
        if translations_added > 0:
            print(f"✅ New translations added to database: {translations_added}")
            print("✅ Translation saving is working correctly!")
        else:
            print("⚠️  No new translations were saved - this could be normal if:")
            print("   • All entities already had translations")
            print("   • LLM didn't provide entity_translations in response")
            print("   • Entities were below difficulty threshold")
    else:
        print("❌ Translation process failed")
        print("   Check LLM configuration and API keys")
    
    if entities_added == 0 and translations_added == 0:
        print("\n🔍 DEBUG RECOMMENDATIONS:")
        print("   1. Check if LLM API keys are properly configured")
        print("   2. Verify that entity_translations are being returned by LLM")
        print("   3. Check if entities meet difficulty threshold")
        print("   4. Review logs for any database errors")
        print("   5. Check if the LLM API route is calling database update after translation")


if __name__ == "__main__":
    asyncio.run(test_translation_saving())