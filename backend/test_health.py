#!/usr/bin/env python
"""Quick health check test."""
import asyncio
import httpx

async def main():
    async with httpx.AsyncClient() as client:
        r = await client.get("http://localhost:8000/health")
        print(f"Status: {r.status_code}")
        if r.status_code == 200:
            print(f"✓ Health endpoint works!")
            print(f"Response: {r.json()}")
        else:
            print(f"✗ Health check failed: {r.text}")

asyncio.run(main())
