import sys
import os
from urllib.parse import quote_plus
from sqlalchemy.engine.url import make_url

# Add current directory to path to import app modules
sys.path.append(os.getcwd())

try:
    from app.core.config import settings
    
    url_str = settings.database_url
    print(f"Original URL (masked): {url_str.replace(url_str.split(':')[2].split('@')[0], '******')}")
    
    try:
        url = make_url(url_str)
        print(f"\nParsed Components:")
        print(f"Driver: {url.drivername}")
        print(f"Username: {url.username}")
        print(f"Password: {'******' if url.password else 'None'}")
        print(f"Host: {url.host}")
        print(f"Port: {url.port}")
        print(f"Database: {url.database}")
        
        if url.password and ('@' in url.password or ':' in url.password or '/' in url.password):
            print(f"\nWARNING: Password contains special characters. It might need URL encoding.")
            print(f"Encoded password should be: {quote_plus(url.password)}")
            
    except Exception as e:
        print(f"\nError parsing URL: {e}")

except Exception as e:
    print(f"Error loading settings: {e}")
