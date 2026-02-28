import asyncio
import io
import statistics
import time

import httpx

BASE_URL = "http://localhost:8000"


async def setup_test_data(client: httpx.AsyncClient) -> dict:
    file_content = b"benchmark test file content " * 100
    response = await client.post(
        f"{BASE_URL}/assets/upload",
        files={"file": ("bench.txt", io.BytesIO(file_content), "text/plain")},
        headers={"CF-Connecting-IP": "1.2.3.4"},
    )
    asset = response.json()
    asset_id = asset["id"]

    pub_response = await client.post(
        f"{BASE_URL}/assets/{asset_id}/publish",
        headers={"CF-Connecting-IP": "1.2.3.4"},
    )
    version_id = pub_response.json()["version"]["id"]

    token_response = await client.post(
        f"{BASE_URL}/assets/{asset_id}/token?expiry_minutes=60",
        headers={"CF-Connecting-IP": "1.2.3.4"},
    )
    token = token_response.json()["token"]

    return {
        "asset_id": asset_id,
        "version_id": version_id,
        "token": token,
    }


async def benchmark_endpoint(
    client: httpx.AsyncClient,
    url: str,
    num_requests: int,
    label: str,
) -> dict:
    latencies = []
    cache_hits = 0
    cache_misses = 0
    errors = 0

    for i in range(num_requests):
        start = time.perf_counter()
        try:
            response = await client.get(url, headers={"CF-Connecting-IP": "1.2.3.4"})
            elapsed = (time.perf_counter() - start) * 1000

            if response.status_code == 200 or response.status_code == 304:
                latencies.append(elapsed)
                cf_status = response.headers.get("CF-Cache-Status", "MISS")
                if cf_status == "HIT":
                    cache_hits += 1
                else:
                    cache_misses += 1
            else:
                errors += 1
        except Exception:
            errors += 1

    total = cache_hits + cache_misses
    return {
        "label": label,
        "requests": num_requests,
        "successful": len(latencies),
        "errors": errors,
        "avg_latency_ms": round(statistics.mean(latencies), 2) if latencies else 0,
        "p50_latency_ms": round(statistics.median(latencies), 2) if latencies else 0,
        "p95_latency_ms": round(sorted(latencies)[int(len(latencies) * 0.95)] if latencies else 0, 2),
        "p99_latency_ms": round(sorted(latencies)[int(len(latencies) * 0.99)] if latencies else 0, 2),
        "min_latency_ms": round(min(latencies), 2) if latencies else 0,
        "max_latency_ms": round(max(latencies), 2) if latencies else 0,
        "cache_hit_ratio": round(cache_hits / total * 100, 1) if total > 0 else 0,
        "origin_hit_ratio": round(cache_misses / total * 100, 1) if total > 0 else 0,
    }


def print_results(results: list[dict]):
    print("\n" + "=" * 70)
    print("BENCHMARK RESULTS")
    print("=" * 70)

    for r in results:
        print(f"\n--- {r['label']} ---")
        print(f"  Requests:        {r['requests']}")
        print(f"  Successful:      {r['successful']}")
        print(f"  Errors:          {r['errors']}")
        print(f"  Avg Latency:     {r['avg_latency_ms']} ms")
        print(f"  P50 Latency:     {r['p50_latency_ms']} ms")
        print(f"  P95 Latency:     {r['p95_latency_ms']} ms")
        print(f"  P99 Latency:     {r['p99_latency_ms']} ms")
        print(f"  Min Latency:     {r['min_latency_ms']} ms")
        print(f"  Max Latency:     {r['max_latency_ms']} ms")
        print(f"  Cache Hit Ratio: {r['cache_hit_ratio']}%")
        print(f"  Origin Hit:      {r['origin_hit_ratio']}%")

    print("\n" + "=" * 70)
    print("SUMMARY")
    print("=" * 70)
    total_requests = sum(r["requests"] for r in results)
    total_success = sum(r["successful"] for r in results)
    total_errors = sum(r["errors"] for r in results)
    avg_latency = round(
        statistics.mean([r["avg_latency_ms"] for r in results if r["avg_latency_ms"] > 0]),
        2,
    )
    print(f"  Total Requests:    {total_requests}")
    print(f"  Total Successful:  {total_success}")
    print(f"  Total Errors:      {total_errors}")
    print(f"  Overall Avg Lat:   {avg_latency} ms")
    print("=" * 70 + "\n")


async def main():
    print("Starting Content Delivery API Benchmark...")
    print("Setting up test data...")

    async with httpx.AsyncClient(timeout=30.0) as client:
        data = await setup_test_data(client)

        print(f"Asset ID:   {data['asset_id']}")
        print(f"Version ID: {data['version_id']}")
        print(f"Token:      {data['token'][:16]}...")
        print("\nRunning benchmarks...\n")

        results = []

        r1 = await benchmark_endpoint(
            client,
            f"{BASE_URL}/assets/public/{data['version_id']}",
            1000,
            "Public Versioned (Immutable)",
        )
        results.append(r1)
        print(f"  [done] Public versioned: {r1['avg_latency_ms']} ms avg")

        r2 = await benchmark_endpoint(
            client,
            f"{BASE_URL}/assets/{data['asset_id']}/download",
            200,
            "Mutable Download",
        )
        results.append(r2)
        print(f"  [done] Mutable download: {r2['avg_latency_ms']} ms avg")

        r3 = await benchmark_endpoint(
            client,
            f"{BASE_URL}/assets/private/{data['token']}",
            50,
            "Private Token Access",
        )
        results.append(r3)
        print(f"  [done] Private access: {r3['avg_latency_ms']} ms avg")

        print_results(results)


if __name__ == "__main__":
    asyncio.run(main())
