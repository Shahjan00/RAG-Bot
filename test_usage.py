#!/usr/bin/env python
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ragbot.settings')
django.setup()

from rag.models import AIUsage, Business, Conversation
from django.db.models import Count, Sum

print("=== Testing AI Usage Tracking ===")
print()

# Check if we have any AIUsage records
usage_count = AIUsage.objects.count()
print(f"Total AIUsage records in database: {usage_count}")

if usage_count > 0:
    print("\nRecent AIUsage records:")
    recent_usage = AIUsage.objects.all().order_by('-created_at')[:5]
    for usage in recent_usage:
        print(f"  - ID: {usage.id}, Business: {usage.business.name if usage.business else 'None'}, Model: {usage.model}, Input: {usage.input_tokens}, Output: {usage.output_tokens}, Total: {usage.total_tokens}")
else:
    print("No AIUsage records found. This suggests token tracking isn't working.")

# Check if we have any businesses
business_count = Business.objects.count()
print(f"\nTotal businesses: {business_count}")

if business_count > 0:
    for business in Business.objects.all():
        print(f"\nBusiness: {business.name}")
        usage_for_business = AIUsage.objects.filter(business=business)
        print(f"  AIUsage records: {usage_for_business.count()}")
        
        # Check conversation count
        conv_count = Conversation.objects.filter(business=business).count()
        print(f"  Conversations: {conv_count}")
        
        # Check token stats
        token_stats = usage_for_business.aggregate(
            total_tokens=Sum('total_tokens'),
            input_tokens=Sum('input_tokens'),
            output_tokens=Sum('output_tokens')
        )
        print(f"  Token stats: {token_stats}")

print("\n=== Test Complete ===")
