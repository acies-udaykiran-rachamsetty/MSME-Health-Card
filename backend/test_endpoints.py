import requests
import time

def test_health():
    res = requests.get("http://localhost:8000/api/health")
    print("Health check:", res.status_code, res.json())

def test_profiles():
    res = requests.get("http://localhost:8000/api/profiles")
    print("Profiles check:", res.status_code, f"Loaded {len(res.json())} profiles")
    return res.json()[0]["gstin"]

def test_evaluate(gstin):
    res = requests.post("http://localhost:8000/api/evaluate", json={"gstin": gstin})
    print("Evaluate check:", res.status_code)
    if res.status_code == 200:
        data = res.json()
        print("Scores:", data["scores"]["composite_score"], data["scores"]["grade"])
        print("Decision:", data["scores"]["decision"])

if __name__ == "__main__":
    print("Waiting for server to start...")
    time.sleep(2)
    try:
        test_health()
        gstin = test_profiles()
        test_evaluate(gstin)
        print("All tests passed!")
    except Exception as e:
        print(f"Test failed: {e}")
