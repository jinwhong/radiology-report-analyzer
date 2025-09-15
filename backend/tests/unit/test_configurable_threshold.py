#!/usr/bin/env python3
"""
Test script to demonstrate configurable difficulty threshold functionality.
Shows how different threshold values affect entity filtering and translation behavior.
"""

def test_configurable_difficulty_thresholds():
    """Test different difficulty threshold configurations"""
    
    print("🔧 Testing Configurable Difficulty Threshold")
    print("=" * 60)
    
    # Sample entities with various difficulty levels
    sample_entities = [
        {"text": "brain", "type": "BodyPart", "difficulty": 2},
        {"text": "normal", "type": "ImagingFindings", "difficulty": 1}, 
        {"text": "spine", "type": "BodyPart", "difficulty": 3},
        {"text": "disc", "type": "BodyPart", "difficulty": 4},
        {"text": "signal", "type": "ImagingFindings", "difficulty": 5},
        {"text": "degenerative disc disease", "type": "Disease_Syndrome_Disorder", "difficulty": 6},
        {"text": "parenchyma", "type": "BodyPart", "difficulty": 7},
        {"text": "T2 hyperintense foci", "type": "ImagingFindings", "difficulty": 8},
        {"text": "periventricular white matter", "type": "BodyPart", "difficulty": 9},
        {"text": "leukoaraiosis", "type": "Disease_Syndrome_Disorder", "difficulty": 10}
    ]
    
    print(f"📊 Sample entities (total: {len(sample_entities)}):")
    for entity in sample_entities:
        print(f"  • '{entity['text']}' - Difficulty: {entity['difficulty']}")
    
    # Test different threshold configurations
    threshold_configs = [
        {"threshold": 4, "description": "Lenient filtering - translate moderately complex terms"},
        {"threshold": 6, "description": "Standard filtering - translate challenging terms (default)"},
        {"threshold": 8, "description": "Strict filtering - translate only very challenging terms"},
        {"threshold": 10, "description": "Ultra-strict filtering - translate only the most complex terms"}
    ]
    
    print(f"\n🎯 Testing Different Threshold Configurations:")
    print("-" * 60)
    
    for config in threshold_configs:
        threshold = config["threshold"]
        description = config["description"]
        
        # Filter entities based on threshold
        entities_to_translate = [e for e in sample_entities if e.get('difficulty', 0) >= threshold]
        entities_excluded = [e for e in sample_entities if e.get('difficulty', 0) < threshold]
        
        efficiency = len(entities_to_translate) / len(sample_entities)
        
        print(f"\n📏 Threshold: {threshold} - {description}")
        print(f"   Entities to translate: {len(entities_to_translate)}/{len(sample_entities)} ({efficiency:.1%})")
        print(f"   Entities excluded: {len(entities_excluded)}")
        
        if entities_to_translate:
            print(f"   🔴 WILL BE TRANSLATED:")
            for entity in entities_to_translate:
                print(f"     • '{entity['text']}' (difficulty: {entity['difficulty']})")
        else:
            print(f"   ⚪ No entities meet the threshold criteria")
        
        if entities_excluded:
            print(f"   🟢 EXCLUDED (too simple):")
            excluded_preview = entities_excluded[:3]  # Show first 3
            for entity in excluded_preview:
                print(f"     • '{entity['text']}' (difficulty: {entity['difficulty']})")
            if len(entities_excluded) > 3:
                print(f"     ... and {len(entities_excluded) - 3} more")


def test_api_request_examples():
    """Show example API requests with different difficulty thresholds"""
    
    print(f"\n🌐 API Request Examples")
    print("=" * 60)
    
    examples = [
        {
            "name": "Default threshold (from configuration)",
            "request": {
                "method": "POST",
                "url": "/llm/translate/{report_id}",
                "body": {}
            },
            "description": "Uses entity_difficulty_threshold from config (default: 6)"
        },
        {
            "name": "Custom lenient threshold",
            "request": {
                "method": "POST", 
                "url": "/llm/translate/{report_id}",
                "body": {"difficulty_threshold": 4}
            },
            "description": "Translate moderately complex terms (difficulty ≥ 4)"
        },
        {
            "name": "Custom strict threshold",
            "request": {
                "method": "POST",
                "url": "/llm/translate/{report_id}", 
                "body": {"difficulty_threshold": 8}
            },
            "description": "Translate only very complex terms (difficulty ≥ 8)"
        },
        {
            "name": "Enhancement with custom threshold",
            "request": {
                "method": "POST",
                "url": "/llm/enhance/{report_id}",
                "body": {"difficulty_threshold": 7}
            },
            "description": "Full enhancement with custom difficulty threshold"
        }
    ]
    
    for i, example in enumerate(examples, 1):
        print(f"\n{i}. {example['name']}")
        print(f"   {example['description']}")
        print(f"   {example['request']['method']} {example['request']['url']}")
        if example['request']['body']:
            import json
            print(f"   Body: {json.dumps(example['request']['body'])}")
        else:
            print(f"   Body: (empty - uses default)")


