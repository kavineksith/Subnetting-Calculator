"""
Subnetting Calculator - IPv4 & IPv6
Supports:
  - Subnetting by Host Count
  - Subnetting by Network Count
  - VLSM (Variable Length Subnet Masking)
Features:
  - Object-Oriented Design with Dunder methods
  - Generators (yields) for full memory optimization
  - Async programming with multiprocessing for parallel computation
  - Custom exceptions
"""

import ipaddress
import math
import asyncio
from concurrent.futures import ProcessPoolExecutor
import sys


# ─────────────────────────────────────────────
#  CUSTOM EXCEPTIONS
# ─────────────────────────────────────────────
class SubnetCalculatorError(Exception):
    """Base exception for Subnet Calculator."""
    pass


class AddressSpaceExhaustedError(SubnetCalculatorError):
    """Raised when VLSM cannot allocate further subnets due to space exhaustion."""
    pass


class InvalidPrefixError(SubnetCalculatorError):
    """Raised when an invalid or impossible prefix length is calculated or provided."""
    pass


from typing import Optional, Any

# ─────────────────────────────────────────────
#  OOP / DUNDER METHODS
# ─────────────────────────────────────────────
class SubnetResult:
    """Represents a computed subnet result."""
    
    # Type hints to resolve static type checking (Pylance) issues for dynamic attributes
    index: Optional[int]
    network: Optional[str]
    gateway: Optional[str]
    first: Optional[str]
    last: Optional[str]
    broadcast: Optional[str]
    mask: Optional[str]
    prefix: Optional[int]
    usable: Optional[int]
    block: Optional[int]
    name: Optional[str]
    requested: Optional[int]
    exhausted: Optional[bool]
    
    def __init__(self, **kwargs):
        self._data = kwargs
        for k, v in kwargs.items():
            setattr(self, k, v)
            
    def __str__(self):
        return str(self._data)
        
    def __repr__(self):
        return f"SubnetResult({self._data})"
        
    def __eq__(self, other):
        if isinstance(other, SubnetResult):
            return self._data == other._data
        elif isinstance(other, dict):
            return self._data == other
        return False
        
    def __iter__(self):
        return iter(self._data.items())
        
    def __getitem__(self, key):
        return self._data[key]
        
    def get(self, key, default=None):
        return self._data.get(key, default)


# ─────────────────────────────────────────────
#  HELPERS
# ─────────────────────────────────────────────
def bits_table_ipv4():
    header = "\n  Bit Value Table (IPv4 host bits)\n  "
    header += "  ".join(f"{2**i:<5}" for i in range(7, -1, -1)) + "\n  "
    header += "  ".join(f"{'1' if 2**i in [128,64,32,16,8,4,2,1] else '0':<5}" for i in range(7, -1, -1))
    return header


def next_power_of_2(n):
    """Return smallest power of 2 >= n."""
    p = 1
    while p < n:
        p <<= 1
    return p


def prefix_from_host_count(total_prefix_len, host_count):
    """Given a network's prefix length and desired hosts, return new prefix length."""
    needed = host_count + 2
    block = next_power_of_2(needed)
    host_bits = int(math.log2(block))
    new_prefix = 128 - host_bits if total_prefix_len > 32 else 32 - host_bits
    if new_prefix <= total_prefix_len:
        raise InvalidPrefixError(
            f"Requested host count {host_count} requires /{new_prefix} which is not longer than base /{total_prefix_len}."
        )
    return new_prefix, block - 2  # prefix, usable hosts


def prefix_from_network_count(base_prefix, network_count):
    """Given a base prefix and desired networks, return new prefix length."""
    bits_needed = math.ceil(math.log2(network_count)) if network_count > 1 else 1
    new_prefix = base_prefix + bits_needed
    return new_prefix


