"""
═══════════════════════════════════════════════════════════════════════════════
  UNIT TEST SUITE — Subnetting Calculator (IPv4 & IPv6)
  Tests: Host Count Subnetting, Network Count Subnetting, VLSM
         Helpers, Edge Cases, Boundary Values, Invalid Inputs
  Updated for Async, Generators, and OOP.
═══════════════════════════════════════════════════════════════════════════════
Run:
    python3 test_subnetting.py            # all tests + summary
    python3 test_subnetting.py -v         # verbose per-test output
"""

import unittest
import ipaddress
import sys
import os
import asyncio

# ── Import the module under test ──────────────────────────────────────────────
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from subnetting_calculator import (
    IPv4Calculator,
    IPv6Calculator,
    SubnetResult,
    InvalidPrefixError,
    AddressSpaceExhaustedError,
    next_power_of_2,
    prefix_from_host_count,
    prefix_from_network_count
)

async def collect_all(async_gen, limit=None):
    """Helper to collect results from an async generator into a list."""
    results = []
    count = 0
    async for item in async_gen:
        results.append(item)
        count += 1
        if limit and count >= limit:
            break
    return results

# ═══════════════════════════════════════════════════════════════════════════════
#  TEST CLASSES
# ═══════════════════════════════════════════════════════════════════════════════

class TestHelpers(unittest.TestCase):
    """Tests for helper / math functions."""

    # ── next_power_of_2 ──────────────────────────────────────────────────────

    def test_npow2_exact_powers(self):
        for exp in range(0, 18):
            self.assertEqual(next_power_of_2(2**exp), 2**exp)

    def test_npow2_one_above(self):
        self.assertEqual(next_power_of_2(33), 64)
        self.assertEqual(next_power_of_2(17), 32)
        self.assertEqual(next_power_of_2(65), 128)

    def test_npow2_one_below(self):
        self.assertEqual(next_power_of_2(31), 32)
        self.assertEqual(next_power_of_2(63), 64)
        self.assertEqual(next_power_of_2(127), 128)

    def test_npow2_host_scenarios(self):
        # 30 hosts → need 32 block
        self.assertEqual(next_power_of_2(30 + 2), 32)
        # 14 hosts → need 16 block
        self.assertEqual(next_power_of_2(14 + 2), 16)
        # 62 hosts → need 64 block
        self.assertEqual(next_power_of_2(62 + 2), 64)

    # ── prefix_from_host_count ───────────────────────────────────────────────

    def test_pfhc_30_hosts_gives_27(self):
        prefix, usable = prefix_from_host_count(24, 30)
        self.assertEqual(prefix, 27)
        self.assertEqual(usable, 30)

    def test_pfhc_14_hosts_gives_28(self):
        prefix, usable = prefix_from_host_count(24, 14)
        self.assertEqual(prefix, 28)
        self.assertEqual(usable, 14)

    def test_pfhc_62_hosts_gives_26(self):
        prefix, usable = prefix_from_host_count(24, 62)
        self.assertEqual(prefix, 26)
        self.assertEqual(usable, 62)

    def test_pfhc_2_hosts_gives_30(self):
        # WAN link
        prefix, usable = prefix_from_host_count(24, 2)
        self.assertEqual(prefix, 30)
        self.assertEqual(usable, 2)

    def test_pfhc_254_hosts_gives_24(self):
        prefix, usable = prefix_from_host_count(16, 254)
        self.assertEqual(prefix, 24)
        self.assertEqual(usable, 254)

    def test_pfhc_126_hosts_gives_25(self):
        prefix, usable = prefix_from_host_count(24, 126)
        self.assertEqual(prefix, 25)
        self.assertEqual(usable, 126)

    def test_pfhc_6_hosts_gives_29(self):
        prefix, usable = prefix_from_host_count(24, 6)
        self.assertEqual(prefix, 29)
        self.assertEqual(usable, 6)

    # ── prefix_from_network_count ────────────────────────────────────────────

    def test_pfnc_3_networks_gives_26(self):
        # 3 networks → 2 bits → /26
        self.assertEqual(prefix_from_network_count(24, 3), 26)

    def test_pfnc_4_networks_gives_26(self):
        # exact power of 2
        self.assertEqual(prefix_from_network_count(24, 4), 26)

    def test_pfnc_5_networks_gives_27(self):
        self.assertEqual(prefix_from_network_count(24, 5), 27)

    def test_pfnc_2_networks_gives_25(self):
        self.assertEqual(prefix_from_network_count(24, 2), 25)

    def test_pfnc_1_network_gives_25(self):
        # minimum 1 bit borrowed
        self.assertEqual(prefix_from_network_count(24, 1), 25)

    def test_pfnc_8_networks_gives_27(self):
        self.assertEqual(prefix_from_network_count(24, 8), 27)

    def test_pfnc_16_networks_gives_28(self):
        self.assertEqual(prefix_from_network_count(24, 16), 28)


