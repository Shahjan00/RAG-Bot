#!/usr/bin/env python
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ragbot.settings')
django.setup()

from rag.models import Business, Conversation, AIUsage

print("=== Testing Conversation Creation without Chat ===")
print()

# Get a business
business = Business.objects.first()
if not business:
    print("No business found. Create one first.")
    exit(1)

print(f"Testing with business: {business.name}")
print(f"Business ID: {business.id}")
print()

# Get initial counts
initial_conv_count = Conversation.objects.filter(business=business).count()
initial_usage_count = AIUsage.objects.filter(business=business).count()
print(f"Initial Conversation count: {initial_conv_count}")
print(f"Initial AIUsage count: {initial_usage_count}")

# Create a test conversation manually
try:
    from rag.models import Message
    
    conv = Conversation.objects.create(
        business=business,
        question="Test question",
        answer="Test answer",
        results=[],
    )
    
    Message.objects.create(conversation=conv, role=Message.ROLE_USER, content="Test question")
    Message.objects.create(conversation=conv, role=Message.ROLE_ASSISTANT, content="Test answer")
    
    # Create AIUsage record manually
    AIUsage.objects.create(
        business=business,
        conversation=conv,
        model="test-model",
        input_tokens=100,
        output_tokens=50,
        total_tokens=150,
    )
    
    print("✅ Created test conversation and AIUsage record")
    
    # Check final counts
    final_conv_count = Conversation.objects.filter(business=business).count()
    final_usage_count = AIUsage.objects.filter(business=business).count()
    print(f"Final Conversation count: {final_conv_count}")
    print(f"Final AIUsage count: {final_usage_count}")
    
    if final_usage_count > initial_usage_count:
        print("✅ SUCCESS: AIUsage record was created in database!")
        
        # Show the created record
        latest_usage = AIUsage.objects.filter(business=business).order_by('-created_at').first()
        print(f"Latest AIUsage record:")
        print(f"  - ID: {latest_usage.id}")
        print(f"  - Model: {latest_usage.model}")
        print(f"  - Input tokens: {latest_usage.input_tokens}")
        print(f"  - Output tokens: {latest_usage.output_tokens}")
        print(f"  - Total tokens: {latest_usage.total_tokens}")
    else:
        print("❌ FAILED: AIUsage record was NOT created")
        
except Exception as e:
    print(f"❌ ERROR: {e}")
    import traceback
    traceback.print_exc()

print("\n=== Test Complete ===")
