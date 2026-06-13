"""Verify air-gap: external network must be unreachable when sovereign mode is on."""

from __future__ import annotations

import asyncio
import sys

from sovereign_rag.middleware.sovereign import verify_no_external_network


async def main() -> int:
    ok = await verify_no_external_network()
    if ok:
        print("PASS: external network unreachable (air-gap OK)")
        return 0
    print("FAIL: external network reachable — sovereign mode violated")
    return 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