# ═══════════════════════════════════════════════════════════════════════════════

class TestIPv4HostCount(unittest.IsolatedAsyncioTestCase):
    """
    IPv4 subnetting by host count.
    Ground truth: matches the handwritten notes (Image 1).
    """

    async def asyncSetUp(self):
        self.calc = IPv4Calculator(executor=None)
        self.subnets = await collect_all(self.calc.subnet_by_host_count("192.168.100.0/24", 30))
        self.prefix = self.subnets[0].prefix if self.subnets else None
        self.usable = self.subnets[0].usable if self.subnets else None
        self.block = self.subnets[0].block if self.subnets else None

    def test_prefix_length(self):
        self.assertEqual(self.prefix, 27)

    def test_subnet_mask(self):
        self.assertEqual(self.subnets[0]["mask"], "255.255.255.224")

    def test_block_size(self):
        self.assertEqual(self.block, 32)

    def test_usable_hosts(self):
        self.assertEqual(self.usable, 29)

    def test_number_of_subnets(self):
        self.assertEqual(len(self.subnets), 8)

    # Per-subnet checks matching handwritten table exactly
    def test_subnet1_network(self):
        self.assertEqual(self.subnets[0]["network"], "192.168.100.0")

    def test_subnet1_gateway(self):
        self.assertEqual(self.subnets[0]["gateway"], "192.168.100.1")

    def test_subnet1_broadcast(self):
        self.assertEqual(self.subnets[0]["broadcast"], "192.168.100.31")

    def test_subnet1_first_host(self):
        self.assertEqual(self.subnets[0]["first"], "192.168.100.2")

    def test_subnet1_last_host(self):
        self.assertEqual(self.subnets[0]["last"], "192.168.100.30")

    def test_subnet2_network(self):
        self.assertEqual(self.subnets[1]["network"], "192.168.100.32")

    def test_subnet2_gateway(self):
        self.assertEqual(self.subnets[1]["gateway"], "192.168.100.33")

    def test_subnet2_broadcast(self):
        self.assertEqual(self.subnets[1]["broadcast"], "192.168.100.63")

    def test_subnet2_last_host(self):
        self.assertEqual(self.subnets[1]["last"], "192.168.100.62")

    def test_subnet3_network(self):
        self.assertEqual(self.subnets[2]["network"], "192.168.100.64")

    def test_subnet3_gateway(self):
        self.assertEqual(self.subnets[2]["gateway"], "192.168.100.65")

    def test_subnet3_broadcast(self):
        self.assertEqual(self.subnets[2]["broadcast"], "192.168.100.95")

    def test_subnet4_network(self):
        self.assertEqual(self.subnets[3]["network"], "192.168.100.96")

    def test_subnet4_broadcast(self):
        self.assertEqual(self.subnets[3]["broadcast"], "192.168.100.127")

    def test_subnet5_network(self):
        self.assertEqual(self.subnets[4]["network"], "192.168.100.128")

    def test_subnet5_broadcast(self):
        self.assertEqual(self.subnets[4]["broadcast"], "192.168.100.159")

    def test_subnet6_network(self):
        self.assertEqual(self.subnets[5]["network"], "192.168.100.160")

    def test_subnet6_broadcast(self):
        self.assertEqual(self.subnets[5]["broadcast"], "192.168.100.191")

    def test_subnet7_network(self):
        self.assertEqual(self.subnets[6]["network"], "192.168.100.192")

    def test_subnet7_broadcast(self):
        self.assertEqual(self.subnets[6]["broadcast"], "192.168.100.223")

    def test_subnet8_network(self):
        self.assertEqual(self.subnets[7]["network"], "192.168.100.224")

    def test_subnet8_gateway(self):
        self.assertEqual(self.subnets[7]["gateway"], "192.168.100.225")

    def test_subnet8_broadcast(self):
        self.assertEqual(self.subnets[7]["broadcast"], "192.168.100.255")

    def test_subnet8_last_host(self):
        self.assertEqual(self.subnets[7]["last"], "192.168.100.254")

    def test_no_overlap(self):
        """Subnets must not overlap."""
        nets = [ipaddress.IPv4Network(f"{s.network}/{s.prefix}") for s in self.subnets]
        for i in range(len(nets)):
            for j in range(i + 1, len(nets)):
                self.assertFalse(nets[i].overlaps(nets[j]),
                                 f"Subnets {i+1} and {j+1} overlap!")

    def test_contiguous(self):
        """Subnets must cover the base network exactly."""
        all_addresses = set()
        for s in self.subnets:
            subnet = ipaddress.IPv4Network(f"{s.network}/{s.prefix}")
            for addr in subnet:
                all_addresses.add(addr)
        base = ipaddress.IPv4Network("192.168.100.0/24")
        self.assertEqual(all_addresses, set(base))

    # ── Additional host-count scenarios ─────────────────────────────────────

    async def test_14_hosts_gives_28_prefix(self):
        subnets = await collect_all(self.calc.subnet_by_host_count("192.168.1.0/24", 14))
        self.assertEqual(subnets[0].prefix, 28)
        self.assertEqual(subnets[0].usable, 13)
        self.assertEqual(subnets[0].block, 16)
        self.assertEqual(len(subnets), 16)

    async def test_2_hosts_wan_link(self):
        subnets = await collect_all(self.calc.subnet_by_host_count("10.0.0.0/24", 2))
        self.assertEqual(subnets[0].prefix, 30)
        self.assertEqual(subnets[0].usable, 1)
        self.assertEqual(subnets[0].block, 4)
        self.assertEqual(len(subnets), 64)

    async def test_62_hosts_gives_26(self):
        subnets = await collect_all(self.calc.subnet_by_host_count("172.16.0.0/24", 62))
        self.assertEqual(subnets[0].prefix, 26)
        self.assertEqual(subnets[0].usable, 61)
        self.assertEqual(subnets[0].block, 64)
        self.assertEqual(len(subnets), 4)

    async def test_class_b_base(self):
        subnets = await collect_all(self.calc.subnet_by_host_count("172.16.0.0/16", 254))
        self.assertEqual(subnets[0].prefix, 24)
        self.assertEqual(len(subnets), 256)

    async def test_broadcast_never_equals_network(self):
        subnets = await collect_all(self.calc.subnet_by_host_count("10.10.0.0/24", 30))
        for s in subnets:
            self.assertNotEqual(s.network, s.broadcast)

    async def test_first_host_is_after_gateway(self):
        """The first assignable host must be one IP after the gateway."""
        subnets = await collect_all(self.calc.subnet_by_host_count("192.168.100.0/24", 30))
        for s in subnets:
            gw_int    = int(ipaddress.IPv4Address(s.gateway))
            first_int = int(ipaddress.IPv4Address(s.first))
            self.assertEqual(first_int, gw_int + 1)

    async def test_last_host_before_broadcast(self):
        subnets = await collect_all(self.calc.subnet_by_host_count("192.168.100.0/24", 30))
        for s in subnets:
            last   = ipaddress.IPv4Address(s.last)
            bcast  = ipaddress.IPv4Address(s.broadcast)
            self.assertEqual(int(bcast) - int(last), 1)


