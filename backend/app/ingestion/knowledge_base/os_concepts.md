# Operating Systems — Interview Knowledge Base
# Source: PrepPilot AI curated knowledge base, based on standard OS curriculum

## Process Management

A process is a program in execution. It includes code, data, stack, heap, and PCB (Process Control Block).
PCB stores: process ID, state, program counter, CPU registers, memory limits, I/O status.

Process States: New → Ready → Running → Waiting → Terminated.
Context Switch: CPU saves state of current process and loads state of next process. Pure overhead.

Thread: A lightweight unit of execution within a process. Shares code, data, and heap with other threads.
Multithreading advantages: Responsiveness, resource sharing, economy (thread creation is cheaper than process creation).
Thread types: User-level (managed by user library) and Kernel-level (managed by OS).

## CPU Scheduling

Scheduler selects which process runs on the CPU.

Scheduling criteria: CPU utilization, throughput, turnaround time, waiting time, response time.

Algorithms:
- FCFS (First Come First Served): Non-preemptive. Simple but causes convoy effect.
- SJF (Shortest Job First): Optimal for minimizing average waiting time. Requires burst time prediction.
- SRTF (Shortest Remaining Time First): Preemptive SJF.
- Round Robin: Each process gets a time quantum. Good for time-sharing. Response time depends on quantum size.
- Priority Scheduling: Higher priority runs first. Starvation possible; solved by aging (gradually increase priority).
- Multilevel Queue: Separate queues for different process categories.

## Synchronization and Deadlocks

Race condition: Multiple processes access shared data concurrently and outcome depends on execution order.
Critical Section: Code segment accessing shared resources. Must be executed by only one process at a time.

Mutual Exclusion requirements: Mutual exclusion, progress, bounded waiting.

Semaphore: Integer variable with wait() and signal() operations. Binary semaphore = mutex.
Mutex: Provides mutual exclusion. Only the locking thread can unlock.
Monitor: High-level synchronization construct; condition variables allow wait/notify patterns.

Deadlock: Set of processes each waiting for a resource held by another.
Deadlock conditions (all four must hold): Mutual exclusion, Hold and Wait, No preemption, Circular wait.
Deadlock handling: Prevention (break a condition), Avoidance (Banker's algorithm), Detection + Recovery.

Banker's Algorithm: Checks if granting a resource request leaves the system in a safe state.

## Memory Management

Contiguous allocation: Fixed-size (internal fragmentation) or variable-size (external fragmentation) partitions.
Paging: Divide physical memory into frames and logical memory into pages. No external fragmentation.
Segmentation: Divide logical memory into variable-size segments (code, stack, heap). No internal fragmentation.
Virtual Memory: Allows execution of processes larger than physical memory using demand paging.

Page Replacement Algorithms:
- FIFO: Replace oldest page. Simple but suffers Belady's anomaly (more frames → more faults).
- Optimal (OPT): Replace page not used for longest time. Theoretical best; not implementable.
- LRU (Least Recently Used): Replace page not used recently. Good performance; expensive to implement exactly.
- LRU Approximation: Second-chance (Clock) algorithm uses reference bits.

Thrashing: Process spends more time paging than executing. Caused by insufficient frames.
Working Set Model: Tracks active pages in a window; allocates enough frames to prevent thrashing.

## File Systems

A file is a named collection of related data. File operations: create, read, write, seek, delete, truncate.

File allocation methods:
- Contiguous: Fast access, external fragmentation.
- Linked: No fragmentation, poor random access.
- Indexed (inode): Combines benefits. Used in Unix/Linux (ext4).

Directory structures: Single-level, two-level, tree-structured, acyclic graph, general graph.

Disk scheduling algorithms:
- FCFS: Service in arrival order. Simple but inefficient.
- SSTF: Shortest seek time first. Starvation possible.
- SCAN (Elevator): Move in one direction, service requests, reverse. Uniform service.
- C-SCAN: One-directional SCAN; return to beginning without servicing. More uniform.

## Inter-Process Communication (IPC)

Shared Memory: Processes share a memory region. Fast; requires synchronization.
Message Passing: Processes communicate via send/receive. Synchronous or asynchronous. No shared memory needed.
Pipes: One-way communication. Named pipes (FIFOs) work between unrelated processes.
Sockets: Network communication. Can be used for IPC on the same machine (Unix domain sockets).
Signals: Asynchronous notifications sent to a process (e.g., SIGTERM, SIGKILL in Linux).
