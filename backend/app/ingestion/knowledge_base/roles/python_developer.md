# Python Developer Interview Preparation — Role: Python Developer
# Source: PrepPilot AI curated knowledge base

## Core Python Concepts

Python is dynamically typed, interpreted, and uses reference counting for memory management (CPython).

Data types: int, float, complex, str, bytes, list, tuple, dict, set, frozenset, bool, NoneType.

Key language features:
- List comprehensions: [x**2 for x in range(10) if x % 2 == 0] — concise, readable, faster than map/filter.
- Generator expressions: (x**2 for x in range(10)) — lazy evaluation, memory efficient.
- Generators (yield): Functions that return values lazily. Use for large datasets. __iter__ and __next__ protocol.
- Decorators: Functions that wrap other functions to add behaviour. Used for logging, auth, caching, timing.
- Context Managers: __enter__ / __exit__ or @contextmanager. Used with 'with' statement (file, DB connections).
- Metaclasses: Classes of classes. Used for framework internals (ORM models). Rarely needed in application code.
- Descriptors: __get__, __set__, __delete__. Used by property, classmethod, staticmethod.
- Dataclasses: @dataclass auto-generates __init__, __repr__, __eq__. Use for data-holding classes.

## Python Memory Management

Reference counting: Object is deallocated when reference count drops to 0.
Cyclic Garbage Collector: Handles reference cycles that ref counting misses.
Memory pools: Python manages small object pools (for ints, floats, etc.) to reduce malloc calls.
GIL: Prevents true parallel execution of Python threads (CPU-bound). Use multiprocessing or asyncio for concurrency.

## Object-Oriented Programming in Python

class MyClass(BaseClass):
    class_var = "shared"               # Class variable
    
    def __init__(self, value):
        self.instance_var = value      # Instance variable
    
    @classmethod
    def from_string(cls, s):           # Alternate constructor
        return cls(int(s))
    
    @staticmethod  
    def helper():                      # No access to class or instance
        pass
    
    @property
    def computed(self):                # Getter
        return self.instance_var * 2

Dunder methods: __str__, __repr__, __len__, __iter__, __next__, __eq__, __lt__, __hash__, __call__, __slots__.
Multiple inheritance: Python uses C3 linearization (MRO). Avoid diamond problem with cooperative super().
Abstract classes: abc.ABC and @abstractmethod enforce interface contracts.

## Concurrency in Python

threading: Suitable for I/O-bound tasks (network, file). GIL limits CPU-bound performance.
multiprocessing: True parallelism. Each process has its own GIL. Good for CPU-bound tasks.
asyncio: Single-threaded cooperative concurrency. Event loop, coroutines (async/await), tasks, futures.
  - Use asyncio for high-concurrency I/O (web servers, APIs, database queries).
  - Blocking code inside async functions must run in a thread pool: asyncio.to_thread() or loop.run_in_executor().

concurrent.futures: ThreadPoolExecutor (I/O) and ProcessPoolExecutor (CPU). Cleaner API than raw threads/processes.

## Testing in Python

pytest: Industry standard. Fixtures, parametrize, marks, plugins.
unittest: Built-in. Verbose but functional. Base for some frameworks.
Mocking: unittest.mock.Mock, MagicMock, patch. Use to isolate units from external dependencies.
Test patterns: Arrange-Act-Assert (AAA). One assert per test preferred.
Coverage: pytest-cov. Aim for 80%+ on critical business logic.

## Python Web Development (FastAPI, Django, Flask)

FastAPI:
- Modern, fast, async. Based on Starlette (ASGI) and Pydantic.
- Automatic OpenAPI/Swagger docs. Type annotations drive validation.
- Dependency injection system. Use Depends() for database sessions, auth, settings.

Django:
- Batteries included: ORM, admin, auth, templating, forms.
- MVT pattern (Model-View-Template). ORM uses active record pattern.
- Not async-native in core ORM (as of Django 4.x, async views supported).

Flask:
- Lightweight microframework. Explicit imports. WSGI by default.
- Good for small APIs, prototypes, or when full control is needed.

## Python for Data Science

Pandas: DataFrame operations, groupby, merge, pivot, time series, missing data handling.
NumPy: Vectorized array operations. Broadcasting. Mathematical functions.
Matplotlib/Seaborn: Data visualization.
Jupyter Notebooks: Interactive development. Not suitable for production code.

Data pipeline best practices: Avoid loops over rows (use vectorized ops), profile before optimizing, use generators for large files.
