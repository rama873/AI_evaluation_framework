import requests
import json
import time

BASE_URL = "http://localhost:8000/api/v1"

def test_rag_evaluation_flow():
    print("1. Testing Upload Endpoint...")
    # Create a dummy CSV file
    csv_content = "id,question,model_answer,retrieved_context\n1,What is AI?,AI is Artificial Intelligence,AI is a field of CS\n2,What is RAG?,RAG is Retrieval Augmented Generation,RAG combines retrieval and generation"
    files = {'file': ('test_model_output.csv', csv_content, 'text/csv')}
    
    response = requests.post(f"{BASE_URL}/rag/evaluation/upload", files=files)
    if response.status_code != 200:
        print(f"Upload failed: {response.text}")
        return
    
    upload_data = response.json()
    print(f"Upload Success: {json.dumps(upload_data, indent=2)}")
    upload_id = upload_data['evaluation_upload_id']
    
    print("\n2. Fetching a Dataset ID...")
    # Get existing datasets
    response = requests.get(f"{BASE_URL}/datasets/")
    datasets = response.json().get('datasets', [])
    if not datasets:
        print("No datasets found. Please upload a dataset first.")
        return
    
    dataset_id = datasets[0]['id']
    dataset_version = datasets[0]['current_version']
    print(f"Using Dataset ID: {dataset_id} ({dataset_version})")
    
    print("\n3. Testing Start Evaluation Endpoint...")
    payload = {
        "dataset_id": dataset_id,
        "dataset_version": dataset_version,
        "evaluation_upload_id": upload_id,
        "retriever_top_k": 3,
        "metrics": ["recall", "faithfulness"],
        "thresholds": {"recall_5": 0.5}
    }
    
    response = requests.post(f"{BASE_URL}/rag/evaluation/start", json=payload)
    if response.status_code != 200:
        print(f"Start failed: {response.text}")
        return
        
    start_data = response.json()
    print(f"Start Success: {json.dumps(start_data, indent=2)}")
    run_id = start_data['run_id']
    
    print("\n4. Polling Results Endpoint...")
    for i in range(10):
        time.sleep(2)
        response = requests.get(f"{BASE_URL}/rag/evaluation/{run_id}/results")
        if response.status_code != 200:
            print(f"Get Results failed: {response.text}")
            continue
            
        result_data = response.json()
        status = result_data['status']
        print(f"Run Status: {status}")
        
        if status in ['completed', 'failed']:
            print(f"Final Results: {json.dumps(result_data, indent=2)}")
            break

if __name__ == "__main__":
    test_rag_evaluation_flow()