# ─────────────────────────────────────────────
#  MULTIPROCESSING WORKERS (Must be at module level)
# ─────────────────────────────────────────────
def compute_subnet_chunk_ipv4(network_str, new_prefix, usable, block_size, start_idx, end_idx):
    """Process-optimized worker function for computing a chunk of IPv4 subnets."""
    net = ipaddress.IPv4Network(network_str, strict=False)
    start_ip = int(net.network_address) + (start_idx * block_size)
    
    chunk_results = []
    for i in range(start_idx, end_idx):
        subnet = ipaddress.IPv4Network((start_ip, new_prefix))
        chunk_results.append({
            "index": i + 1,
            "network": str(subnet.network_address),
            "gateway": str(subnet.network_address + 1),
            "first": str(subnet.network_address + 2),
            "last": str(subnet.broadcast_address - 1),
            "broadcast": str(subnet.broadcast_address),
            "mask": str(subnet.netmask),
            "prefix": new_prefix,
            "usable": usable,
            "block": block_size,
        })
        start_ip += block_size
    return chunk_results


def compute_subnet_chunk_ipv6(network_str, new_prefix, usable, start_idx, end_idx):
    """Process-optimized worker function for computing a chunk of IPv6 subnets."""
    net = ipaddress.IPv6Network(network_str, strict=False)
    block_size = 2 ** (128 - new_prefix)
    start_ip = int(net.network_address) + (start_idx * block_size)
    
    chunk_results = []
    for i in range(start_idx, end_idx):
        subnet = ipaddress.IPv6Network((start_ip, new_prefix))
        chunk_results.append({
            "index": i + 1,
            "network": str(subnet.network_address),
            "first": str(subnet.network_address + 1),
            "last": str(subnet.broadcast_address),
            "prefix": new_prefix,
            "usable": usable,
        })
        start_ip += block_size
    return chunk_results


# ─────────────────────────────────────────────
#  CALCULATOR CLASSES
# ─────────────────────────────────────────────
class BaseCalculator:
    def __init__(self, executor=None):
        self.executor = executor
        self.chunk_size = 500

    async def _yield_chunks(self, worker_func, total_subnets, max_yield, *args):
        """Asynchronously yields SubnetResult objects using ProcessPoolExecutor."""
        loop = asyncio.get_running_loop()
        limit = min(total_subnets, max_yield) if max_yield else total_subnets
        
        for start_idx in range(0, limit, self.chunk_size):
            end_idx = min(start_idx + self.chunk_size, limit)
            if self.executor:
                # Parallel programming: dispatch pure-computation chunk to process pool
                chunk = await loop.run_in_executor(self.executor, worker_func, *args, start_idx, end_idx)
            else:
                chunk = worker_func(*args, start_idx, end_idx)
                await asyncio.sleep(0)  # yield control back to event loop
            
            for res_dict in chunk:
                yield SubnetResult(**res_dict)


