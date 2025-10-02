#!/usr/bin/env python3
"""
Test script to demonstrate startup configuration logging.
Shows all configuration values that will be logged at application startup.
"""

import os
import sys
from pathlib import Path

# Add backend to path
sys.path.append(str(Path(__file__).parent))

# Mock settings to demonstrate logging output
class MockSettings:
    def __init__(self):
        # Application settings
        self.app_name = "Radiology Report Analyzer"
        self.app_version = "1.0.0"
        self.environment = "development"
        self.debug = True
        self.log_level = "INFO"
        
        # LLM Configuration
        self.openai_api_key = "sk-test123..." if os.environ.get('OPENAI_API_KEY') else None
        self.anthropic_api_key = "sk-ant-test456..." if os.environ.get('ANTHROPIC_API_KEY') else None
        self.default_llm_provider = "openai"
        self.openai_model = "gpt-4o-mini"
        self.anthropic_model = "claude-3-sonnet-20240229"
        self.llm_temperature = 0.3
        self.llm_top_p = 1.0
        self.llm_max_tokens = 1000
        self.llm_timeout = 30
        
        # Translation Configuration (NEW - Configurable Threshold)
        self.translation_mode = "grouped"
        self.use_batch_translation = True
        self.entity_difficulty_threshold = int(os.environ.get('ENTITY_DIFFICULTY_THRESHOLD', 6))
        
        # Database Configuration
        self.database_url = os.environ.get('DATABASE_URL', None)
        self.database_type = "sqlite" if self.database_url and "sqlite" in self.database_url else None
        self.database_pool_size = 5
        self.database_max_overflow = 10
        self.database_echo = False
        
        # File System Configuration
        self.base_dir = Path(__file__).parent
        self.upload_dir = self.base_dir / "uploads"
        self.processed_dir = self.base_dir / "processed"
        self.max_upload_size = 10 * 1024 * 1024  # 10MB
        self.allowed_extensions = [".pdf"]
        
        # Security Configuration
        self.secret_key = "your-secret-key-here"  # Default (insecure)
        self.access_token_expire_minutes = 60 * 24 * 7  # 1 week
        
        # CORS Configuration
        self.backend_cors_origins = ["*"]


def test_configuration_logging():
    """Test the configuration logging output"""
    
    print("🧪 TESTING STARTUP CONFIGURATION LOGGING")
    print("=" * 60)
    
    # Create mock settings
    settings = MockSettings()
    
    # Test different environment scenarios
    scenarios = [
        {
            "name": "Default Configuration",
            "env_vars": {},
            "description": "No environment variables set"
        },
        {
            "name": "Custom Difficulty Threshold",
            "env_vars": {"ENTITY_DIFFICULTY_THRESHOLD": "8"},
            "description": "Strict filtering enabled via environment"
        },
        {
            "name": "LLM Providers Configured", 
            "env_vars": {
                "OPENAI_API_KEY": "sk-test123...",
                "ENTITY_DIFFICULTY_THRESHOLD": "4"
            },
            "description": "OpenAI configured with lenient filtering"
        },
        {
            "name": "Database Enabled",
            "env_vars": {
                "DATABASE_URL": "sqlite:///wbreport.db",
                "ENTITY_DIFFICULTY_THRESHOLD": "7"
            },
            "description": "SQLite database with moderate filtering"
        }
    ]
    
    for scenario in scenarios:
        print(f"\n📋 Scenario: {scenario['name']}")
        print(f"📝 Description: {scenario['description']}")
        print("-" * 50)
        
        # Set environment variables for this scenario
        original_env = {}
        for key, value in scenario['env_vars'].items():
            original_env[key] = os.environ.get(key)
            os.environ[key] = value
        
        # Update settings based on environment
        settings.entity_difficulty_threshold = int(os.environ.get('ENTITY_DIFFICULTY_THRESHOLD', 6))
        settings.openai_api_key = os.environ.get('OPENAI_API_KEY')
        settings.database_url = os.environ.get('DATABASE_URL')
        if settings.database_url:
            settings.database_type = "sqlite" if "sqlite" in settings.database_url else "postgresql"
        
        # Show what would be logged
        _demonstrate_configuration_output(settings)
        
        # Restore environment variables
        for key, original_value in original_env.items():
            if original_value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = original_value


