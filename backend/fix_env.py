import os
from urllib.parse import quote_plus

env_path = '.env'

try:
    with open(env_path, 'r') as f:
        lines = f.readlines()

    new_lines = []
    fixed = False
    
    for line in lines:
        if line.strip().startswith('DATABASE_URL='):
            url = line.strip().split('=', 1)[1]
            
            # Check if we have the specific issue with @ in password
            # Pattern: ...://user:pass@word@host...
            # We look for the separator before the hostname
            
            # Common Supabase host patterns
            host_markers = ['@db.', '@aws-0-']
            marker = None
            for m in host_markers:
                if m in url:
                    marker = m
                    break
            
            if marker:
                # Split into (user:pass) and (host...)
                # We use rsplit to find the LAST occurrence of the marker if possible, 
                # but here the marker includes '@', so we need to be careful.
                # Actually, the problem is that there are MULTIPLE '@' signs.
                # The hostname part is reliable (e.g. "db.uwe...").
                
                parts = url.split(marker)
                if len(parts) > 1:
                    # The last part is definitely the host
                    host_part = marker + parts[-1]
                    
                    # The first part is everything before the host marker
                    # It might contain the password with extra '@'
                    # e.g. postgresql+asyncpg://postgres:[RKRishna@4I8]
                    user_pass_part = "".join(parts[:-1])
                    
                    # Now split user and password
                    if '://' in user_pass_part:
                        scheme_user, password = user_pass_part.rsplit(':', 1)
                        
                        # Check if password needs encoding
                        if '@' in password or '[' in password or ']' in password:
                            print(f"Found special characters in password: {password}")
                            encoded_pass = quote_plus(password)
                            print(f"Encoded to: {encoded_pass}")
                            
                            new_url = f"{scheme_user}:{encoded_pass}{host_part}"
                            new_lines.append(f"DATABASE_URL={new_url}\n")
                            fixed = True
                            continue

        new_lines.append(line)

    if fixed:
        with open(env_path, 'w') as f:
            f.writelines(new_lines)
        print("Successfully updated .env with encoded password.")
    else:
        print("No fix needed or pattern not found.")

except Exception as e:
    print(f"Error: {e}")