class IPv4Calculator(BaseCalculator):
    
    async def subnet_by_host_count(self, network_str, host_count, max_yield=None):
        net = ipaddress.IPv4Network(network_str, strict=False)
        base_prefix = net.prefixlen
        new_prefix, usable = prefix_from_host_count(base_prefix, host_count)
        
        block_size = 2 ** (32 - new_prefix)
        # Usable hosts calculation: exclude network, broadcast, AND gateway
        usable = block_size - 3
        total_subnets = (2 ** (32 - base_prefix)) // block_size
        
        async for res in self._yield_chunks(compute_subnet_chunk_ipv4, total_subnets, max_yield, network_str, new_prefix, usable, block_size):
            yield res

    async def subnet_by_network_count(self, network_str, network_count, max_yield=None):
        net = ipaddress.IPv4Network(network_str, strict=False)
        base_prefix = net.prefixlen
        new_prefix = prefix_from_network_count(base_prefix, network_count)
        
        block_size = 2 ** (32 - new_prefix)
        usable = block_size - 3
        total_subnets = 2 ** (new_prefix - base_prefix)
        
        async for res in self._yield_chunks(compute_subnet_chunk_ipv4, total_subnets, max_yield, network_str, new_prefix, usable, block_size):
            yield res

    async def vlsm(self, network_str, host_requirements):
        """Yields VLSM allocations sequentially."""
        net = ipaddress.IPv4Network(network_str, strict=False)
        sorted_reqs = sorted(host_requirements, key=lambda x: x[1], reverse=True)
        current_address = int(net.network_address)
        max_address = int(net.broadcast_address)
        
        for name, hcount in sorted_reqs:
            needed = hcount + 2
            block = next_power_of_2(needed)
            host_bits = int(math.log2(block))
            prefix = 32 - host_bits
            usable = block - 3
            
            if current_address % block != 0:
                current_address += block - (current_address % block)
                
            if current_address + block - 1 > max_address:
                # Memory optimization: yield exhausted result instantly
                yield SubnetResult(name=name, requested=hcount, exhausted=True)
                continue
                
            subnet = ipaddress.IPv4Network(f"{ipaddress.IPv4Address(current_address)}/{prefix}")
            yield SubnetResult(
                name=name, requested=hcount, usable=usable, prefix=prefix,
                network=str(subnet.network_address), mask=str(subnet.netmask),
                gateway=str(subnet.network_address + 1), broadcast=str(subnet.broadcast_address),
                first=str(subnet.network_address + 2), last=str(subnet.broadcast_address - 1),
                exhausted=False, block=block
            )
            current_address += block
            await asyncio.sleep(0)  # yield event loop


class IPv6Calculator(BaseCalculator):
    
    async def subnet_by_host_count(self, network_str, host_count, max_yield=None):
        net = ipaddress.IPv6Network(network_str, strict=False)
        base_prefix = net.prefixlen
        new_prefix, usable = prefix_from_host_count(base_prefix, host_count)
        total_subnets = 2 ** (new_prefix - base_prefix)
        
        async for res in self._yield_chunks(compute_subnet_chunk_ipv6, total_subnets, max_yield, network_str, new_prefix, usable):
            yield res

    async def subnet_by_network_count(self, network_str, network_count, max_yield=None):
        net = ipaddress.IPv6Network(network_str, strict=False)
        base_prefix = net.prefixlen
        new_prefix = prefix_from_network_count(base_prefix, network_count)
        usable = (2 ** (128 - new_prefix)) - 1
        total_subnets = 2 ** (new_prefix - base_prefix)
        
        async for res in self._yield_chunks(compute_subnet_chunk_ipv6, total_subnets, max_yield, network_str, new_prefix, usable):
            yield res

    async def vlsm(self, network_str, prefix_requirements):
        net = ipaddress.IPv6Network(network_str, strict=False)
        sorted_reqs = sorted(prefix_requirements, key=lambda x: x[1])
        current_address = int(net.network_address)
        max_address = int(net.broadcast_address)
        
        for name, plen in sorted_reqs:
            block = 2 ** (128 - plen)
            if current_address % block != 0:
                current_address += block - (current_address % block)
            if current_address + block - 1 > max_address:
                yield SubnetResult(name=name, prefix=plen, exhausted=True)
                continue
            
            subnet = ipaddress.IPv6Network(f"{ipaddress.IPv6Address(current_address)}/{plen}")
            yield SubnetResult(
                name=name, prefix=plen, network=str(subnet.network_address),
                first=str(subnet.network_address + 1), last=str(subnet.broadcast_address),
                exhausted=False
            )
            current_address += block
            await asyncio.sleep(0)


# ─────────────────────────────────────────────
#  DISPLAY FORMATTERS (Consuming Generators)
# ─────────────────────────────────────────────

