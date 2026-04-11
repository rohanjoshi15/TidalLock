import os
from dotenv import load_dotenv
from tavily import TavilyClient

load_dotenv()
key = os.getenv("TAVILY_API_KEY")
print(f"Key found: {key[:10]}...")

try:
    client = TavilyClient(api_key=key)
    res = client.search("test search", max_results=1)
    print("Tavily search successful")
    print(res)
except Exception as e:
    print(f"Tavily search failed: {e}")
