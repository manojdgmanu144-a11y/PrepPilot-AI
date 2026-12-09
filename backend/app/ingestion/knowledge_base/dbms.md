# Database Management Systems (DBMS) — Interview Knowledge Base
# Source: PrepPilot AI curated knowledge base, based on standard DBMS curriculum

## Fundamental Concepts

A Database Management System (DBMS) is software that manages structured data storage, retrieval, and manipulation.
Advantages over flat files: Data integrity, concurrent access control, security, backup/recovery, reduced redundancy.

ACID Properties — the cornerstone of reliable database transactions:
- Atomicity: A transaction is all-or-nothing. If any step fails, the entire transaction is rolled back.
- Consistency: A transaction brings the database from one valid state to another, maintaining all defined rules.
- Isolation: Concurrent transactions execute as if they were serial. Isolation levels control visibility of intermediate states.
- Durability: Once a transaction commits, its effects persist even if the system crashes (via write-ahead logging).

## Relational Model

Relations (tables) store data in rows (tuples) and columns (attributes).
Primary Key: Uniquely identifies each row. Cannot be NULL.
Foreign Key: References the primary key of another table, enforcing referential integrity.
Candidate Key: Minimal set of attributes that uniquely identifies a tuple.
Superkey: Any set of attributes that uniquely identifies a tuple (superset of candidate key).

## Normalization

Normalization reduces data redundancy and improves integrity by organizing tables.

1NF (First Normal Form): Atomic values only; no repeating groups; primary key defined.
2NF (Second Normal Form): 1NF + no partial dependency (non-key attributes depend on the full primary key).
3NF (Third Normal Form): 2NF + no transitive dependency (non-key attributes depend only on the primary key).
BCNF (Boyce-Codd Normal Form): Stronger 3NF — for every functional dependency A→B, A must be a superkey.

Denormalization: Intentional introduction of redundancy to improve read performance in OLAP/reporting scenarios.

## SQL — Structured Query Language

DDL (Data Definition Language): CREATE, ALTER, DROP, TRUNCATE
DML (Data Manipulation Language): SELECT, INSERT, UPDATE, DELETE
DCL (Data Control Language): GRANT, REVOKE
TCL (Transaction Control Language): COMMIT, ROLLBACK, SAVEPOINT

Important SQL concepts:
- JOIN types: INNER JOIN (matching rows only), LEFT JOIN (all left + matching right), RIGHT JOIN, FULL OUTER JOIN, CROSS JOIN.
- GROUP BY + HAVING: Aggregate rows, then filter groups (HAVING filters after grouping; WHERE filters before).
- Subqueries vs CTEs: CTEs (WITH clause) improve readability and can be recursive.
- Window functions: ROW_NUMBER(), RANK(), DENSE_RANK(), LAG(), LEAD(), SUM() OVER (PARTITION BY ...) — compute values across a set of rows related to the current row.
- Indexes: B-tree (default), Hash (equality lookups), Covering index (includes all queried columns).

## Indexing

An index is a data structure (typically B+ tree) that speeds up data retrieval at the cost of extra storage and slower writes.

Clustered index: Table data is physically ordered by index key. Only one per table (InnoDB uses primary key).
Non-clustered index: Separate structure pointing to table rows. Multiple allowed per table.

Index selectivity: High selectivity (many unique values) = more effective index.
Composite index: Index on multiple columns. Only useful when queries filter on the leftmost columns (prefix rule).
Full-text index: For text search operations (LIKE '%word%' doesn't use B-tree; full-text indexes do).

## Transactions and Concurrency

Isolation levels and phenomena:
| Level           | Dirty Read | Non-Repeatable Read | Phantom Read |
|-----------------|------------|---------------------|--------------|
| READ UNCOMMITTED| Possible   | Possible            | Possible     |
| READ COMMITTED  | No         | Possible            | Possible     |
| REPEATABLE READ | No         | No                  | Possible     |
| SERIALIZABLE    | No         | No                  | No           |

Locking: Shared (read) lock, Exclusive (write) lock. Deadlocks resolved by victim selection and rollback.
MVCC (Multi-Version Concurrency Control): Readers don't block writers; each transaction sees a snapshot. Used by PostgreSQL, MySQL InnoDB.

## NoSQL Databases

NoSQL databases provide flexible schemas and horizontal scalability for non-relational data.

Types:
- Document stores (MongoDB): JSON-like documents. Flexible schema. Good for nested data.
- Key-Value stores (Redis, DynamoDB): Simple key→value lookup. Extremely fast. Good for caching and sessions.
- Column-family stores (Cassandra): Wide columns optimized for time-series and write-heavy workloads.
- Graph databases (Neo4j): Nodes and edges. Good for social networks, recommendation engines.

CAP Theorem: A distributed system can guarantee at most two of:
- Consistency: All nodes see the same data simultaneously.
- Availability: Every request receives a response.
- Partition Tolerance: The system works despite network partitions.

NoSQL vs SQL: SQL for structured, relational, ACID-critical data; NoSQL for flexible schema, high-volume, distributed scenarios.

## Database Design Interview Questions

Common questions:
1. Design a URL shortener schema (users, urls, clicks tables).
2. Design an e-commerce schema (products, orders, order_items, customers, payments).
3. Design a social media schema (users, posts, likes, follows, comments).
4. Write a query to find the second highest salary.
5. Explain the difference between DELETE, TRUNCATE, and DROP.
6. What is an N+1 query problem and how do you solve it? (Use JOINs or eager loading instead of sequential queries.)
