#!/usr/bin/env python3
"""
Simple test to verify that the translation database update fix is working.
This test simulates the flow that should now save translations to the database.
"""

import asyncio
import sys
from pathlib import Path

# Add the backend directory to the Python path
sys.path.insert(0, str(Path(__file__).parent))

from database.service import DatabaseService


async def test_database_service():
    """Test that the DatabaseService.update_entity_translations method works."""
    print("🧪 TESTING DATABASE SERVICE - update_entity_translations")
    print("=" * 60)
    
    # Sample entity translations that would come from LLM
    sample_entity_translations = {
        "cerebral edema": "brain swelling",
        "periventricular": "around the brain's fluid spaces",
        "T2 hyperintensity": "bright areas on T2 MRI scan"
    }
    
    print("📝 Testing with sample entity translations:")
    for entity, translation in sample_entity_translations.items():
        print(f"   '{entity}' → '{translation}'")
    print()
    
    try:
        # Test the method that should be called by the API
        result = await DatabaseService.update_entity_translations(sample_entity_translations)
        
        print("📊 Database update result:")
        print(f"   Success: {result.get('success', False)}")
        print(f"   Entities updated: {result.get('entities_updated', 0)}")
        print(f"   Entities created: {result.get('entities_created', 0)}")
        print(f"   Total processed: {result.get('total_processed', 0)}")
        print(f"   Errors: {len(result.get('errors', []))}")
        
        if result.get('errors'):
            print("   Error details:")
            for error in result['errors'][:3]:  # Show first 3 errors
                print(f"      - {error}")
        
        if result.get('success') and result.get('total_processed', 0) > 0:
            print("\n✅ Database service is working correctly!")
            print("   The fix should now save translations from LLM to database.")
        else:
            print("\n⚠️  Database service completed but no entities were processed.")
            print("   This may be due to entity extraction or other issues.")
            
    except Exception as e:
        print(f"\n❌ Database service failed: {e}")
        import traceback
        traceback.print_exc()
        
    print("\n" + "=" * 60)
    print("TEST COMPLETED")


if __name__ == "__main__":
    asyncio.run(test_database_service())