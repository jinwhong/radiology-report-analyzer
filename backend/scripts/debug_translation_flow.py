#!/usr/bin/env python3
"""
Debug script to trace the complete translation flow and identify where
translations might not be getting saved to the database.
"""

import asyncio
import sys
import logging
from pathlib import Path

# Add the backend directory to the Python path
sys.path.insert(0, str(Path(__file__).parent.parent))

from services.llm.enhanced_translation import DatabaseEnhancedTranslationService
from database.service import DatabaseService
from database.connection import get_session, init_db
from database.models import Entity, Translation
from sqlalchemy import select


async def debug_translation_flow():
    """Debug the complete translation flow step by step."""
    print("🔍 DEBUGGING TRANSLATION FLOW")
    print("=" * 60)
    
    # Configure logging to see detailed flow
    logging.basicConfig(level=logging.DEBUG)
    logger = logging.getLogger(__name__)
    
    # Sample findings with medical terms that should trigger translation
    test_findings = {
        "Brain": [
            {
                "description": "There is mild cerebral edema with T2 hyperintensity in the periventricular region.",
                "context": "Findings suggest possible chronic microvascular changes."
            }
        ]
    }
    
    print("📝 Test findings:")
    for body_part, findings in test_findings.items():
        for finding in findings:
            print(f"   {finding['description']}")
    print()
    
    # Initialize database
    await init_db()
    
    # Check initial state
    async with get_session() as session:
        initial_entity_count = len((await session.execute(select(Entity))).scalars().all())
        initial_translation_count = len((await session.execute(select(Translation))).scalars().all())
    
    print(f"📊 Initial state: {initial_entity_count} entities, {initial_translation_count} translations")
    print()
    
    # Initialize the translation service
    translation_service = DatabaseEnhancedTranslationService(
        translation_mode="grouped",
        difficulty_threshold=6
    )
    
    print("🔄 Step 1: Building translation context")
    print("-" * 40)
    
    # Manually build context to see what entities are extracted
    context = await translation_service._build_context_with_cache(test_findings, 6)
    
    print(f"   Entities total: {context.entities_total}")
    print(f"   Entities requiring translation: {len(context.entities_requiring_translation)}")
    print(f"   Existing translations: {len(context.existing_translations)}")
    
    if context.entities:
        print("   Extracted entities:")
        for entity in context.entities[:5]:  # Show first 5
            print(f"      {entity['text']} ({entity['type']}, difficulty: {entity.get('difficulty', 'unknown')})")
    
    if context.entities_requiring_translation:
        print("   Entities requiring translation (difficulty >= 6):")
        for entity in context.entities_requiring_translation:
            print(f"      {entity['text']} ({entity['type']}, difficulty: {entity.get('difficulty', 'unknown')})")
    print()
    
    print("🔄 Step 2: Performing LLM translation")
    print("-" * 40)
    
    try:
        result = await translation_service.translate_findings(test_findings)
        
        print(f"   Translation success: {result.success}")
        if result.success:
            print(f"   Provider used: {result.provider_used}")
            print(f"   New translations saved: {result.new_translations_saved}")
            
            if result.entity_translations:
                print(f"   Entity translations from LLM ({len(result.entity_translations)}):")
                for entity_text, translation in result.entity_translations.items():
                    print(f"      '{entity_text}' → '{translation}'")
            else:
                print("   ⚠️  No entity_translations in LLM response!")
        else:
            print(f"   ❌ Translation failed: {result.error_message}")
            return
            
    except Exception as e:
        print(f"   ❌ Translation exception: {e}")
        import traceback
        traceback.print_exc()
        return
    
    print()
    
    print("🔄 Step 3: Checking final database state")
    print("-" * 40)
    
    # Check final state
    async with get_session() as session:
        final_entity_count = len((await session.execute(select(Entity))).scalars().all())
        final_translation_count = len((await session.execute(select(Translation))).scalars().all())
        
        # Get recent entities with translations
        recent_stmt = select(Entity, Translation).outerjoin(
            Translation, Entity.id == Translation.entity_id
        ).order_by(Entity.updated_at.desc()).limit(5)
        recent_results = (await session.execute(recent_stmt)).fetchall()
    
    print(f"   Final state: {final_entity_count} entities, {final_translation_count} translations")
    print(f"   Entities added: {final_entity_count - initial_entity_count}")
    print(f"   Translations added: {final_translation_count - initial_translation_count}")
    
    if recent_results:
        print("   Recent entities:")
        for entity, translation in recent_results:
            trans_text = translation.translation if translation else "No translation"
            print(f"      {entity.text} ({entity.type}) → {trans_text}")
    print()
    
    print("📊 ANALYSIS")
    print("-" * 40)
    
    if result.success:
        if result.new_translations_saved > 0:
            print("✅ Translation flow is working correctly!")
            print(f"   {result.new_translations_saved} new translations were saved to database")
        elif result.entity_translations:
            print("⚠️  LLM provided translations but they weren't saved to database")
            print("   Possible causes:")
            print("   1. Entities already existed in database")
            print("   2. Error in save_translation_mappings method")
            print("   3. Entity types don't match between extraction and LLM response")
        else:
            print("⚠️  LLM didn't provide entity_translations in response")
            print("   This could be due to:")
            print("   1. LLM prompt not requesting entity_translations")
            print("   2. All entities were below difficulty threshold")
            print("   3. LLM response format issue")
    else:
        print("❌ Translation failed - check LLM configuration")


if __name__ == "__main__":
    asyncio.run(debug_translation_flow())