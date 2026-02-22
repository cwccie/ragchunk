"""Shared fixtures for ragchunk tests."""

from __future__ import annotations

import pytest


@pytest.fixture
def markdown_with_code() -> str:
    """Markdown document with code blocks."""
    return """# Installation Guide

Install the package using pip:

```bash
pip install ragchunk
pip install ragchunk[dev]
```

## Configuration

Create a configuration file:

```yaml
max_tokens: 512
overlap: 50
detect_code: true
detect_config: true
```

## Usage

Here is a simple example:

```python
from ragchunk import DocumentChunker

chunker = DocumentChunker(source="readme.md")
chunks = chunker.chunk(text, max_tokens=256)
for chunk in chunks:
    print(chunk.text)
    print(chunk.metadata)
```

That's all you need to get started.
"""


@pytest.fixture
def cisco_config_doc() -> str:
    """Document with Cisco configuration examples."""
    return """# Router Configuration Guide

This document covers basic router configuration for Cisco IOS.

## Interface Configuration

Configure the GigabitEthernet interface:

interface GigabitEthernet0/0
 ip address 192.168.1.1 255.255.255.0
 no shutdown
 description Uplink to Core
!
interface GigabitEthernet0/1
 ip address 10.0.0.1 255.255.255.0
 no shutdown
 description LAN segment

## Routing

Configure OSPF routing:

router ospf 1
 network 192.168.1.0 0.0.0.255 area 0
 network 10.0.0.0 0.0.0.255 area 0
 passive-interface default
 no passive-interface GigabitEthernet0/0

## Access Lists

Configure an access list:

access-list 100 permit tcp any host 10.0.0.10 eq 443
access-list 100 permit tcp any host 10.0.0.10 eq 80
access-list 100 deny ip any any log

Apply it to the interface.
"""


@pytest.fixture
def cli_output_doc() -> str:
    """Document with CLI output mixed with prose."""
    return """# Troubleshooting Network Issues

First, check the interface status:

$ ip addr show eth0
2: eth0: <BROADCAST,MULTICAST,UP> mtu 1500
    inet 192.168.1.100/24 brd 192.168.1.255

Then verify connectivity:

$ ping -c 3 192.168.1.1
PING 192.168.1.1 (192.168.1.1) 56(84) bytes of data.
64 bytes from 192.168.1.1: icmp_seq=1 ttl=64 time=0.5 ms
64 bytes from 192.168.1.1: icmp_seq=2 ttl=64 time=0.4 ms
64 bytes from 192.168.1.1: icmp_seq=3 ttl=64 time=0.3 ms

If ping fails, check the routing table:

$ ip route show
default via 192.168.1.1 dev eth0
192.168.1.0/24 dev eth0 proto kernel scope link src 192.168.1.100

The output shows the default gateway is properly configured.
"""


@pytest.fixture
def table_doc() -> str:
    """Document with tables."""
    return """# Network Inventory

## Switch Summary

| Hostname | Model       | IOS Version | Location   |
|----------|-------------|-------------|------------|
| SW-CORE1 | C9300-48U   | 17.6.3      | DC-Rack-A1 |
| SW-CORE2 | C9300-48U   | 17.6.3      | DC-Rack-A2 |
| SW-ACC01 | C9200L-24P  | 17.6.1      | Floor-1    |
| SW-ACC02 | C9200L-24P  | 17.6.1      | Floor-2    |
| SW-ACC03 | C9200L-48P  | 17.6.1      | Floor-3    |

## Port Allocation

+----------+--------+--------+----------+
| Switch   | Total  | Used   | Available|
+----------+--------+--------+----------+
| SW-CORE1 | 48     | 42     | 6        |
| SW-CORE2 | 48     | 38     | 10       |
| SW-ACC01 | 24     | 22     | 2        |
+----------+--------+--------+----------+

## Notes

All core switches are running redundant power supplies.
"""


@pytest.fixture
def mixed_technical_doc() -> str:
    """Large mixed document with all element types."""
    return """# System Administration Handbook

## Overview

This handbook covers the essential system administration tasks
for maintaining our production infrastructure. It is intended
for senior engineers and operations staff.

## Server Setup

### Prerequisites

You will need the following packages:

```bash
sudo apt update
sudo apt install -y nginx postgresql redis-server
sudo systemctl enable nginx postgresql redis-server
```

### Network Configuration

Configure the network interface:

interface eth0
 ip address 10.10.0.5 255.255.255.0
 no shutdown

Configure DNS:

```yaml
network:
  ethernets:
    eth0:
      addresses: [10.10.0.5/24]
      gateway4: 10.10.0.1
      nameservers:
        addresses: [8.8.8.8, 8.8.4.4]
```

## Monitoring

### Health Checks

Run the health check script:

$ ./health-check.sh --all
  Checking nginx... OK
  Checking postgresql... OK
  Checking redis... OK
  Checking disk usage... WARNING (85%)
  Overall: 3/4 passed

### Metrics Dashboard

| Service    | CPU | Memory | Status |
|------------|-----|--------|--------|
| nginx      | 12% | 256MB  | OK     |
| postgresql | 45% | 2.1GB  | OK     |
| redis      | 8%  | 512MB  | OK     |

## Backup Procedures

Backups run daily at 2:00 AM. The backup script performs
a full PostgreSQL dump and syncs to the offsite storage.
Retention policy keeps 7 daily, 4 weekly, and 12 monthly backups.
Verify backup integrity monthly using the restore test procedure.
"""


@pytest.fixture
def long_prose() -> str:
    """Long prose text for testing sentence splitting."""
    sentences = []
    for i in range(100):
        sentences.append(
            f"This is sentence number {i + 1} in a long prose document "
            f"that tests the sentence boundary splitting functionality. "
        )
    return " ".join(sentences)


@pytest.fixture
def junos_config() -> str:
    """JunOS-style configuration block."""
    return """# JunOS Firewall Configuration

Configure the firewall filter:

firewall {
    family inet {
        filter protect-re {
            term allow-ssh {
                from {
                    source-address 10.0.0.0/8;
                    protocol tcp;
                    destination-port ssh;
                }
                then accept;
            }
            term deny-all {
                then {
                    discard;
                }
            }
        }
    }
}

Apply the filter to the loopback interface.
"""
