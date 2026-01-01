with open('.env', 'r') as f:
    for line in f:
        if line.startswith('SUPABASE_URL'):
            print(f"FOUND: {line.strip()}")
