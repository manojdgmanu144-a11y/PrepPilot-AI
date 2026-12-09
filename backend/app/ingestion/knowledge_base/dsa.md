# Data Structures and Algorithms — Interview Knowledge Base
# Source: PrepPilot AI curated knowledge base, based on standard CS curriculum
# Topics: Arrays, Linked Lists, Trees, Graphs, Sorting, Searching, Dynamic Programming

## Arrays

An array is a linear data structure storing elements in contiguous memory locations.
Time complexity: Access O(1), Search O(n), Insertion O(n), Deletion O(n).

Common interview operations:
- Two-pointer technique: Use two pointers from both ends to find pairs with a target sum. O(n) time, O(1) space.
- Sliding window: Maintain a window of elements to find subarrays satisfying a condition. O(n) time.
- Prefix sum array: Precompute cumulative sums to answer range queries in O(1) after O(n) preprocessing.
- Kadane's Algorithm: Find maximum subarray sum in O(n) time by tracking current and global maximum.

Key concepts:
- Dynamic arrays (Python list, Java ArrayList) resize by doubling capacity when full. Amortized O(1) append.
- Sorting: Python sort() uses Timsort (O(n log n), stable). Java Arrays.sort() uses dual-pivot Quicksort for primitives.

## Linked Lists

A linked list is a chain of nodes where each node holds data and a pointer to the next node.
Types: Singly linked, doubly linked, circular.

Operations: Access O(n), Search O(n), Insertion/Deletion O(1) at known position.

Interview techniques:
- Fast and slow pointers: Detect cycles (Floyd's algorithm). O(n) time, O(1) space.
- Reverse a linked list: Iterative or recursive. O(n) time.
- Merge two sorted lists: Compare heads, build result. O(m+n) time.
- Find middle: Move slow pointer 1 step, fast pointer 2 steps per iteration.

## Stacks and Queues

Stack: LIFO (Last In First Out). Operations: push, pop, peek. Used in function call management, undo, DFS, expression evaluation.
Queue: FIFO (First In First Out). Operations: enqueue, dequeue. Used in BFS, task scheduling, printers.

Deque (double-ended queue): Supports insertion and deletion at both ends. O(1) operations.
Priority Queue (Heap): Highest/lowest priority element accessible in O(1). Insert/delete O(log n).

## Trees

A tree is a hierarchical data structure with a root node and subtrees of children.

Binary Tree: Each node has at most two children (left, right).
Binary Search Tree (BST): Left subtree < node < right subtree. Search O(h) where h is height.

Balanced BSTs: AVL trees and Red-Black trees guarantee O(log n) height.

Traversals:
- Inorder (Left-Root-Right): Gives sorted order for BST.
- Preorder (Root-Left-Right): Useful for copying a tree.
- Postorder (Left-Right-Root): Useful for deletion.
- Level order (BFS): Use a queue to visit nodes level by level.

Heaps: Complete binary tree. Max-heap: parent >= children. Min-heap: parent <= children.
Building a heap: O(n). Insert/delete: O(log n).

## Graphs

A graph consists of vertices (nodes) and edges connecting them.
Types: Directed/undirected, weighted/unweighted, cyclic/acyclic.
Representations: Adjacency matrix O(V^2 space), Adjacency list O(V+E space).

BFS (Breadth First Search): Uses queue. Finds shortest path in unweighted graphs. O(V+E).
DFS (Depth First Search): Uses stack/recursion. Detects cycles, topological sort. O(V+E).

Shortest path algorithms:
- Dijkstra: Weighted graph, non-negative edges. O((V+E) log V) with priority queue.
- Bellman-Ford: Handles negative edges. O(VE). Detects negative cycles.
- Floyd-Warshall: All-pairs shortest path. O(V^3).

Minimum Spanning Tree:
- Kruskal: Sort edges, union-find. O(E log E).
- Prim: Greedy, grow from start vertex. O((V+E) log V).

Topological Sort: Linear ordering of vertices in DAG. DFS-based or Kahn's algorithm (BFS).

## Sorting Algorithms

| Algorithm    | Best     | Average  | Worst    | Space  | Stable |
|--------------|----------|----------|----------|--------|--------|
| Bubble Sort  | O(n)     | O(n^2)   | O(n^2)   | O(1)   | Yes    |
| Selection    | O(n^2)   | O(n^2)   | O(n^2)   | O(1)   | No     |
| Insertion    | O(n)     | O(n^2)   | O(n^2)   | O(1)   | Yes    |
| Merge Sort   | O(n logn)| O(n logn)| O(n logn)| O(n)   | Yes    |
| Quick Sort   | O(n logn)| O(n logn)| O(n^2)   | O(logn)| No     |
| Heap Sort    | O(n logn)| O(n logn)| O(n logn)| O(1)   | No     |
| Counting     | O(n+k)   | O(n+k)   | O(n+k)   | O(k)   | Yes    |
| Tim Sort     | O(n)     | O(n logn)| O(n logn)| O(n)   | Yes    |

## Dynamic Programming

Dynamic programming solves problems by breaking them into overlapping subproblems and storing results.

Two approaches:
1. Top-down (Memoization): Recursive with cache (dictionary). Natural to write.
2. Bottom-up (Tabulation): Iterative, fill table from base cases. More space-efficient.

Identifying DP problems: Optimal substructure + overlapping subproblems.

Classic problems:
- Fibonacci: O(n) time, O(1) space with rolling variables.
- 0/1 Knapsack: dp[i][w] = max value using items 0..i with weight limit w.
- Longest Common Subsequence (LCS): dp[i][j] based on matching characters.
- Longest Increasing Subsequence (LIS): O(n^2) DP or O(n log n) with binary search.
- Coin Change: dp[amount] = min coins to make amount.

## Hash Tables

A hash table maps keys to values using a hash function.
Average case: Insert, Delete, Search O(1). Worst case O(n) with many collisions.
Collision resolution: Chaining (linked list at each bucket), Open addressing (linear/quadratic probing, double hashing).

Load factor: ratio of elements to buckets. Rehashing when load factor exceeds threshold.

Python dict uses open addressing with random probing. Insertion order preserved since Python 3.7.

Interview patterns:
- Frequency counting: Use dict to count element occurrences.
- Two Sum: Store complements in hash table. O(n) time, O(n) space.
- Anagram detection: Compare sorted strings or character frequency maps.