async def display_ipv4_host_count(executor, network_str, host_count):
    calc = IPv4Calculator(executor)
    try:
        net = ipaddress.IPv4Network(network_str, strict=False)
        base_prefix = net.prefixlen
        new_prefix, _ = prefix_from_host_count(base_prefix, host_count)
        block_size = 2 ** (32 - new_prefix)
        subnet_mask = ipaddress.IPv4Network(f"0.0.0.0/{new_prefix}").netmask
        total_subnets = (2 ** (32 - base_prefix)) // block_size
        usable = block_size - 3

        print("\n" + "=" * 70)
        print("  IPv4 — SUBNETTING BY HOST COUNT")
        print("=" * 70)
        print(f"  Network        : {net}")
        print(f"  Default mask   : {net.netmask}")
        print(f"  Host count req : {host_count}")
        print(f"  Block size     : {block_size}  (next power of 2 ≥ {host_count + 2})")
        print(f"  New prefix     : /{new_prefix}  →  subnet mask: {subnet_mask}")
        print(f"  Usable hosts   : {usable} per subnet")
        print(f"  Subnets created: {total_subnets}")
        
        print(f"\n  Bit values : " + " ".join(f"{2**(7-i):<4}" for i in range(8)))
        mask_octet = int(str(subnet_mask).split('.')[-1])
        bits_row   = " ".join(f"{'1' if (mask_octet >> (7-i)) & 1 else '0':<4}" for i in range(8))
        print(f"  Mask bits  : {bits_row}")
        print(f"\n  Subnet bits borrowed: {new_prefix - base_prefix}  |  Host bits remaining: {32 - new_prefix}")
        
        print(f"\n  ⓘ  Note: The gateway (first usable IP after the network address) is reserved")
        print(f"      for the router interface and excluded from the assignable host range.")
        print(f"      Usable host count = block size − 3 (network + broadcast + gateway).")
        
        header = f"\n  {'#':<4} {'Network':<20} {'Gateway':<20} {'Broadcast':<20} {'Host Range':<30} {'Usable'}"
        print(header)
        print("  " + "-" * (len(header) - 2))
        
        async for r in calc.subnet_by_host_count(network_str, host_count):
            print(f"  {r.index:<4} {r.network:<20} {r.gateway:<20} {r.broadcast:<20} {r.first} - {r.last:<14} {r.usable}")
    except SubnetCalculatorError as e:
        print(f"  ✗ Error: {e}")
    print()


