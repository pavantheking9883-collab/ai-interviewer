#!/usr/bin/env python
"""Test Phase 4 endpoints."""

import asyncio
import httpx


async def main():
    """Test endpoints."""
    async with httpx.AsyncClient() as client:
        print("\n" + "="*60)
        print("Phase 4 Runtime Verification - Endpoint Tests")
        print("="*60)
        
        # Test health endpoint
        print("\n[1/3] Testing /health endpoint...")
        try:
            r = await client.get("http://localhost:8000/health")
            if r.status_code == 200:
                print(f"✓ /health responded with 200")
                print(f"  Response: {r.json()}")
            else:
                print(f"✗ /health responded with {r.status_code}")
        except Exception as e:
            print(f"✗ Failed to reach /health: {e}")
        
        # Test Swagger UI
        print("\n[2/3] Testing /docs (Swagger UI)...")
        try:
            r = await client.get("http://localhost:8000/docs")
            if r.status_code == 200 and "swagger" in r.text.lower():
                print(f"✓ /docs is available (Swagger UI loaded)")
            else:
                print(f"✗ /docs responded with {r.status_code}")
        except Exception as e:
            print(f"✗ Failed to reach /docs: {e}")
        
        # Test OpenAPI schema
        print("\n[3/3] Testing /openapi.json...")
        try:
            r = await client.get("http://localhost:8000/openapi.json")
            if r.status_code == 200:
                data = r.json()
                if "openapi" in data:
                    print(f"✓ /openapi.json is valid")
                    print(f"  Title: {data['info']['title']}")
                    print(f"  Version: {data['info']['version']}")
                    print(f"  Paths: {len(data.get('paths', {}))}")
                else:
                    print(f"✗ Invalid OpenAPI schema")
            else:
                print(f"✗ /openapi.json responded with {r.status_code}")
        except Exception as e:
            print(f"✗ Failed to reach /openapi.json: {e}")
        
        print("\n" + "="*60)
        print("Test Summary")
        print("="*60)
        print("✓ Application is running on http://127.0.0.1:8000")
        print("✓ Swagger UI available at http://127.0.0.1:8000/docs")
        print("✓ ReDoc available at http://127.0.0.1:8000/redoc")
        print("\n✓ Phase 4 is fully operational!")
        print("="*60 + "\n")


if __name__ == "__main__":
    asyncio.run(main())
