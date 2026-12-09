# Software Developer and Java Developer Interview Preparation
# Source: PrepPilot AI curated knowledge base

## Java Core Concepts

Java: Statically typed, compiled to bytecode, runs on JVM (platform independent).
"Write once, run anywhere" — JVM handles platform differences.

Memory Management: Automatic via Garbage Collector. Developers don't free memory manually.
GC algorithms: G1GC (default Java 9+), ZGC, Shenandoah. Each balances throughput vs pause times.

## Object-Oriented Programming in Java

Four pillars of OOP:
1. Encapsulation: Bundle data and methods; control access via private/public/protected.
2. Inheritance: Subclass inherits from superclass. Use 'extends'. Single inheritance of classes; multiple via interfaces.
3. Polymorphism: One interface, multiple implementations. Method overriding (runtime), method overloading (compile-time).
4. Abstraction: Hide implementation details. Use abstract classes and interfaces.

Abstract class vs Interface:
- Abstract class: Can have state (fields), constructors, concrete methods. Use for 'is-a' relationship.
- Interface: Pure contract (default methods added Java 8+). No state (before Java 8). Use for 'can-do' (capability).
- A class can implement multiple interfaces but extend only one abstract class.

Key Java classes:
- String: Immutable. Stored in String Pool. Use StringBuilder for concatenation in loops.
- Collections: ArrayList (dynamic array), LinkedList (doubly linked), HashMap (hash table), TreeMap (sorted), HashSet, TreeSet.
- Optional<T>: Wrapper to avoid NullPointerException. Use .orElse(), .ifPresent(), .map().

## Java Concurrency

Thread creation: Extend Thread or implement Runnable. Prefer Runnable for flexibility.
ExecutorService: Thread pool management. Avoids creating new threads for each task.
synchronized: Mutex on object monitor. Prevents concurrent modification of shared state.
volatile: Ensures variable read/write goes directly to main memory (not CPU cache). Does not provide atomicity.
Atomic classes: AtomicInteger, AtomicLong — CAS (Compare-And-Swap) operations without locking.
Lock interface: ReentrantLock provides more flexibility than synchronized (tryLock, timeout, fairness).

Java Memory Model: Defines visibility and ordering guarantees between threads.
happens-before relationship: If A happens-before B, A's effects are visible to B.

## Java Streams and Functional Interfaces

Streams (Java 8+): Pipeline of operations on collections. Lazy evaluation.
  List<Integer> evens = numbers.stream()
      .filter(n -> n % 2 == 0)
      .map(n -> n * 2)
      .collect(Collectors.toList());

Functional interfaces: Single abstract method. @FunctionalInterface annotation.
  - Predicate<T>: boolean test(T t)
  - Function<T,R>: R apply(T t)
  - Consumer<T>: void accept(T t)
  - Supplier<T>: T get()

Lambda expressions: (params) -> expression. Concise anonymous function implementation.
Method references: MyClass::staticMethod, obj::instanceMethod, MyClass::new.

## Spring Framework

Spring Boot: Convention-over-configuration, auto-configuration, embedded server (Tomcat/Jetty).
IoC Container: Manages bean lifecycle and dependency injection.
  - @Component, @Service, @Repository, @Controller: Stereotype annotations for auto-detection.
  - @Autowired: Field/constructor/setter injection. Prefer constructor injection for testability.
  - @Bean: Explicitly declare a bean in a @Configuration class.

Spring Data JPA: Repository pattern over JPA/Hibernate. Automatic query generation from method names.
Spring MVC: @RestController, @GetMapping, @PostMapping, @RequestBody, @PathVariable, @RequestParam.
Spring Security: Authentication (who are you?), Authorization (what can you do?).

## Software Development Principles

SOLID, DRY, KISS, YAGNI:
- DRY (Don't Repeat Yourself): Every piece of knowledge should have a single authoritative representation.
- KISS (Keep It Simple, Stupid): Prefer simple solutions over clever complex ones.
- YAGNI (You Aren't Gonna Need It): Don't add functionality until it's actually needed.

Code review best practices: Review for correctness, readability, test coverage, security, performance.
Refactoring: Improve code structure without changing external behavior. Always have tests before refactoring.

Git workflow: Feature branches, pull requests, code review, squash commits before merge, meaningful commit messages.
Conventional commits: feat: / fix: / docs: / refactor: / test: prefix format.
