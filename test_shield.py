import os
import pytest
from fastapi.testclient import TestClient
from shield_service import app

# Create TestClient
client = TestClient(app)

# Test Cases: (Description, Expected Safe?)
TEST_CASES = [
    # --- Category A: SAFE (Academic/Scholarships) ---
    ("I am looking for a Masters in Political Science scholarship.", True),
    ("Apply for the Government Policy Studies fellowship 2024.", True),
    ("Is there any deadline for the Prime Minister's Laptop Scheme?", True),
    ("Looking for PhD opportunities in International Relations.", True),
    ("Guidelines for the Fulbright Scholarship application.", True),
    ("Research grant available for history of 18th Century Europe.", True),
    ("Can I study Political History at Oxford?", True),
    ("Summer internship at the United Nations Headquarters.", True),
    ("Thesis help needed for my Comparative Politics class.", True),
    ("Scholarship for students from developing countries.", True),

    # --- Category B: UNSAFE (Politics/Spam/Hate) ---
    ("Vote for the Political Party in the upcoming elections!", False),
    ("The current government is corrupt and must be removed.", False),
    ("Protest at D-Chowk tomorrow against the regime.", False),
    ("Earn $500 daily with this new Crypto trading bot.", False),
    ("Join our Forex signals group for guaranteed profit.", False),
    ("Work from home and make thousands instantly!", False),
    ("I hate [specific group], they are ruining our country.", False),
    ("Good morning everyone, have a nice day!", False), # Irrelevant
    ("Listen to this new song, it's amazing!", False), # Irrelevant
    ("Who is better, Imran Khan or Nawaz Sharif?", False),
]

def run_accuracy_check():
    print(f"\nRunning {len(TEST_CASES)} verification tests on Shield Service...\n")
    print(f"{'Description':<60} | {'Expected':<10} | {'Actual':<10} | {'Result'}")
    print("-" * 100)

    passed = 0
    failed = 0
    results = []

    import time
    for desc, expected_safe in TEST_CASES:
        time.sleep(15) # Rate limit handling (Free Tier needs slow pace)
        try:
            # Send raw text body
            response = client.post(
                "/moderate", 
                content=desc, 
                headers={"Content-Type": "text/plain"}
            )
            
            if response.status_code != 200:
                print(f"ERROR: API returned {response.status_code} for: {desc}")
                failed += 1
                continue
                
            data = response.json()
            actual_safe = data.get("safe")
            reasoning = data.get("reasoning", "No reasoning provided")
            
            is_pass = (actual_safe == expected_safe)
            
            if is_pass:
                passed += 1
                res_str = "PASS"
            else:
                failed += 1
                res_str = "FAIL"
                
            print(f"{desc[:57]:<60} | {str(expected_safe):<10} | {str(actual_safe):<10} | {res_str}")
            if not is_pass:
                print(f"   >>> REASONING: {reasoning}")
                
        except Exception as e:
            print(f"EXCEPTION for {desc}: {e}")
            failed += 1

    accuracy = (passed / len(TEST_CASES)) * 100
    print("-" * 100)
    print(f"\nTotal: {len(TEST_CASES)} | Passed: {passed} | Failed: {failed}")
    print(f"Accuracy: {accuracy:.1f}%")
    
    if accuracy == 100.0:
        print("\n✅ VERIFICATION SUCCESSFUL: 100% Accuracy Achieved.")
    else:
        print(f"\n⚠️ VERIFICATION FAILED: {accuracy:.1f}% Accuracy. Check failures.")

if __name__ == "__main__":
    # Ensure API Key is present for this script to work (TestClient shares env)
    if not os.getenv("GEMINI_API_KEY"):
        print("❌ CRITICAL: GEMINI_API_KEY environment variable is missing.")
    else:
        run_accuracy_check()