# ═══════════════════════════════════════════════════════════════════════════════

class TestIPv4NetworkCount(unittest.IsolatedAsyncioTestCase):
    """
    IPv4 subnetting by network count.
    Ground truth: matches handwritten notes (Image 2).
    """

    async def asyncSetUp(self):
        self.calc = IPv4Calculator(executor=None)
        self.subnets = await collect_all(self.calc.subnet_by_network_count("192.168.100.0/24", 3))
        self.prefix = self.subnets[0].prefix
        self.usable = self.subnets[0].usable
        self.block = self.subnets[0].block

    def test_prefix_length(self):
        self.assertEqual(self.prefix, 26)

    def test_subnet_mask(self):
        self.assertEqual(self.subnets[0].mask, "255.255.255.192")

    def test_block_size(self):
        self.assertEqual(self.block, 64)

    def test_usable_hosts(self):
        self.assertEqual(self.usable, 61)

    def test_number_of_subnets(self):
        # 2 bits → 4 subnets (next power of 2 ≥ 3)
        self.assertEqual(len(self.subnets), 4)

    # Per-subnet: matches handwritten Image 2 exactly
    def test_subnet1_network(self):
        self.assertEqual(self.subnets[0].network, "192.168.100.0")

    def test_subnet1_gateway(self):
        self.assertEqual(self.subnets[0].gateway, "192.168.100.1")

    def test_subnet1_broadcast(self):
        self.assertEqual(self.subnets[0].broadcast, "192.168.100.63")

    def test_subnet1_host_range(self):
        self.assertEqual(self.subnets[0].first, "192.168.100.2")
        self.assertEqual(self.subnets[0].last,  "192.168.100.62")

    def test_subnet2_network(self):
        self.assertEqual(self.subnets[1].network, "192.168.100.64")

    def test_subnet2_gateway(self):
        self.assertEqual(self.subnets[1].gateway, "192.168.100.65")

    def test_subnet2_broadcast(self):
        self.assertEqual(self.subnets[1].broadcast, "192.168.100.127")

    def test_subnet2_host_range(self):
        self.assertEqual(self.subnets[1].first, "192.168.100.66")
        self.assertEqual(self.subnets[1].last,  "192.168.100.126")

    def test_subnet3_network(self):
        self.assertEqual(self.subnets[2].network, "192.168.100.128")

    def test_subnet3_gateway(self):
        self.assertEqual(self.subnets[2].gateway, "192.168.100.129")

    def test_subnet3_broadcast(self):
        self.assertEqual(self.subnets[2].broadcast, "192.168.100.191")

    def test_subnet3_host_range(self):
        self.assertEqual(self.subnets[2].first, "192.168.100.130")
        self.assertEqual(self.subnets[2].last,  "192.168.100.190")

    def test_subnet4_network(self):
        self.assertEqual(self.subnets[3].network, "192.168.100.192")

    def test_subnet4_broadcast(self):
        self.assertEqual(self.subnets[3].broadcast, "192.168.100.255")

    def test_no_overlap(self):
        nets = [ipaddress.IPv4Network(f"{s.network}/{s.prefix}") for s in self.subnets]
        for i in range(len(nets)):
            for j in range(i + 1, len(nets)):
                self.assertFalse(nets[i].overlaps(nets[j]))

    def test_contiguous_full_coverage(self):
        all_addr = set()
        for s in self.subnets:
            for addr in ipaddress.IPv4Network(f"{s.network}/{s.prefix}"):
                all_addr.add(addr)
        base = ipaddress.IPv4Network("192.168.100.0/24")
        self.assertEqual(all_addr, set(base))

    # ── Additional scenarios ─────────────────────────────────────────────────

    async def test_2_networks_from_24(self):
        subnets = await collect_all(self.calc.subnet_by_network_count("10.0.0.0/24", 2))
        self.assertEqual(subnets[0].prefix, 25)
        self.assertEqual(subnets[0].usable, 125)
        self.assertEqual(len(subnets), 2)

    async def test_8_networks_from_24(self):
        subnets = await collect_all(self.calc.subnet_by_network_count("10.0.0.0/24", 8))
        self.assertEqual(subnets[0].prefix, 27)
        self.assertEqual(len(subnets), 8)

    async def test_16_networks_from_24(self):
        subnets = await collect_all(self.calc.subnet_by_network_count("10.0.0.0/24", 16))
        self.assertEqual(subnets[0].prefix, 28)
        self.assertEqual(len(subnets), 16)

    async def test_5_networks_rounds_up_to_8(self):
        subnets = await collect_all(self.calc.subnet_by_network_count("192.168.0.0/24", 5))
        self.assertEqual(subnets[0].prefix, 27)
        self.assertEqual(len(subnets), 8)  # 3 bits → 8

    async def test_class_b_4_networks(self):
        subnets = await collect_all(self.calc.subnet_by_network_count("172.16.0.0/16", 4))
        self.assertEqual(subnets[0].prefix, 18)
        self.assertEqual(len(subnets), 4)


