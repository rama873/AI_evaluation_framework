import requests
import json

def check_openapi():
    try:
        response = requests.get("http://localhost:8000/openapi.json")
        if response.status_code != 200:
            print(f"Failed to fetch openapi.json: {response.status_code}")
            return
            
        schema = response.json()
        paths = schema.get("paths", {}).keys()
        
        print("Registered Paths:")
        for path in sorted(paths):
            print(path)
            
        if "/api/v1/rag/evaluation/upload" in paths:
            print("\nSUCCESS: Upload endpoint found!")
        else:
            print("\nFAILURE: Upload endpoint NOT found.")
            
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    check_openapi()
