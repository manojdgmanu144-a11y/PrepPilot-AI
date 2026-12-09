# Computer Networks — Interview Knowledge Base
# Source: PrepPilot AI curated knowledge base, based on standard networking curriculum

## OSI and TCP/IP Models

OSI Model — 7 Layers (mnemonic: Please Do Not Throw Sausage Pizza Away):
7. Application — HTTP, HTTPS, FTP, SMTP, DNS, DHCP
6. Presentation — Encryption, compression, encoding (SSL/TLS operates here and layer 5)
5. Session — Session establishment, maintenance, termination
4. Transport — TCP (reliable), UDP (unreliable), port numbers, flow control, error recovery
3. Network — IP addressing, routing (IP, ICMP, ARP)
2. Data Link — MAC addresses, frames, error detection (Ethernet, Wi-Fi)
1. Physical — Bits, cables, switches, NIC

TCP/IP Model — 4 Layers:
4. Application (HTTP, DNS, FTP)
3. Transport (TCP, UDP)
2. Internet (IP, ICMP)
1. Network Access (Ethernet, Wi-Fi)

## IP Addressing

IPv4: 32-bit address, 4 octets (e.g., 192.168.1.1). ~4.3 billion addresses.
IPv6: 128-bit address, 8 groups of hex (e.g., 2001:0db8::1). Virtually unlimited.

Subnetting: Divide network using subnet mask. CIDR notation: 192.168.1.0/24 (24 bits for network, 8 for hosts → 254 usable hosts).
Private ranges: 10.0.0.0/8, 172.16.0.0/12, 192.168.0.0/16. Not routable on public internet.
NAT (Network Address Translation): Maps private IPs to a public IP, conserving IPv4 addresses.

## TCP vs UDP

TCP (Transmission Control Protocol):
- Connection-oriented (3-way handshake: SYN → SYN-ACK → ACK)
- Reliable: acknowledgments, retransmission, in-order delivery
- Flow control (sliding window), congestion control (slow start, AIMD)
- Use cases: HTTP/HTTPS, FTP, SMTP, SSH

UDP (User Datagram Protocol):
- Connectionless. No handshake, no acknowledgment.
- Faster, lower latency. Packets may be lost or arrive out of order.
- Use cases: DNS lookups, video streaming, online gaming, VoIP, QUIC

## HTTP and HTTPS

HTTP (HyperText Transfer Protocol): Stateless application protocol. Request-response model.
Methods: GET (retrieve), POST (create), PUT (replace), PATCH (partial update), DELETE, HEAD, OPTIONS.
Status codes:
- 1xx: Informational
- 2xx: Success (200 OK, 201 Created, 204 No Content)
- 3xx: Redirection (301 Moved Permanently, 302 Found, 304 Not Modified)
- 4xx: Client Error (400 Bad Request, 401 Unauthorized, 403 Forbidden, 404 Not Found, 429 Too Many Requests)
- 5xx: Server Error (500 Internal Server Error, 502 Bad Gateway, 503 Service Unavailable)

HTTP/1.1: Keep-alive connections. One request per connection.
HTTP/2: Multiplexing (multiple requests over one connection), header compression, server push.
HTTP/3: Built on QUIC (UDP), eliminates head-of-line blocking.

HTTPS: HTTP + TLS/SSL encryption. Provides authentication, encryption, data integrity.
TLS Handshake: Client hello → Server certificate → Key exchange → Symmetric encryption for session.

## DNS (Domain Name System)

DNS translates human-readable domain names to IP addresses.
Hierarchy: Root (.) → TLD (.com, .org) → Second-level (google.com) → Subdomain (www.google.com).
Resolution: Recursive resolver → Root server → TLD server → Authoritative server → IP returned.
Record types: A (IPv4), AAAA (IPv6), CNAME (alias), MX (mail), TXT (text, SPF/DKIM), NS (nameserver), SOA (start of authority).
TTL: Time-to-live; how long resolvers cache a DNS response.

## Security Concepts

Common attacks:
- Man-in-the-Middle (MITM): Intercepting communication. Prevented by TLS/SSL and certificate pinning.
- SQL Injection: Malicious SQL in user input. Prevented by parameterized queries and ORM.
- XSS (Cross-Site Scripting): Injecting malicious scripts into web pages. Prevented by input sanitization and CSP.
- CSRF (Cross-Site Request Forgery): Tricking user's browser into making unauthorized requests. Prevented by CSRF tokens.
- DDoS: Overwhelming a server with traffic. Mitigated by rate limiting, CDNs, and WAFs.

Firewalls: Packet filtering (layer 3-4), stateful inspection, application-layer firewalls.
VPN: Encrypts traffic and routes through a secure tunnel. IPsec or SSL/TLS based.
Zero Trust: "Never trust, always verify" — authenticate every request regardless of network location.