async def display_ipv4_network_count(executor, network_str, network_count):
    calc = IPv4Calculator(executor)
    try:
        net = ipaddress.IPv4Network(network_str, strict=False)
        base_prefix = net.prefixlen
        new_prefix = prefix_from_network_count(base_prefix, network_count)
        
        block_size = 2 ** (32 - new_prefix)
        usable = block_size - 3
        subnet_mask = ipaddress.IPv4Network(f"0.0.0.0/{new_prefix}").netmask
        bits_needed = new_prefix - base_prefix
        actual_nets = 2 ** bits_needed

        print("\n" + "=" * 70)
        print("  IPv4 — SUBNETTING BY NETWORK COUNT")
        print("=" * 70)
        print(f"  Network         : {net}")
        print(f"  Default mask    : {net.netmask}")
        print(f"  Networks req    : {network_count}")
        print(f"  Bits borrowed   : {bits_needed}  →  {actual_nets} subnets created")
        print(f"  New prefix      : /{new_prefix}  →  subnet mask: {subnet_mask}")
        print(f"  Block size      : {block_size}")
        print(f"  Usable hosts    : {usable} per subnet")
        
        print(f"\n  Bit values : " + " ".join(f"{2**(7-i):<4}" for i in range(8)))
        mask_octet = int(str(subnet_mask).split('.')[-1]) if new_prefix > 24 else 0
        if new_prefix <= 24:
            parts = str(subnet_mask).split('.')
            mask_octet = int(parts[new_prefix // 8 - 1]) if new_prefix % 8 == 0 else int(parts[new_prefix // 8])
        bits_row = " ".join(f"{'1' if (mask_octet >> (7-i)) & 1 else '0':<4}" for i in range(8))
        print(f"  Mask bits  : {bits_row}")
        
        print(f"\n  ⓘ  Note: The gateway (first usable IP after the network address) is reserved")
        print(f"      for the router interface and excluded from the assignable host range.")
        print(f"      Usable host count = block size − 3 (network + broadcast + gateway).")
        
        header = f"\n  {'#':<4} {'Network':<22} {'Gateway':<22} {'Host Range':<35} {'Broadcast':<20} {'Usable'}"
        print(header)
        print("  " + "-" * (len(header) - 2))
        
        async for r in calc.subnet_by_network_count(network_str, network_count):
            print(f"  {r.index:<4} {r.network:<22} {r.gateway:<22} {r.first} - {r.last:<20} {r.broadcast:<20} {r.usable}")
    except SubnetCalculatorError as e:
        print(f"  ✗ Error: {e}")
    print()


async def display_ipv4_vlsm(executor, network_str, host_requirements):
    calc = IPv4Calculator(executor)
    try:
        net = ipaddress.IPv4Network(network_str, strict=False)
        print("\n" + "=" * 70)
        print("  IPv4 — VLSM (Variable Length Subnet Masking)")
        print("=" * 70)
        print(f"  Base Network : {net}")
        print(f"  Requirements : {len(host_requirements)} subnets")
        print()
        
        print(f"  ⓘ  Note: The gateway (first usable IP after the network address) is reserved")
        print(f"      for the router interface and excluded from the assignable host range.")
        print(f"      Usable host count = block size − 3 (network + broadcast + gateway).")
        
        header = f"\n  {'Subnet':<14} {'Req':<6} {'Usable':<8} {'Prefix':<8} {'Network':<20} {'Mask':<18} {'Gateway':<20} {'Broadcast':<20} {'Host Range'}"
        print(header)
        print("  " + "-" * (len(header) - 2))
        
        async for r in calc.vlsm(network_str, host_requirements):
            if r.exhausted:
                print(f"  ✗ Cannot allocate /{r.prefix} for '{r.name}' — address space exhausted!")
            else:
                print(f"  {r.name:<14} {r.requested:<6} {r.usable:<8} {'/' + str(r.prefix):<8} "
                      f"{r.network:<20} {r.mask:<18} {r.gateway:<20} {r.broadcast:<20} {r.first} – {r.last}")
    except SubnetCalculatorError as e:
        print(f"  ✗ Error: {e}")
    print()


async def display_ipv6_host_count(executor, network_str, host_count):
    calc = IPv6Calculator(executor)
    try:
        net = ipaddress.IPv6Network(network_str, strict=False)
        base_prefix = net.prefixlen
        new_prefix, _ = prefix_from_host_count(base_prefix, host_count)
        
        needed = host_count + 2
        block = next_power_of_2(needed)
        usable = block - 2
        block_count = 2 ** (new_prefix - base_prefix)

        print("\n" + "=" * 70)
        print("  IPv6 — SUBNETTING BY HOST COUNT")
        print("=" * 70)
        print(f"  Network        : {net}")
        print(f"  Host count req : {host_count}")
        print(f"  Block size     : {block}")
        print(f"  New prefix     : /{new_prefix}")
        print(f"  Usable addrs   : {usable} per subnet  (all except network address)")
        print(f"  Subnets created: {block_count}")

        header = f"\n  {'#':<4} {'Network':<42} {'First Host':<42} {'Last Host':<42} {'Prefix'}"
        print(header)
        print("  " + "-" * (len(header) - 2))
        
        count = 0
        async for r in calc.subnet_by_host_count(network_str, host_count, max_yield=20):
            print(f"  {r.index:<4} {r.network:<42} {r.first:<42} {r.last:<42} /{r.prefix}")
            count += 1
            if count >= 20:
                break
                
        if block_count > 20:
            print(f"  ... ({block_count - 20} more subnets not shown)")
    except SubnetCalculatorError as e:
        print(f"  ✗ Error: {e}")
    print()


async def display_ipv6_network_count(executor, network_str, network_count):
    calc = IPv6Calculator(executor)
    try:
        net = ipaddress.IPv6Network(network_str, strict=False)
        base_prefix = net.prefixlen
        bits_needed  = math.ceil(math.log2(network_count)) if network_count > 1 else 1
        new_prefix   = base_prefix + bits_needed
        actual_nets  = 2 ** bits_needed
        host_bits    = 128 - new_prefix
        usable       = (2 ** host_bits) - 1

        print("\n" + "=" * 70)
        print("  IPv6 — SUBNETTING BY NETWORK COUNT")
        print("=" * 70)
        print(f"  Network         : {net}")
        print(f"  Networks req    : {network_count}")
        print(f"  Bits borrowed   : {bits_needed}  →  {actual_nets} subnets created")
        print(f"  New prefix      : /{new_prefix}")
        print(f"  Usable addrs    : {usable} per subnet")

        header = f"\n  {'#':<4} {'Network':<42} {'First Host':<42} {'Last Host':<42} {'Prefix'}"
        print(header)
        print("  " + "-" * (len(header) - 2))
        
        count = 0
        async for r in calc.subnet_by_network_count(network_str, network_count, max_yield=20):
            print(f"  {r.index:<4} {r.network:<42} {r.first:<42} {r.last:<42} /{r.prefix}")
            count += 1
            if count >= 20:
                break
                
        if actual_nets > 20:
            print(f"  ... ({actual_nets - 20} more subnets not shown)")
    except SubnetCalculatorError as e:
        print(f"  ✗ Error: {e}")
    print()


async def display_ipv6_vlsm(executor, network_str, prefix_requirements):
    calc = IPv6Calculator(executor)
    try:
        net = ipaddress.IPv6Network(network_str, strict=False)
        print("\n" + "=" * 70)
        print("  IPv6 — VLSM (Variable Length Subnet Masking)")
        print("=" * 70)
        print(f"  Base Network : {net}")
        print()

        header = f"  {'Name':<16} {'Prefix':<8} {'Network':<42} {'First Host':<42} {'Last Host'}"
        print(header)
        print("  " + "-" * (len(header) - 2))
        
        async for r in calc.vlsm(network_str, prefix_requirements):
            if r.exhausted:
                print(f"  ✗ Cannot allocate /{r.prefix} for '{r.name}' — address space exhausted!")
            else:
                print(f"  {r.name:<16} {'/' + str(r.prefix):<8} {r.network:<42} {r.first:<42} {r.last}")
    except SubnetCalculatorError as e:
        print(f"  ✗ Error: {e}")
    print()


# ─────────────────────────────────────────────
#  INTERACTIVE MENU
# ─────────────────────────────────────────────
async def get_host_requirements():
    reqs = []
    loop = asyncio.get_running_loop()
    n_str = await loop.run_in_executor(None, input, "  How many subnets? ")
    n = int(n_str)
    for i in range(n):
        name = await loop.run_in_executor(None, input, f"  Subnet {i+1} name : ")
        count_str = await loop.run_in_executor(None, input, f"  Hosts needed   : ")
        reqs.append((name, int(count_str)))
    return reqs


async def get_ipv6_prefix_requirements():
    reqs = []
    loop = asyncio.get_running_loop()
    n_str = await loop.run_in_executor(None, input, "  How many subnets? ")
    n = int(n_str)
    for i in range(n):
        name = await loop.run_in_executor(None, input, f"  Subnet {i+1} name   : ")
        plen_str = await loop.run_in_executor(None, input, f"  Prefix length (/?) : ")
        reqs.append((name, int(plen_str)))
    return reqs


async def interactive_main():
    print("\n╔══════════════════════════════════════════════════════════════════╗")
    print("║          SUBNETTING CALCULATOR — IPv4 & IPv6                    ║")
    print("╚══════════════════════════════════════════════════════════════════╝")

    loop = asyncio.get_running_loop()
    
    # ProcessPoolExecutor wraps all heavy computing tasks across modes
    with ProcessPoolExecutor() as executor:
        while True:
            print("\n  ── MAIN MENU ──")
            print("  [1]  IPv4 — Subnet by Host Count")
            print("  [2]  IPv4 — Subnet by Network Count")
            print("  [3]  IPv4 — VLSM")
            print("  [4]  IPv6 — Subnet by Host Count")
            print("  [5]  IPv6 — Subnet by Network Count")
            print("  [6]  IPv6 — VLSM")
            print("  [0]  Exit")
            
            choice = await loop.run_in_executor(None, input, "\n  Select option: ")
            choice = choice.strip()
            
            if choice == "0":
                print("\n  Goodbye!\n")
                break
            elif choice == "1":
                net = await loop.run_in_executor(None, input, "  Enter IPv4 network (e.g. 192.168.100.0/24) : ")
                hc_str = await loop.run_in_executor(None, input, "  Enter required host count per subnet        : ")
                await display_ipv4_host_count(executor, net.strip(), int(hc_str))
            elif choice == "2":
                net = await loop.run_in_executor(None, input, "  Enter IPv4 network (e.g. 192.168.100.0/24) : ")
                nc_str = await loop.run_in_executor(None, input, "  Enter required number of networks           : ")
                await display_ipv4_network_count(executor, net.strip(), int(nc_str))
            elif choice == "3":
                net = await loop.run_in_executor(None, input, "  Enter IPv4 base network (e.g. 192.168.100.0/24) : ")
                reqs = await get_host_requirements()
                await display_ipv4_vlsm(executor, net.strip(), reqs)
            elif choice == "4":
                net = await loop.run_in_executor(None, input, "  Enter IPv6 network (e.g. 2001:db8::/32) : ")
                hc_str = await loop.run_in_executor(None, input, "  Enter required host count per subnet     : ")
                await display_ipv6_host_count(executor, net.strip(), int(hc_str))
            elif choice == "5":
                net = await loop.run_in_executor(None, input, "  Enter IPv6 network (e.g. 2001:db8::/32) : ")
                nc_str = await loop.run_in_executor(None, input, "  Enter required number of networks        : ")
                await display_ipv6_network_count(executor, net.strip(), int(nc_str))
            elif choice == "6":
                net = await loop.run_in_executor(None, input, "  Enter IPv6 base network (e.g. 2001:db8::/32) : ")
                reqs = await get_ipv6_prefix_requirements()
                await display_ipv6_vlsm(executor, net.strip(), reqs)
            else:
                print("  ✗ Invalid option. Please try again.")


async def run_demo():
    print("\n" + "★" * 70)
    print("  DEMO — Reproducing handwritten examples exactly")
    print("★" * 70)

    # We use ProcessPoolExecutor for demonstration of parallel processing
    with ProcessPoolExecutor() as executor:
        await display_ipv4_host_count(executor, "192.168.100.0/24", 30)
        await display_ipv4_network_count(executor, "192.168.100.0/24", 3)
        await display_ipv4_vlsm(executor, "192.168.100.0/24", [
            ("Eng Dept",    50),
            ("HR Dept",     25),
            ("Finance",     10),
            ("Management",   5),
            ("WAN Link",     2),
        ])
        await display_ipv6_host_count(executor, "2001:db8::/32", 254)
        await display_ipv6_network_count(executor, "2001:db8::/32", 8)
        await display_ipv6_vlsm(executor, "2001:db8::/32", [
            ("Region A", 48),
            ("Region B", 48),
            ("Site X",   64),
            ("Site Y",   64),
            ("Link 1",   127),
        ])


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "demo":
        asyncio.run(run_demo())
    else:
        asyncio.run(interactive_main())
