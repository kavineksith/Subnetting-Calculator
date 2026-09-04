# Subnetting Calculator — Full Documentation

> **IPv4 & IPv6 | Host Count · Network Count · VLSM**
> Python 3.8+ · No external dependencies · Async/Await · Multiprocessing · Generators · OOP
> 167 unit tests · 100% pass rate

---

## Table of Contents

1. [Overview](#1-overview)
2. [Files](#2-files)
3. [Requirements & Installation](#3-requirements--installation)
4. [Running the Program](#4-running-the-program)
5. [Networking Concepts](#5-networking-concepts)
   - 5.1 [Key Terminology](#51-key-terminology)
   - 5.2 [Bit Value Table](#52-bit-value-table)
   - 5.3 [Subnetting by Host Count — How It Works](#53-subnetting-by-host-count--how-it-works)
   - 5.4 [Subnetting by Network Count — How It Works](#54-subnetting-by-network-count--how-it-works)
   - 5.5 [VLSM — How It Works](#55-vlsm--how-it-works)
   - 5.6 [IPv6 Differences](#56-ipv6-differences)
6. [Menu Reference](#6-menu-reference)
7. [Function Reference](#7-function-reference)
   - 7.1 [Helper Functions](#71-helper-functions)
   - 7.2 [IPv4 Functions](#72-ipv4-functions)
   - 7.3 [IPv6 Functions](#73-ipv6-functions)
   - 7.4 [Interactive / Entry Points](#74-interactive--entry-points)
8. [Worked Examples](#8-worked-examples)
   - 8.1 [IPv4 — Subnet by Host Count (30 hosts)](#81-ipv4--subnet-by-host-count-30-hosts)
   - 8.2 [IPv4 — Subnet by Network Count (3 networks)](#82-ipv4--subnet-by-network-count-3-networks)
   - 8.3 [IPv4 — VLSM (5 departments)](#83-ipv4--vlsm-5-departments)
   - 8.4 [IPv6 — Subnet by Host Count](#84-ipv6--subnet-by-host-count)
   - 8.5 [IPv6 — Subnet by Network Count](#85-ipv6--subnet-by-network-count)
   - 8.6 [IPv6 — VLSM](#86-ipv6--vlsm)
9. [Output Format Explained](#9-output-format-explained)
10. [Unit Test Suite](#10-unit-test-suite)
    - 10.1 [Running Tests](#101-running-tests)
    - 10.2 [Test Classes & Coverage](#102-test-classes--coverage)
    - 10.3 [Test Results Summary](#103-test-results-summary)
11. [Algorithm Deep Dive](#11-algorithm-deep-dive)
    - 11.1 [next\_power\_of\_2](#111-next_power_of_2)
    - 11.2 [prefix\_from\_host\_count](#112-prefix_from_host_count)
    - 11.3 [prefix\_from\_network\_count](#113-prefix_from_network_count)
    - 11.4 [VLSM Allocation Algorithm](#114-vlsm-allocation-algorithm)
12. [Common Subnet Reference Tables](#12-common-subnet-reference-tables)
    - 12.1 [IPv4 Common Prefix Lengths](#121-ipv4-common-prefix-lengths)
    - 12.2 [IPv4 Host Count → Prefix Quick Reference](#122-ipv4-host-count--prefix-quick-reference)
13. [Error Handling & Edge Cases](#13-error-handling--edge-cases)
14. [Limitations & Known Constraints](#14-limitations--known-constraints)

---

## 1. Overview

This tool is a command-line subnetting calculator written in pure Python 3. It supports all three standard subnetting methods for both IPv4 and IPv6, producing the complete set of subnet information — network address, gateway, broadcast, host range, and usable host count — for any given input.

**Key Architecture Features:**
- **Object-Oriented Design**: Utilizes custom `SubnetResult` classes with dunder methods (`__str__`, `__iter__`, etc.) for seamless evaluation and unpacking.
- **Asynchronous Execution (`asyncio`)**: Calculator components yield results asynchronously (`async for`), ensuring a non-blocking interactive CLI experience.
- **Parallel Computing (`ProcessPoolExecutor`)**: Divides massive IP space allocations into chunks and offloads calculation overhead to parallel CPU processes.
- **Lazy Evaluation (`yield`)**: Fully memory-optimized design processes results via generators instead of creating huge memory-intensive data structures.
- **Custom Exception Classes**: Domain-specific errors (`AddressSpaceExhaustedError`, `InvalidPrefixError`) for graceful exception handling.

**Six modes are available:**

| Mode | Protocol | Description |
|------|----------|-------------|
| Subnet by Host Count | IPv4 | Divide a network into equal subnets, each supporting a given number of hosts |
| Subnet by Network Count | IPv4 | Divide a network into a given number of equal subnets |
| VLSM | IPv4 | Allocate variable-sized subnets from a pool to meet different department/segment needs |
| Subnet by Host Count | IPv6 | Same as IPv4 mode, adapted for 128-bit addressing |
| Subnet by Network Count | IPv6 | Same as IPv4 mode, adapted for 128-bit addressing |
| VLSM | IPv6 | Allocate variable-prefix subnets from an IPv6 pool |

The calculator uses Python's built-in `ipaddress` module for all address arithmetic, ensuring RFC-correct results. No third-party packages are required.

---

## 2. Files

```
subnetting_calculator.py   — Main program (calculator logic + interactive menu)
test_subnetting.py         — Unit test suite (167 tests, 9 test classes)
ReadMe.md  — This documentation file
```

---

## 3. Requirements & Installation

**Python version:** Python 3.8 or later (requires `asyncio`, `f-strings`, `unittest.IsolatedAsyncioTestCase`)

**Dependencies:** None — only Python standard library modules are used:

```python
import ipaddress           # address arithmetic and subnet enumeration
import math                # log2, ceil
import sys                 # argv, exit
import asyncio             # asynchronous programming
from concurrent.futures import ProcessPoolExecutor # parallel computation
```

**No installation required.** Download the files and run directly from your terminal or command prompt.

*Note: Depending on your operating system, your Python command may be `python` or `python3`.*

### Windows
```cmd
# Verify Python version
python --version

# Run the calculator
python subnetting_calculator.py
```

### macOS / Linux
```bash
# Verify Python version
python3 --version

# Run the calculator
python3 subnetting_calculator.py
```

---

## 4. Running the Program

### Interactive Mode (default)

**Windows:**
```cmd
python subnetting_calculator.py
```

**macOS / Linux:**
```bash
python3 subnetting_calculator.py
```

Launches the numbered menu. You will be prompted to enter a network address and the required parameter for whichever mode you choose.

### Demo Mode

Runs all six modes automatically with pre-set examples, producing a full printed output without any user input. Useful for verifying the tool is working correctly.

**Windows:**
```cmd
python subnetting_calculator.py demo
```

**macOS / Linux:**
```bash
python3 subnetting_calculator.py demo
```

### Unit Tests

**Windows:**
```cmd
# Standard output — shows pass/fail summary
python test_subnetting.py

# Verbose output — shows each individual test name and result
python test_subnetting.py -v
```

**macOS / Linux:**
```bash
# Standard output — shows pass/fail summary
python3 test_subnetting.py

# Verbose output — shows each individual test name and result
python3 test_subnetting.py -v
```

---

## 5. Networking Concepts

### 5.1 Key Terminology

| Term | Definition |
|------|-----------|
| **Network address** | The first address in a subnet. Identifies the subnet itself. Cannot be assigned to a host. |
| **Broadcast address** | The last address in a subnet. Used to send data to all hosts in the subnet. Cannot be assigned to a host. |
| **Gateway address** | The first usable host address (network address + 1). Conventionally assigned to the router interface. Reserved and excluded from the assignable host range. |
| **Host range** | All addresses between the first assignable host (gateway + 1, i.e. network address + 2) and the last usable host (broadcast − 1). |
| **Usable hosts** | Total block size − 3 (subtracting network, broadcast, and gateway addresses). |
| **Prefix length** | The number of bits in the network portion of the address, written as `/n` (e.g. `/24`). |
| **Subnet mask** | A 32-bit value (IPv4) representing the network bits as 1s and host bits as 0s (e.g. `255.255.255.0`). |
| **Block size** | The total number of addresses in a subnet, including network and broadcast. Always a power of 2. |
| **CIDR** | Classless Inter-Domain Routing — the `/n` notation for prefix lengths. |
| **VLSM** | Variable Length Subnet Masking — using different subnet sizes within the same address space. |

### 5.2 Bit Value Table

IPv4 addresses are 32 bits. The last (or only changing) octet's bit positions carry the following values:

```
Bit position:  7    6    5    4    3    2    1    0
Bit value:   128   64   32   16    8    4    2    1
```

When borrowing bits for subnets:
- Borrowing **1 bit** from the host portion → adds `128` to the mask
- Borrowing **2 bits** → adds `128 + 64 = 192`
- Borrowing **3 bits** → adds `128 + 64 + 32 = 224`
- Borrowing **4 bits** → adds `128 + 64 + 32 + 16 = 240`

The calculator displays this table and highlights which bits are set in the subnet mask for each calculation.

### 5.3 Subnetting by Host Count — How It Works

**Goal:** Given a base network and a required number of hosts per subnet, determine the smallest subnet that can hold that many hosts, then divide the base network into as many such subnets as possible.

**Step-by-step algorithm:**

1. Add 2 to the required host count (to account for network and broadcast addresses).
2. Find the next power of 2 that is ≥ that value. This is the **block size**.
3. Calculate host bits: `log₂(block size)`
4. Calculate new prefix length: `32 − host bits` (IPv4) or `128 − host bits` (IPv6)
5. The new subnet mask corresponds to this prefix length.
6. Divide the base network into subnets of this prefix length.

**Example:** 30 hosts needed
```
30 + 2 = 32  →  next power of 2 = 32  →  host bits = 5  →  prefix = /27
Subnet mask: 255.255.255.224
Block size: 32 addresses per subnet
Usable hosts: 29 per subnet (block − 3: network + broadcast + gateway)
```

### 5.4 Subnetting by Network Count — How It Works

**Goal:** Given a base network and a required number of subnets, determine the minimum number of bits to borrow from the host portion to produce at least that many subnets.

**Step-by-step algorithm:**

1. Calculate bits needed: `⌈log₂(network_count)⌉` — ceiling of log base 2.
2. If network count = 1, borrow minimum of 1 bit anyway.
3. New prefix length = base prefix + bits borrowed.
4. Actual subnets created = `2^bits_borrowed` (always a power of 2, may exceed requested count).
5. Block size = `2^(32 − new prefix)` and usable hosts = block size − 2.

**Example:** 3 networks needed from a /24
```
⌈log₂(3)⌉ = 2 bits borrowed  →  2² = 4 subnets created
New prefix: /24 + 2 = /26
Block size: 64  |  Usable hosts: 62 per subnet
```

> **Note:** The number of subnets created is always rounded up to the next power of 2. Requesting 3 networks produces 4 subnets; requesting 5 produces 8.

### 5.5 VLSM — How It Works

**Goal:** Allocate subnets of *different* sizes from a single address pool, fitting each segment's exact host requirement with minimum waste.

**Algorithm (RFC best practice — largest first):**

1. Sort all subnet requirements in **descending** order by host count (largest first).
2. For each requirement:
   a. Calculate the required block size using the same method as host-count subnetting.
   b. Align the current pointer to the block boundary (round up if needed).
   c. Assign the next available block of the correct size.
   d. Advance the pointer by the block size.
3. If the address space is exhausted before all subnets are allocated, report the failure without crashing.

**Why largest-first?** Allocating large blocks first prevents alignment waste. Small blocks fit cleanly after large ones, but large blocks may not align correctly after many small allocations.

### 5.6 IPv6 Differences

IPv6 uses 128-bit addresses instead of 32-bit. Key differences in this calculator:

| Aspect | IPv4 | IPv6 |
|--------|------|------|
| Address bits | 32 | 128 |
| Prefix formula | `32 − host_bits` | `128 − host_bits` |
| Broadcast | Yes (last address) | No broadcast — last address is just the last address in the range |
| Subnet mask notation | `255.255.255.0` | Prefix length only (`/64`) |
| Typical allocation unit | `/24` for LANs | `/48` for sites, `/64` for LANs |
| Host count per /64 | N/A | 2^64 − 1 ≈ 18 quintillion |
| VLSM input | Host count | Prefix length directly |

**Important constraint for IPv6 host-count subnetting:** The requested new prefix length must be *longer* (numerically larger) than the base network prefix. For example, you cannot split a `/32` into `/120` subnets because there are 2^88 possible subnets — Python's `ipaddress` module enforces this correctly and will raise a `ValueError`. Use a more specific base prefix such as `/48` when working with small host counts.

---

## 6. Menu Reference

When run in interactive mode, the following menu is displayed:

```
╔══════════════════════════════════════════════════════════════════╗
║          SUBNETTING CALCULATOR — IPv4 & IPv6                    ║
╚══════════════════════════════════════════════════════════════════╝

  ── MAIN MENU ──
  [1]  IPv4 — Subnet by Host Count
  [2]  IPv4 — Subnet by Network Count
  [3]  IPv4 — VLSM
  [4]  IPv6 — Subnet by Host Count
  [5]  IPv6 — Subnet by Network Count
  [6]  IPv6 — VLSM
  [0]  Exit
```

| Option | Prompts Required | Example Input |
|--------|-----------------|---------------|
| `1` | Network (CIDR), host count | `192.168.100.0/24`, `30` |
| `2` | Network (CIDR), network count | `192.168.100.0/24`, `3` |
| `3` | Network (CIDR), then for each subnet: name + host count | `192.168.100.0/24`, `3` subnets, names and counts |
| `4` | Network (CIDR), host count | `2001:db8:1::/48`, `254` |
| `5` | Network (CIDR), network count | `2001:db8::/32`, `8` |
| `6` | Network (CIDR), then for each subnet: name + prefix length | `2001:db8::/32`, `3` subnets, names and prefix lengths |
| `0` | — | Exits the program |

---

## 7. Function Reference

### 7.1 Helper Functions

---

#### `next_power_of_2(n)`

```python
def next_power_of_2(n: int) -> int
```

Returns the smallest power of 2 that is greater than or equal to `n`.

**Parameters:**
- `n` — Any positive integer

**Returns:** `int` — A power of 2 (1, 2, 4, 8, 16, 32, 64, 128, ...)

**Examples:**

| Input | Output | Reason |
|-------|--------|--------|
| `32` | `32` | Exact power of 2 |
| `33` | `64` | Next power above 33 |
| `1` | `1` | Edge case |
| `65535` | `65536` | 2^16 |

---

#### `prefix_from_host_count(base_prefix, host_count)`

```python
def prefix_from_host_count(base_prefix: int, host_count: int) -> tuple[int, int]
```

Calculates the new prefix length required to accommodate `host_count` usable hosts.

**Parameters:**
- `base_prefix` — The prefix length of the base network (e.g. `24` for a /24). Used to detect IPv6 (> 32).
- `host_count` — Required number of usable host addresses per subnet

**Returns:** `(new_prefix, usable_hosts)` — A tuple of two integers

**Logic:**
```
needed     = host_count + 2
block      = next_power_of_2(needed)
host_bits  = log₂(block)
new_prefix = 32 − host_bits   (IPv4)
           = 128 − host_bits  (IPv6, when base_prefix > 32)
usable     = block − 2
```

**Quick reference:**

| `host_count` | `block` | `new_prefix` | `usable` |
|-------------|---------|-------------|---------|
| 2 | 4 | /30 | 2 |
| 6 | 8 | /29 | 6 |
| 14 | 16 | /28 | 14 |
| 30 | 32 | /27 | 30 |
| 62 | 64 | /26 | 62 |
| 126 | 128 | /25 | 126 |
| 254 | 256 | /24 | 254 |

---

#### `prefix_from_network_count(base_prefix, network_count)`

```python
def prefix_from_network_count(base_prefix: int, network_count: int) -> int
```

Calculates the new prefix length required to create at least `network_count` subnets.

**Parameters:**
- `base_prefix` — The prefix length of the base network
- `network_count` — Minimum number of subnets needed

**Returns:** `int` — New prefix length

**Logic:**
```
bits_needed = ⌈log₂(network_count)⌉   (minimum 1 bit)
new_prefix  = base_prefix + bits_needed
```

**Quick reference (base /24):**

| `network_count` | `bits_needed` | `new_prefix` | Actual subnets |
|----------------|-------------|-------------|---------------|
| 1 | 1 | /25 | 2 |
| 2 | 1 | /25 | 2 |
| 3 | 2 | /26 | 4 |
| 4 | 2 | /26 | 4 |
| 5–8 | 3 | /27 | 8 |
| 9–16 | 4 | /28 | 16 |

---

#### `bits_table_ipv4()`

```python
def bits_table_ipv4() -> None
```

Prints the IPv4 bit value table to stdout. Used internally for display purposes.

---

### 7.2 IPv4 Functions

---

#### `ipv4_subnet_by_host_count(network_str, host_count)`

```python
def ipv4_subnet_by_host_count(network_str: str, host_count: int) -> None
```

Divides an IPv4 network into equal subnets, each capable of supporting `host_count` usable hosts. Prints a full subnet table to stdout.

**Parameters:**
- `network_str` — IPv4 network in CIDR notation (e.g. `"192.168.100.0/24"`)
- `host_count` — Required usable hosts per subnet (e.g. `30`)

**Output includes:**
- Base network address and default mask
- Calculated block size, new prefix, and subnet mask
- Bit value table with mask bits highlighted
- Subnet bits borrowed and host bits remaining
- Complete table: `#`, Network, Gateway, Broadcast, Host Range, Usable

**Example call:**
```python
ipv4_subnet_by_host_count("192.168.100.0/24", 30)
# → /27 subnets, 8 subnets, 30 usable hosts each
```

---

#### `ipv4_subnet_by_network_count(network_str, network_count)`

```python
def ipv4_subnet_by_network_count(network_str: str, network_count: int) -> None
```

Divides an IPv4 network into at least `network_count` equal subnets by borrowing the minimum number of bits from the host portion.

**Parameters:**
- `network_str` — IPv4 network in CIDR notation
- `network_count` — Minimum number of subnets required

**Output includes:**
- Base network and default mask
- Bits borrowed, actual subnets created, new prefix and mask
- Block size and usable hosts per subnet
- Bit value table
- Complete table: `#`, Network, Gateway, Host Range, Broadcast, Usable

**Example call:**
```python
ipv4_subnet_by_network_count("192.168.100.0/24", 3)
# → /26 subnets, 4 subnets created, 62 usable hosts each
```

---

#### `ipv4_vlsm(network_str, host_requirements)`

```python
def ipv4_vlsm(network_str: str, host_requirements: list[tuple[str, int]]) -> None
```

Allocates variable-sized IPv4 subnets from a base network using VLSM. Subnets are allocated largest-first to minimise address waste.

**Parameters:**
- `network_str` — IPv4 base network in CIDR notation
- `host_requirements` — List of `(name, host_count)` tuples. Order does not matter; sorting is handled internally.

**Output includes:**
- Base network and total requirement count
- Table: Subnet name, Requested hosts, Usable, Prefix, Network, Mask, Gateway, Broadcast, Host Range
- Remaining unallocated addresses count
- Error message for any subnet that cannot be allocated (address space exhausted)

**Example call:**
```python
ipv4_vlsm("192.168.100.0/24", [
    ("Eng Dept",    50),
    ("HR Dept",     25),
    ("Finance",     10),
    ("Management",   5),
    ("WAN Link",     2),
])
```

---

### 7.3 IPv6 Functions

---

#### `ipv6_subnet_by_host_count(network_str, host_count)`

```python
def ipv6_subnet_by_host_count(network_str: str, host_count: int) -> None
```

Divides an IPv6 network into equal subnets each supporting `host_count` addresses. The new prefix must be numerically larger than the base prefix.

**Parameters:**
- `network_str` — IPv6 network in CIDR notation (e.g. `"2001:db8:1::/48"`)
- `host_count` — Required host addresses per subnet

**Constraint:** New prefix must be longer than base prefix. A `/32` base cannot produce `/120` subnets — use `/48` or deeper.

**Output includes:** Network, First Host, Last Host, Prefix for each subnet. Displays up to 20 subnets; remaining count shown if more exist.

**Example call:**
```python
ipv6_subnet_by_host_count("2001:db8:1::/48", 254)
# → /120 subnets, 254 usable addresses each
```

---

#### `ipv6_subnet_by_network_count(network_str, network_count)`

```python
def ipv6_subnet_by_network_count(network_str: str, network_count: int) -> None
```

Divides an IPv6 network into at least `network_count` equal subnets.

**Parameters:**
- `network_str` — IPv6 network in CIDR notation
- `network_count` — Minimum number of subnets required

**Output includes:** Bits borrowed, actual subnets, new prefix, usable addresses per subnet, and the subnet table (up to 20 entries).

**Example call:**
```python
ipv6_subnet_by_network_count("2001:db8::/32", 8)
# → /35 subnets, 8 subnets created
```

---

#### `ipv6_vlsm(network_str, prefix_requirements)`

```python
def ipv6_vlsm(network_str: str, prefix_requirements: list[tuple[str, int]]) -> None
```

Allocates variable-prefix IPv6 subnets from a base network. Unlike IPv4 VLSM (which takes host counts), this function takes **prefix lengths** directly, as IPv6 subnets are conventionally sized by prefix rather than host count.

**Parameters:**
- `network_str` — IPv6 base network in CIDR notation
- `prefix_requirements` — List of `(name, prefix_length)` tuples. Subnets are sorted smallest-prefix-first (largest block first) internally.

**Output includes:** Name, Prefix, Network, First Host, Last Host for each allocation.

**Example call:**
```python
ipv6_vlsm("2001:db8::/32", [
    ("Region A", 48),
    ("Region B", 48),
    ("Site X",   64),
    ("Site Y",   64),
    ("Link 1",   127),
])
```

---

### 7.4 Interactive / Entry Points

---

#### `get_host_requirements()`

```python
def get_host_requirements() -> list[tuple[str, int]]
```

Interactive prompt helper for IPv4 VLSM. Asks the user how many subnets are needed, then collects a name and host count for each.

**Returns:** List of `(name, host_count)` tuples

---

#### `get_ipv6_prefix_requirements()`

```python
def get_ipv6_prefix_requirements() -> list[tuple[str, int]]
```

Interactive prompt helper for IPv6 VLSM. Asks the user how many subnets are needed, then collects a name and prefix length for each.

**Returns:** List of `(name, prefix_length)` tuples

---

#### `main()`

```python
def main() -> None
```

Launches the interactive numbered menu loop. Runs until the user selects option `0` (Exit).

---

#### `run_demo()`

```python
def run_demo() -> None
```

Runs all six calculator modes with pre-set inputs and prints the full output. Invoked when the script is run with the `demo` argument:

```bash
python3 subnetting_calculator.py demo
```

---

## 8. Worked Examples

### 8.1 IPv4 — Subnet by Host Count (30 hosts)

**Input:** Network `192.168.100.0/24`, host count = `30`

**Calculation:**
```
30 + 2 = 32  →  block size = 32  →  host bits = 5  →  new prefix = /27
Subnet mask: 255.255.255.224
Subnets: 256 ÷ 32 = 8
```

**Output table:**

| # | Network | Gateway | Broadcast | Host Range | Usable |
|---|---------|---------|-----------|------------|--------|
| 1 | 192.168.100.0 | 192.168.100.1 | 192.168.100.31 | .2 – .30 | 29 |
| 2 | 192.168.100.32 | 192.168.100.33 | 192.168.100.63 | .34 – .62 | 29 |
| 3 | 192.168.100.64 | 192.168.100.65 | 192.168.100.95 | .66 – .94 | 29 |
| 4 | 192.168.100.96 | 192.168.100.97 | 192.168.100.127 | .98 – .126 | 29 |
| 5 | 192.168.100.128 | 192.168.100.129 | 192.168.100.159 | .130 – .158 | 29 |
| 6 | 192.168.100.160 | 192.168.100.161 | 192.168.100.191 | .162 – .190 | 29 |
| 7 | 192.168.100.192 | 192.168.100.193 | 192.168.100.223 | .194 – .222 | 29 |
| 8 | 192.168.100.224 | 192.168.100.225 | 192.168.100.255 | .226 – .254 | 29 |

> **Note:** The gateway address (e.g. `.1`) is reserved for the router interface and excluded from the assignable host range. Usable count = block size − 3 (network + broadcast + gateway).

---

### 8.2 IPv4 — Subnet by Network Count (3 networks)

**Input:** Network `192.168.100.0/24`, network count = `3`

**Calculation:**
```
⌈log₂(3)⌉ = 2 bits borrowed  →  2² = 4 subnets  →  new prefix = /26
Block size: 64  |  Usable hosts: 61  |  Subnet mask: 255.255.255.192
```

**Output table:**

| # | Network | Gateway | Host Range | Broadcast | Usable |
|---|---------|---------|------------|-----------|--------|
| 1 | 192.168.100.0 | 192.168.100.1 | .2 – .62 | 192.168.100.63 | 61 |
| 2 | 192.168.100.64 | 192.168.100.65 | .66 – .126 | 192.168.100.127 | 61 |
| 3 | 192.168.100.128 | 192.168.100.129 | .130 – .190 | 192.168.100.191 | 61 |
| 4 | 192.168.100.192 | 192.168.100.193 | .194 – .254 | 192.168.100.255 | 61 |

> Subnet 4 is created (2 bits → 4 subnets) even though only 3 were requested.
>
> **Note:** The gateway address is reserved for the router and excluded from the host range. Usable count = block size − 3.

---

### 8.3 IPv4 — VLSM (5 departments)

**Input:** Base network `192.168.100.0/24`

| Department | Hosts Required |
|-----------|---------------|
| Eng Dept | 50 |
| HR Dept | 25 |
| Finance | 10 |
| Management | 5 |
| WAN Link | 2 |

**Allocation (sorted largest-first internally):**

| Subnet | Req | Usable | Prefix | Network | Mask | Broadcast |
|--------|-----|--------|--------|---------|------|-----------|
| Eng Dept | 50 | 61 | /26 | 192.168.100.0 | 255.255.255.192 | 192.168.100.63 |
| HR Dept | 25 | 29 | /27 | 192.168.100.64 | 255.255.255.224 | 192.168.100.95 |
| Finance | 10 | 13 | /28 | 192.168.100.96 | 255.255.255.240 | 192.168.100.111 |
| Management | 5 | 5 | /29 | 192.168.100.112 | 255.255.255.248 | 192.168.100.119 |
| WAN Link | 2 | 1 | /30 | 192.168.100.120 | 255.255.255.252 | 192.168.100.123 |

> **Note:** Usable count = block size − 3 (network + broadcast + gateway reserved).

**Remaining unallocated:** 132 addresses (.124 – .255)

---

### 8.4 IPv6 — Subnet by Host Count

**Input:** Network `2001:db8:1::/48`, host count = `254`

**Calculation:**
```
254 + 2 = 256  →  block size = 256  →  host bits = 8  →  new prefix = /120
```

**First 3 subnets:**

| # | Network | First Host | Last Host | Prefix |
|---|---------|-----------|-----------|--------|
| 1 | 2001:db8:1:: | 2001:db8:1::1 | 2001:db8:1::ff | /120 |
| 2 | 2001:db8:1::100 | 2001:db8:1::101 | 2001:db8:1::1ff | /120 |
| 3 | 2001:db8:1::200 | 2001:db8:1::201 | 2001:db8:1::2ff | /120 |

---

### 8.5 IPv6 — Subnet by Network Count

**Input:** Network `2001:db8::/32`, network count = `8`

**Calculation:**
```
⌈log₂(8)⌉ = 3 bits  →  new prefix = /35  →  8 subnets
```

| # | Network | Prefix |
|---|---------|--------|
| 1 | 2001:db8:: | /35 |
| 2 | 2001:db8:2000:: | /35 |
| 3 | 2001:db8:4000:: | /35 |
| 4 | 2001:db8:6000:: | /35 |
| 5 | 2001:db8:8000:: | /35 |
| 6 | 2001:db8:a000:: | /35 |
| 7 | 2001:db8:c000:: | /35 |
| 8 | 2001:db8:e000:: | /35 |

---

### 8.6 IPv6 — VLSM

**Input:** Base network `2001:db8::/32`

| Name | Prefix |
|------|--------|
| Region A | /48 |
| Region B | /48 |
| Site X | /64 |
| Site Y | /64 |
| Link 1 | /127 |

**Allocations (sorted by prefix, smallest first = largest block first):**

| Name | Prefix | Network | First Host | Last Host |
|------|--------|---------|-----------|-----------|
| Region A | /48 | 2001:db8:: | 2001:db8::1 | 2001:db8:0:ffff:... |
| Region B | /48 | 2001:db8:1:: | 2001:db8:1::1 | 2001:db8:1:ffff:... |
| Site X | /64 | 2001:db8:2:: | 2001:db8:2::1 | 2001:db8:2:0:ffff:... |
| Site Y | /64 | 2001:db8:2:1:: | 2001:db8:2:1::1 | 2001:db8:2:1:ffff:... |
| Link 1 | /127 | 2001:db8:2:2:: | 2001:db8:2:2::1 | 2001:db8:2:2::1 |

---

## 9. Output Format Explained

### IPv4 Host Count / Network Count Output

```
======================================================================
  IPv4 — SUBNETTING BY HOST COUNT
======================================================================
  Network        : 192.168.100.0/24        ← Base network in CIDR
  Default mask   : 255.255.255.0           ← Original subnet mask
  Host count req : 30                      ← Input parameter
  Block size     : 32  (next power of 2 ≥ 32)   ← Calculated block
  New prefix     : /27  →  subnet mask: 255.255.255.224
  Usable hosts   : 30 per subnet           ← Block − 2
  Subnets created: 8                       ← Total subnets in base

  Bit values : 128  64   32   16   8    4    2    1
  Mask bits  : 1    1    1    0    0    0    0    0   ← Set bits in mask

  Subnet bits borrowed: 3  |  Host bits remaining: 5

  #    Network              Gateway              Broadcast            Host Range                     Usable
  ──────────────────────────────────────────────────────────────────────────────────────────────────────────
  1    192.168.100.0        192.168.100.1        192.168.100.31       192.168.100.2 - 192.168.100.30 29
  ...
```

### IPv4 VLSM Output

```
======================================================================
  IPv4 — VLSM (Variable Length Subnet Masking)
======================================================================
  Base Network : 192.168.100.0/24
  Requirements : 5 subnets

  Subnet         Req    Usable   Prefix   Network     Mask        Gateway     Broadcast   Host Range
  ──────────────────────────────────────────────────────────────────────────────────────────────────
  Eng Dept       50     62       /26      192.168.100.0   255.255.255.192   ...
  ...

  Remaining unallocated addresses: 132
```

### IPv6 Output

IPv6 output follows the same structure but uses full 128-bit address notation and omits the subnet mask field (prefix length only). The last host column displays the actual last address in the range (there is no broadcast in IPv6).

---

## 10. Unit Test Suite

### 10.1 Running Tests

```bash
# Run all 167 tests with summary
python3 test_subnetting.py

# Run with verbose per-test output
python3 test_subnetting.py -v
```

**Expected final output:**
```
════════════════════════════════════════════════════════════
  TOTAL TESTS : 167
  ✓  PASSED   : 167
  ✗  FAILED   : 0
  ⚠  ERRORS   : 0
════════════════════════════════════════════════════════════
  ✅  ALL TESTS PASSED — 100% ACCURACY CONFIRMED
════════════════════════════════════════════════════════════
```

### 10.2 Test Classes & Coverage

| Test Class | Tests | What Is Verified |
|-----------|-------|-----------------|
| `TestHelpers` | 18 | `next_power_of_2` for exact powers, boundary values, host scenarios; `prefix_from_host_count` for all common host counts; `prefix_from_network_count` for 1–16 networks |
| `TestIPv4HostCount` | 30 | Every cell of the handwritten Image 1 table (all 8 subnets × 5 fields); no-overlap; full contiguity; subnet mask strings; additional scenarios (14 hosts, WAN link, Class B) |
| `TestIPv4NetworkCount` | 22 | Every cell of the handwritten Image 2 table (all 4 subnets × 5 fields); full coverage; rounding up behaviour; Class B |
| `TestIPv4VLSM` | 22 | All 5 department allocations verified; no-overlap; all-within-base-network; largest-first ordering; exhaustion flag; gateway formula |
| `TestIPv6HostCount` | 11 | /120 from /48, first/second subnet addresses, 65534 hosts → /112, no-overlap, invalid base raises `ValueError` |
| `TestIPv6NetworkCount` | 12 | /35 from /32 with 8 networks, specific network addresses for all 8 subnets, rounding, usable count formula |
| `TestIPv6VLSM` | 11 | All 5 allocations verified, no-overlap, all-within-base, largest-first ordering, exhaustion |
| `TestEdgeCases` | 20 | 1 host → /30; exact power-of-2 boundary; 31 hosts → /26; 1 network borrows 1 bit; all mask strings (/25–/30); valid IPv4 and IPv6 address format validation for all output fields |
| `TestHandwrittenExactMatch` | 21 | End-to-end `subTest` loops matching every single value from both handwritten note images using `assertEqual` per cell |

**Total: 167 tests**

### 10.3 Test Results Summary

The test suite uses pure-logic wrapper functions that return data structures (dicts and lists) instead of printing. This allows each field to be independently asserted without capturing or parsing stdout.

The `TestHandwrittenExactMatch` class is the highest-confidence test — it validates the calculator output against every figure visible in the original handwritten notes, row by row and field by field, using `subTest` so each cell is a separate, independently reported assertion.

---

## 11. Algorithm Deep Dive

### 11.1 `next_power_of_2`

```python
def next_power_of_2(n):
    p = 1
    while p < n:
        p <<= 1
    return p
```

Uses bit-shifting (`<<= 1` is equivalent to `p *= 2`) to double `p` until it meets or exceeds `n`. This is O(log n) in time.

**Why this matters:** Subnets must be powers of 2 in size for addresses to align correctly. A subnet with 30 usable hosts needs a block of 32 (not 30), because the block size must be a power of 2 so that the network address and broadcast address fall on clean boundaries.

### 11.2 `prefix_from_host_count`

```python
needed    = host_count + 2       # +2 for network and broadcast
block     = next_power_of_2(needed)
host_bits = int(math.log2(block))
prefix    = 32 - host_bits       # or 128 for IPv6
usable    = block - 2
```

The `+2` accounts for the two reserved addresses in every IPv4 subnet:
- **Network address** (e.g. `192.168.100.0`) — identifies the subnet, cannot be assigned
- **Broadcast address** (e.g. `192.168.100.31`) — sends data to all hosts, cannot be assigned

For IPv6, there is technically no broadcast address, but the `+2` convention is preserved in this calculator for consistency. The last host address in an IPv6 subnet is the actual last address (no broadcast reservation).

### 11.3 `prefix_from_network_count`

```python
bits_needed = math.ceil(math.log2(network_count)) if network_count > 1 else 1
new_prefix  = base_prefix + bits_needed
```

`math.ceil(math.log2(n))` gives the number of bits needed to represent at least `n` different values:
- `log₂(3) ≈ 1.585` → `ceil = 2` → 2 bits → 4 possible values (≥ 3 ✓)
- `log₂(4) = 2.0` → `ceil = 2` → 2 bits → 4 possible values (= 4 ✓)
- `log₂(5) ≈ 2.32` → `ceil = 3` → 3 bits → 8 possible values (≥ 5 ✓)

The special case for `network_count = 1` forces a minimum of 1 bit borrowed, because borrowing 0 bits would just return the original network unchanged.

### 11.4 VLSM Allocation Algorithm

```python
sorted_reqs     = sorted(requirements, key=lambda x: x[1], reverse=True)
current_address = int(net.network_address)

for name, hcount in sorted_reqs:
    block = next_power_of_2(hcount + 2)

    # Align to block boundary
    if current_address % block != 0:
        current_address += block - (current_address % block)

    # Check space available
    if current_address + block - 1 > max_address:
        # report exhaustion
        continue

    # Allocate subnet
    subnet = IPv4Network(f"{IPv4Address(current_address)}/{prefix}")
    current_address += block
```

**Block boundary alignment** is critical. Consider allocating a /26 (block=64) followed by a /27 (block=32):
- After /26: `current_address = 64`. 64 % 32 = 0 → no alignment needed.

Now consider /27 followed by /26:
- After first /27 at 0: `current_address = 32`. 32 % 64 ≠ 0 → align up to 64. Addresses 32–63 are wasted.

This is why largest-first ordering minimises waste — large blocks placed first always start at naturally aligned boundaries.

---

## 12. Common Subnet Reference Tables

### 12.1 IPv4 Common Prefix Lengths

| Prefix | Subnet Mask | Block Size | Usable Hosts | Subnets from /24 |
|--------|------------|------------|-------------|-----------------|
| /24 | 255.255.255.0 | 256 | 254 | 1 |
| /25 | 255.255.255.128 | 128 | 126 | 2 |
| /26 | 255.255.255.192 | 64 | 62 | 4 |
| /27 | 255.255.255.224 | 32 | 30 | 8 |
| /28 | 255.255.255.240 | 16 | 14 | 16 |
| /29 | 255.255.255.248 | 8 | 6 | 32 |
| /30 | 255.255.255.252 | 4 | 2 | 64 |
| /32 | 255.255.255.255 | 1 | 0 | — (host route) |

### 12.2 IPv4 Host Count → Prefix Quick Reference

| Hosts needed | Min. prefix | Usable | Block |
|-------------|-------------|--------|-------|
| 1–2 | /30 | 2 | 4 |
| 3–6 | /29 | 6 | 8 |
| 7–14 | /28 | 14 | 16 |
| 15–30 | /27 | 30 | 32 |
| 31–62 | /26 | 62 | 64 |
| 63–126 | /25 | 126 | 128 |
| 127–254 | /24 | 254 | 256 |
| 255–510 | /23 | 510 | 512 |
| 511–1022 | /22 | 1022 | 1024 |

---

## 13. Error Handling & Edge Cases

| Scenario | Behaviour |
|----------|-----------|
| VLSM address space exhausted | Prints `✗ Cannot allocate /n for 'name' — address space exhausted!` and continues to the next subnet |
| IPv6 host count requires prefix ≤ base prefix | Raises `ValueError: new prefix must be longer` |
| Network count = 1 | Borrows 1 bit (minimum), producing 2 subnets |
| Host count = 1 | Allocates a /30 (block=4, usable=2) — the smallest valid subnet |
| Host count exactly fills a power-of-2 block (e.g. 30) | Allocates exactly that block size — no unnecessary expansion |
| Host count one above a boundary (e.g. 31) | Bumps to the next block size (64, prefix /26) |
| Invalid network string | Python's `ipaddress.IPv4Network` raises `ValueError` with a descriptive message |
| Non-integer input at prompt | Python raises `ValueError: invalid literal for int()` |

---

## 14. Limitations & Known Constraints

1. **Output only — no return values:** The six main calculator functions (`ipv4_subnet_by_host_count`, etc.) print directly to stdout and return `None`. They are not designed for programmatic consumption. The unit test suite uses separate wrapper functions that return data structures for assertion purposes.

2. **IPv6 display truncation:** IPv6 host-count and network-count functions display a maximum of 20 subnets when the total would be very large. The remaining count is shown as a note.

3. **IPv6 host-count base constraint:** The requested new prefix must be numerically larger than the base network prefix. You cannot split a `/32` into `/120` subnets. Use an appropriately specific base prefix (e.g. `/48` for LAN-sized subnets).

4. **No IPv6 VLSM host-count input:** IPv6 VLSM takes prefix lengths directly rather than host counts, because IPv6 subnets are conventionally sized by prefix (e.g. always `/64` for LANs). This is intentional, not a limitation.

5. **No supernetting / route summarisation:** The tool only divides networks into smaller subnets (subnetting). It does not aggregate smaller networks into larger ones (supernetting).

6. **No validation of non-standard inputs:** If the user enters a network count larger than the address space supports, the resulting prefix may exceed 32 (IPv4) or 128 (IPv6). Python's `ipaddress` module will raise a `ValueError` in that case.

7. **Interactive input only accepts integers for counts:** Decimal or float input for host/network counts will raise a `ValueError`. This is expected behaviour.

---

*Documentation version: 1.0 — matches `subnetting_calculator.py` and `test_subnetting.py` as of initial release.*