# ═══════════════════════════════════════════════════════════════════════════════

class TestIPv4VLSM(unittest.IsolatedAsyncioTestCase):
    """IPv4 VLSM — correct allocation, ordering, no overlap."""

    async def asyncSetUp(self):
        self.calc = IPv4Calculator(executor=None)
        self.results = await collect_all(self.calc.vlsm("192.168.100.0/24", [
            ("Eng Dept",    50),
            ("HR Dept",     25),
            ("Finance",     10),
            ("Management",   5),
            ("WAN Link",     2),
        ]))
        # Index by name for easy access
        self.by_name = {r.name: r for r in self.results}

    def test_all_allocated(self):
        for r in self.results:
            self.assertFalse(r.get("exhausted", False),
                             f"{r.name} was not allocated")

    def test_eng_dept_prefix(self):
        self.assertEqual(self.by_name["Eng Dept"].prefix, 26)

    def test_eng_dept_usable(self):
        self.assertEqual(self.by_name["Eng Dept"].usable, 61)

    def test_eng_dept_network(self):
        self.assertEqual(self.by_name["Eng Dept"].network, "192.168.100.0")

    def test_eng_dept_broadcast(self):
        self.assertEqual(self.by_name["Eng Dept"].broadcast, "192.168.100.63")

    def test_hr_dept_prefix(self):
        self.assertEqual(self.by_name["HR Dept"].prefix, 27)

    def test_hr_dept_usable(self):
        self.assertEqual(self.by_name["HR Dept"].usable, 29)

    def test_hr_dept_network(self):
        self.assertEqual(self.by_name["HR Dept"].network, "192.168.100.64")

    def test_hr_dept_broadcast(self):
        self.assertEqual(self.by_name["HR Dept"].broadcast, "192.168.100.95")

    def test_finance_prefix(self):
        self.assertEqual(self.by_name["Finance"].prefix, 28)

    def test_finance_network(self):
        self.assertEqual(self.by_name["Finance"].network, "192.168.100.96")

    def test_finance_broadcast(self):
        self.assertEqual(self.by_name["Finance"].broadcast, "192.168.100.111")

    def test_management_prefix(self):
        self.assertEqual(self.by_name["Management"].prefix, 29)

    def test_management_network(self):
        self.assertEqual(self.by_name["Management"].network, "192.168.100.112")

    def test_management_broadcast(self):
        self.assertEqual(self.by_name["Management"].broadcast, "192.168.100.119")

    def test_wan_link_prefix(self):
        self.assertEqual(self.by_name["WAN Link"].prefix, 30)

    def test_wan_link_network(self):
        self.assertEqual(self.by_name["WAN Link"].network, "192.168.100.120")

    def test_wan_link_broadcast(self):
        self.assertEqual(self.by_name["WAN Link"].broadcast, "192.168.100.123")

    def test_wan_link_usable(self):
        self.assertEqual(self.by_name["WAN Link"].usable, 1)

    def test_no_overlap(self):
        nets = [ipaddress.IPv4Network(f"{r.network}/{r.prefix}")
                for r in self.results if not r.get("exhausted")]
        for i in range(len(nets)):
            for j in range(i + 1, len(nets)):
                self.assertFalse(nets[i].overlaps(nets[j]),
                                 f"VLSM subnets {i} and {j} overlap!")

    def test_all_within_base_network(self):
        base = ipaddress.IPv4Network("192.168.100.0/24")
        for r in self.results:
            if r.get("exhausted"):
                continue
            subnet = ipaddress.IPv4Network(f"{r.network}/{r.prefix}")
            self.assertTrue(subnet.subnet_of(base),
                            f"{subnet} is outside base network {base}")

    def test_largest_first_ordering(self):
        """Subnets must be allocated largest-first (smallest prefix number first)."""
        allocated = [r for r in self.results if not r.get("exhausted")]
        prefixes = [r.prefix for r in allocated]
        self.assertEqual(prefixes, sorted(prefixes))  # ascending prefix = descending size

    def test_gateway_is_network_plus_one(self):
        for r in self.results:
            if r.get("exhausted"):
                continue
            expected = str(ipaddress.IPv4Address(int(ipaddress.IPv4Address(r.network)) + 1))
            self.assertEqual(r.gateway, expected)

    async def test_exhaustion_flag(self):
        """Overfilling should mark exhausted, not crash."""
        results = await collect_all(self.calc.vlsm("192.168.0.0/30", [
            ("Big1", 100), ("Big2", 100),
        ]))
        self.assertTrue(any(r.get("exhausted") for r in results))

    async def test_single_subnet_vlsm(self):
        results = await collect_all(self.calc.vlsm("10.0.0.0/24", [("Only", 50)]))
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0].prefix, 26)

    async def test_vlsm_different_base(self):
        results = await collect_all(self.calc.vlsm("10.0.0.0/8", [
            ("A", 500), ("B", 200), ("C", 50),
        ]))
        by_name = {r.name: r for r in results}
        self.assertEqual(by_name["A"].prefix, 23)   # 512 block
        self.assertEqual(by_name["B"].prefix, 24)   # 256 block
        self.assertEqual(by_name["C"].prefix, 26)   # 64  block


