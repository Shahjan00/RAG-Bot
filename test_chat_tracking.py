#!/usr/bin/env python
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ragbot.settings')
django.setup()

from rag.models import Business, AIUsage
from rag.services.ai_insights import generate_chat_answer

print("=== Testing Chat Function with Token Tracking ===")
print()

# Get a business
business = Business.objects.first()
if not business:
    print("No business found. Create one first.")
    exit(1)

print(f"Testing with business: {business.name}")
print(f"Business ID: {business.id}")
print()

# Get initial AIUsage count
initial_count = AIUsage.objects.filter(business=business).count()
print(f"Initial AIUsage count for this business: {initial_count}")

# Test the chat function
try:
    test_question = "What is this business about?"
    print(f"Sending test question: {test_question}")
    
    result = generate_chat_answer(test_question, business=business, top_k=5)
    print(f"Chat result: {result.get('answer', 'No answer')[:100]}...")
    
    # Check if AIUsage was created
    final_count = AIUsage.objects.filter(business=business).count()
    print(f"Final AIUsage count for this business: {final_count}")
    
    if final_count > initial_count:
        print("✅ SUCCESS: AIUsage record was created!")
        
        # Show the created record
        latest_usage = AIUsage.objects.filter(business=business).order_by('-created_at').first()
        print(f"Latest AIUsage record:")
        print(f"  - Model: {latest_usage.model}")
        print(f"  - Input tokens: {latest_usage.input_tokens}")
        print(f"  - Output tokens: {latest_usage.output_tokens}")
        print(f"  - Total tokens: {latest_usage.total_tokens}")
    else:
        print("❌ FAILED: AIUsage record was NOT created")
        
except Exception as e:
    print(f"❌ ERROR during chat: {e}")
    import traceback
    traceback.print_exc()

print("\n=== Test Complete ===")