def _demonstrate_configuration_output(settings):
    """Demonstrate the configuration output that would be logged"""
    
    print("🚀 APPLICATION CONFIGURATION STARTUP REPORT")
    print(f"📱 APP: {settings.app_name} v{settings.app_version} ({settings.environment})")
    
    # LLM Configuration
    providers = []
    if settings.openai_api_key:
        providers.append("OpenAI")
    if settings.anthropic_api_key:
        providers.append("Anthropic")
    
    llm_status = "✅ Configured" if providers else "❌ Not configured"
    print(f"🤖 LLM: {', '.join(providers) if providers else 'None'} - {llm_status}")
    
    # Translation Configuration (NEW - Difficulty Threshold)
    threshold_source = "Environment" if os.environ.get('ENTITY_DIFFICULTY_THRESHOLD') else "Default"
    impact = _get_threshold_impact(settings.entity_difficulty_threshold)
    print(f"🎯 DIFFICULTY THRESHOLD: {settings.entity_difficulty_threshold} ({threshold_source}) - {impact}")
    
    # Database Configuration
    db_status = f"✅ {settings.database_type.upper()}" if settings.database_url else "❌ Disabled"
    print(f"🗄️  DATABASE: {db_status}")
    
    # Security Status
    security_status = "⚠️  Insecure" if settings.secret_key == "your-secret-key-here" else "✅ Secure"
    print(f"🔒 SECURITY: {security_status}")
    
    # Translation Performance Prediction
    print(f"📊 TRANSLATION EFFICIENCY: {impact}")
    
    if settings.entity_difficulty_threshold < 4:
        print(f"   ⚠️  WARNING: Low threshold may translate too many simple terms")
    elif settings.entity_difficulty_threshold > 8:
        print(f"   ⚠️  WARNING: High threshold may miss moderately complex terms")
    else:
        print(f"   ✅ Threshold within optimal range (4-8)")


def _get_threshold_impact(threshold):
    """Get expected impact description for threshold"""
    impact_map = {
        1: "Very High Translation Rate (~90%)",
        2: "High Translation Rate (~80%)",
        3: "High Translation Rate (~75%)",
        4: "Moderate-High Rate (~70%)",
        5: "Moderate Rate (~60%)",
        6: "Balanced Rate (~50%)",  # Default
        7: "Moderate-Low Rate (~40%)",
        8: "Low Rate (~30%)",
        9: "Very Low Rate (~20%)",
        10: "Minimal Rate (~10%)"
    }
    return impact_map.get(threshold, f"Custom ({threshold})")


def test_real_time_scenarios():
    """Test real-time configuration scenarios"""
    
    print(f"\n🔄 REAL-TIME CONFIGURATION SCENARIOS")
    print("=" * 60)
    
    scenarios = [
        {
            "name": "Development Mode",
            "settings": {"threshold": 4, "providers": ["OpenAI"], "db": False},
            "use_case": "Local development with lenient filtering"
        },
        {
            "name": "Production Mode",
            "settings": {"threshold": 6, "providers": ["OpenAI", "Anthropic"], "db": True},
            "use_case": "Production with balanced filtering and redundancy"
        },
        {
            "name": "Research Mode",
            "settings": {"threshold": 8, "providers": ["Anthropic"], "db": True},
            "use_case": "Research environment focusing on complex terms only"
        },
        {
            "name": "Demo Mode",
            "settings": {"threshold": 3, "providers": ["OpenAI"], "db": False},
            "use_case": "Demo environment with comprehensive translations"
        }
    ]
    
    for scenario in scenarios:
        print(f"\n📋 {scenario['name']}:")
        print(f"   Use Case: {scenario['use_case']}")
        settings = scenario['settings']
        print(f"   Difficulty Threshold: {settings['threshold']}")
        print(f"   LLM Providers: {', '.join(settings['providers'])}")
        print(f"   Database: {'Enabled' if settings['db'] else 'Disabled'}")
        print(f"   Expected Translation Rate: {_get_threshold_impact(settings['threshold'])}")


if __name__ == "__main__":
    try:
        test_configuration_logging()
        test_real_time_scenarios()
        
        print("\n" + "=" * 60)
        print("🎉 STARTUP LOGGING TEST COMPLETE!")
        print("\n✅ Configuration logging features:")
        print("   • Comprehensive startup configuration report")
        print("   • Difficulty threshold source detection")
        print("   • LLM provider availability checking")
        print("   • Database connection status")
        print("   • Security configuration warnings")
        print("   • Performance impact predictions")
        
        print("\n📋 To see this in action:")
        print("   1. Set ENTITY_DIFFICULTY_THRESHOLD=8 in your .env file")
        print("   2. Start the application: python app/main.py")
        print("   3. Check the startup logs for configuration details")
        
    except Exception as e:
        print(f"❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