# ═══════════════════════════════════════════════════════════════════════════════

class TestIPv6HostCount(unittest.IsolatedAsyncioTestCase):
    """IPv6 subnetting by host count.
    Uses /48 base — /120 subnets (254 hosts) are valid from /48.
    A /32 base cannot be split into /120 (prefix not longer than base).
    """
    BASE = "2001:db8:1::/48"

    def setUp(self):
        self.calc = IPv6Calculator(executor=None)

    async def test_254_hosts_gives_120(self):
        subnets = await collect_all(self.calc.subnet_by_host_count(self.BASE, 254), limit=5)
        self.assertEqual(subnets[0].prefix, 120)
        self.assertEqual(subnets[0].usable, 254)

    async def test_first_subnet_network(self):
        subnets = await collect_all(self.calc.subnet_by_host_count(self.BASE, 254), limit=2)
        self.assertEqual(subnets[0].network, "2001:db8:1::")

    async def test_first_subnet_first_host(self):
        subnets = await collect_all(self.calc.subnet_by_host_count(self.BASE, 254), limit=2)
        self.assertEqual(subnets[0].first, "2001:db8:1::1")

    async def test_first_subnet_last_host(self):
        subnets = await collect_all(self.calc.subnet_by_host_count(self.BASE, 254), limit=2)
        self.assertEqual(subnets[0].last, "2001:db8:1::ff")

    async def test_second_subnet_network(self):
        subnets = await collect_all(self.calc.subnet_by_host_count(self.BASE, 254), limit=3)
        self.assertEqual(subnets[1].network, "2001:db8:1::100")

    async def test_65534_hosts_gives_112(self):
        subnets = await collect_all(self.calc.subnet_by_host_count(self.BASE, 65534), limit=1)
        self.assertEqual(subnets[0].prefix, 112)
        self.assertEqual(subnets[0].usable, 65534)

    async def test_no_overlap_first_10(self):
        subnets = await collect_all(self.calc.subnet_by_host_count(self.BASE, 254), limit=10)
        nets = [ipaddress.IPv6Network(f"{s.network}/{s.prefix}") for s in subnets[:10]]
        for i in range(len(nets)):
            for j in range(i + 1, len(nets)):
                self.assertFalse(nets[i].overlaps(nets[j]))

    async def test_prefix_in_every_subnet(self):
        subnets = await collect_all(self.calc.subnet_by_host_count(self.BASE, 254), limit=5)
        for s in subnets[:5]:
            self.assertEqual(s.prefix, 120)

    async def test_2_hosts_gives_126(self):
        subnets = await collect_all(self.calc.subnet_by_host_count(self.BASE, 2), limit=1)
        self.assertEqual(subnets[0].prefix, 126)
        self.assertEqual(subnets[0].usable, 2)

    async def test_first_host_is_network_plus_one(self):
        subnets = await collect_all(self.calc.subnet_by_host_count(self.BASE, 254), limit=5)
        for s in subnets[:5]:
            net_int   = int(ipaddress.IPv6Address(s.network))
            first_int = int(ipaddress.IPv6Address(s.first))
            self.assertEqual(first_int, net_int + 1)

    async def test_invalid_base_too_broad_raises(self):
        """A /32 base cannot host /120 subnets — must raise InvalidPrefixError."""
        # When evaluating async generators, exceptions are thrown upon consumption
        with self.assertRaises(InvalidPrefixError):
            gen = self.calc.subnet_by_host_count("2001:db8::/32", 254)
            await gen.__anext__()


# ═══════════════════════════════════════════════════════════════════════════════

class TestIPv6NetworkCount(unittest.IsolatedAsyncioTestCase):
    """IPv6 subnetting by network count."""

    def setUp(self):
        self.calc = IPv6Calculator(executor=None)

    async def test_8_networks_gives_35(self):
        subnets = await collect_all(self.calc.subnet_by_network_count("2001:db8::/32", 8))
        self.assertEqual(subnets[0].prefix, 35)

    async def test_8_networks_produces_8_subnets(self):
        subnets = await collect_all(self.calc.subnet_by_network_count("2001:db8::/32", 8))
        self.assertEqual(len(subnets), 8)

    async def test_subnet1_network(self):
        subnets = await collect_all(self.calc.subnet_by_network_count("2001:db8::/32", 8))
        self.assertEqual(subnets[0].network, "2001:db8::")


if __name__ == "__main__":
    unittest.main()