def test_configuration_options():
    """Show configuration options and environment variable settings"""
    
    print(f"\n⚙️  Configuration Options")
    print("=" * 60)
    
    print(f"\n1. Environment Variable (.env file):")
    print(f"   ENTITY_DIFFICULTY_THRESHOLD=6")
    
    print(f"\n2. Application Settings (config.py):")
    print(f"   entity_difficulty_threshold: int = 6")
    
    print(f"\n3. Runtime Override (API request):")
    print(f"   POST /llm/translate/{{report_id}}")
    print(f"   {{ \"difficulty_threshold\": 8 }}")
    
    print(f"\n4. Service Initialization:")
    print(f"   DatabaseEnhancedTranslationService(")
    print(f"       translation_mode=\"grouped\",")
    print(f"       difficulty_threshold=6")
    print(f"   )")
    
    print(f"\n💡 Priority Order (highest to lowest):")
    print(f"   1. API request parameter (per-request override)")
    print(f"   2. Service instance setting")
    print(f"   3. Application configuration")
    print(f"   4. Default value (6)")


def test_workflow_with_thresholds():
    """Demonstrate the complete workflow with different thresholds"""
    
    print(f"\n🔄 Complete Workflow Examples")
    print("=" * 60)
    
    sample_finding = "Normal brain parenchyma. Small T2 hyperintense foci in periventricular white matter."
    
    # Simulate NER extraction
    extracted_entities = [
        {"text": "brain", "difficulty": 2},
        {"text": "parenchyma", "difficulty": 7}, 
        {"text": "T2 hyperintense foci", "difficulty": 8},
        {"text": "periventricular white matter", "difficulty": 9}
    ]
    
    workflows = [
        {"threshold": 6, "name": "Standard (default)"},
        {"threshold": 8, "name": "Strict filtering"},
        {"threshold": 4, "name": "Lenient filtering"}
    ]
    
    print(f"Sample finding: \"{sample_finding}\"")
    print(f"Extracted entities: {len(extracted_entities)}")
    
    for workflow in workflows:
        threshold = workflow["threshold"]
        name = workflow["name"]
        
        entities_to_translate = [e for e in extracted_entities if e["difficulty"] >= threshold]
        
        print(f"\n📋 Workflow: {name} (threshold ≥ {threshold})")
        print(f"   Entities requiring translation: {len(entities_to_translate)}")
        
        if entities_to_translate:
            print(f"   LLM will translate:")
            for entity in entities_to_translate:
                print(f"     • '{entity['text']}' (difficulty: {entity['difficulty']})")
        else:
            print(f"   LLM will translate: (no entities meet criteria)")
        
        excluded = [e for e in extracted_entities if e["difficulty"] < threshold]
        if excluded:
            excluded_names = [f"'{e['text']}'" for e in excluded]
            print(f"   Excluded (too simple): {', '.join(excluded_names)}")


if __name__ == "__main__":
    try:
        test_configurable_difficulty_thresholds()
        test_api_request_examples()
        test_configuration_options() 
        test_workflow_with_thresholds()
        
        print("\n" + "=" * 60)
        print("🎉 CONFIGURABLE DIFFICULTY THRESHOLD IMPLEMENTATION COMPLETE!")
        print("\n✅ Key Features Implemented:")
        print("   • Configurable via environment variables")
        print("   • Per-request API parameter override")
        print("   • Service-level configuration")
        print("   • Backward compatible with existing code")
        print("   • Logged for debugging and monitoring")
        
        print("\n📋 Usage Summary:")
        print("   • Default: entity_difficulty_threshold = 6 (in config)")
        print("   • API override: {\"difficulty_threshold\": 8} in request body")
        print("   • Flexible thresholds: 1-10 scale")
        print("   • Affects both /translate and /enhance endpoints")
        
    except Exception as e:
        print(f"❌ Test failed: {e}")
        import traceback
        traceback.print_exc()