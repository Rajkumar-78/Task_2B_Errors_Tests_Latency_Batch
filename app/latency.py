import asyncio, statistics, time, os, httpx

async def main():
    headers={"X-API-Key":os.getenv("API_KEY","week6-demo-key")}
    payload={"query":"annual leave policy","top_k":5}
    values=[]
    async with httpx.AsyncClient() as client:
        for _ in range(20):
            start=time.perf_counter()
            response=await client.post("http://127.0.0.1:8000/search",json=payload,headers=headers)
            response.raise_for_status()
            values.append((time.perf_counter()-start)*1000)
    values.sort()
    print("Searches: 20")
    print(f"p50: {statistics.median(values):.2f} ms")
    print(f"p95: {values[18]:.2f} ms")

if __name__=="__main__": asyncio.run(main())
