# System Design and Software Engineering — Interview Knowledge Base
# Source: PrepPilot AI curated knowledge base, based on standard software engineering principles

## System Design Fundamentals

System design interviews test your ability to design scalable, reliable, maintainable distributed systems.

Approach a system design question:
1. Clarify requirements (functional and non-functional).
2. Estimate scale (users, requests/second, data storage).
3. Define API contracts.
4. Design high-level architecture (client, load balancer, servers, database, cache, CDN).
5. Deep dive into key components.
6. Identify bottlenecks and trade-offs.
7. Address reliability, scalability, and observability.

## Scalability Patterns

Horizontal scaling (scale out): Add more servers. Requires stateless services and a load balancer.
Vertical scaling (scale up): Add more CPU/RAM to existing server. Limited by hardware ceiling.

Load balancing strategies: Round Robin, Least Connections, IP Hash (session affinity), Weighted.
Stateless services: Session data stored in external cache (Redis) rather than server memory.

Caching layers:
- Client-side cache: Browser cache (Cache-Control headers).
- CDN: Cache static assets geographically close to users.
- Server-side cache: In-memory (Redis, Memcached) for frequently accessed DB results.
- Database query cache: Some databases cache query results.

Cache invalidation strategies: TTL (time to live), event-driven invalidation, write-through, write-back.
Cache eviction policies: LRU (Least Recently Used), LFU (Least Frequently Used), FIFO.

## Databases at Scale

Read replicas: Primary handles writes; replicas serve reads. Slight read lag.
Sharding: Distribute data across multiple database servers (by user ID, region, hash). Increases write throughput.
Database partitioning: Horizontal (sharding rows) vs vertical (splitting columns into separate tables).
CQRS (Command Query Responsibility Segregation): Separate read and write models.
Event Sourcing: Store state as sequence of events rather than current state.

## Microservices vs Monolith

Monolith: Single deployable unit. Simple to develop initially; becomes hard to scale and maintain.
Microservices: Independent services with their own data stores. Independently deployable and scalable.
Service Mesh: Infrastructure layer for service-to-service communication (Istio, Linkerd).
API Gateway: Single entry point for clients; handles routing, auth, rate limiting.

Trade-offs: Microservices increase operational complexity (service discovery, distributed tracing, eventual consistency).

## Reliability and Observability

Fault tolerance: Design assuming failures will occur. Use retries, circuit breakers, and fallbacks.
Circuit Breaker: Stops calling a failing service after a threshold, prevents cascade failures.
Rate Limiting: Protect services from overload. Token bucket and leaky bucket algorithms.
Idempotency: Same request produces same result regardless of how many times it's called.

CAP Theorem: See DBMS knowledge base.

The Three Pillars of Observability:
1. Metrics: Numerical measurements over time (Prometheus + Grafana).
2. Logs: Structured event records (ELK Stack: Elasticsearch, Logstash, Kibana).
3. Traces: Distributed request tracking across services (Jaeger, Zipkin).

SLI/SLO/SLA:
- SLI (Service Level Indicator): Actual measurement (e.g., 99.5% availability this month).
- SLO (Service Level Objective): Target (e.g., 99.9% availability).
- SLA (Service Level Agreement): Contract with consequences for missing SLO.

## Software Engineering Best Practices

SOLID Principles:
1. Single Responsibility: One class/module = one reason to change.
2. Open/Closed: Open for extension, closed for modification.
3. Liskov Substitution: Subtypes must be substitutable for their base types.
4. Interface Segregation: Many specific interfaces > one general interface.
5. Dependency Inversion: Depend on abstractions, not concretions.

Design Patterns:
- Creational: Factory, Abstract Factory, Singleton, Builder, Prototype.
- Structural: Adapter, Decorator, Facade, Proxy, Composite.
- Behavioral: Observer, Strategy, Command, Iterator, State, Template Method.

Clean Code practices: Meaningful names, small functions, no duplication (DRY), clear comments for WHY not WHAT.

Testing strategy (testing pyramid):
- Unit tests: Fast, isolated, many. Test a single function/class.
- Integration tests: Test interaction between components.
- End-to-end tests: Test complete user flows. Fewer, slower.
Test-Driven Development (TDD): Write test → Write code → Refactor.

CI/CD:
- Continuous Integration: Automatically build and test on every commit.
- Continuous Delivery: Automatically deploy to staging after successful CI.
- Continuous Deployment: Automatically deploy to production after passing tests.
