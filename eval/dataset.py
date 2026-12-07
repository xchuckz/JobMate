"""
Evaluation Dataset for Career Platform (Section 10 Testing and Evaluation)
Contains 30 realistic Job Descriptions with hand-labelled required skills,
10 diverse candidate Resumes, and 20 sample candidate interview answers.
"""

EVAL_JDS = [
    {
        "id": "jd-1", "company": "Google", "title": "Software Engineer, Cloud Infrastructure",
        "text": "We are seeking a Software Engineer experienced in Go, Kubernetes, and distributed systems. Required skills: Go, Kubernetes, Docker, Linux, Distributed Systems. Preferred: C++, gRPC.",
        "ground_truth_skills": ["Go", "Kubernetes", "Docker", "Linux", "Distributed Systems"]
    },
    {
        "id": "jd-2", "company": "Amazon", "title": "SDE II, AWS DynamoDB",
        "text": "Looking for SDE II with Java, DynamoDB, and AWS experience. Must have: Java, DynamoDB, AWS, System Design, RESTful APIs.",
        "ground_truth_skills": ["Java", "Amazon DynamoDB", "Amazon Web Services", "System Design", "RESTful APIs"]
    },
    {
        "id": "jd-3", "company": "Stripe", "title": "Backend Engineer, Payments",
        "text": "Build mission-critical payment APIs. Required: Ruby, PostgreSQL, Redis, API Design, Microservices, Security Best Practices.",
        "ground_truth_skills": ["Ruby", "PostgreSQL", "Redis", "Microservices", "Security Best Practices"]
    },
    {
        "id": "jd-4", "company": "Meta", "title": "Software Engineer, Instagram Infrastructure",
        "text": "Seeking Python and Django engineers. Required: Python, Django, GraphQL, MySQL, Caching Strategies.",
        "ground_truth_skills": ["Python", "Django", "GraphQL", "MySQL", "Caching Strategies"]
    },
    {
        "id": "jd-5", "company": "Netflix", "title": "Senior Platform Engineer",
        "text": "Help power video streaming. Required: Java, Spring Boot, Apache Kafka, Cassandra, Kubernetes, Cloudflare.",
        "ground_truth_skills": ["Java", "Spring Boot", "Apache Kafka", "Apache Cassandra", "Kubernetes"]
    },
    {
        "id": "jd-6", "company": "Microsoft", "title": "Software Engineer, Azure Core",
        "text": "Develop cloud services in C#, .NET Core, Azure, Docker, and CI/CD pipelines.",
        "ground_truth_skills": ["C#", "ASP.NET Core", "Microsoft Azure", "Docker", "Continuous Integration"]
    },
    {
        "id": "jd-7", "company": "Uber", "title": "Backend Engineer, Marketplace Matching",
        "text": "Real-time dispatching. Required: Go, Apache Kafka, Redis, Microservices, Algorithms, MySQL.",
        "ground_truth_skills": ["Go", "Apache Kafka", "Redis", "Microservices", "Data Structures & Algorithms"]
    },
    {
        "id": "jd-8", "company": "Apple", "title": "Software Engineer, Services",
        "text": "Core services backend. Required: C++, Python, Linux Kernel, TCP/IP, Thread Synchronization.",
        "ground_truth_skills": ["C++", "Python", "Linux Kernel", "TCP/IP", "Thread Synchronization"]
    },
    {
        "id": "jd-9", "company": "Datadog", "title": "Platform Engineer, Ingestion",
        "text": "High throughput telemetry. Required: Go, Prometheus, OpenTelemetry, Kubernetes, Linux, eBPF.",
        "ground_truth_skills": ["Go", "Prometheus", "OpenTelemetry", "Kubernetes", "Linux"]
    },
    {
        "id": "jd-10", "company": "Goldman Sachs", "title": "Technology Analyst, Core Engineering",
        "text": "Financial platforms. Required: Java, Spring Boot, SQL, Object-Oriented Programming, Multithreading.",
        "ground_truth_skills": ["Java", "Spring Boot", "SQL", "Object-Oriented Programming", "Multithreading"]
    },
    {
        "id": "jd-11", "company": "TCS", "title": "System Engineer",
        "text": "Enterprise solutions. Required: Java, SQL, HTML5, CSS3, JavaScript, Git.",
        "ground_truth_skills": ["Java", "SQL", "HTML5", "CSS3", "JavaScript", "Git"]
    },
    {
        "id": "jd-12", "company": "Infosys", "title": "Specialist Programmer",
        "text": "Algorithms and competitive programming. Required: Python, Data Structures & Algorithms, Docker, Linux, PostgreSQL.",
        "ground_truth_skills": ["Python", "Data Structures & Algorithms", "Docker", "Linux", "PostgreSQL"]
    },
    {
        "id": "jd-13", "company": "Airbnb", "title": "Full Stack Engineer",
        "text": "Web platform. Required: React, TypeScript, Next.js, GraphQL, Node.js, Jest.",
        "ground_truth_skills": ["React", "TypeScript", "Next.js", "GraphQL", "Node.js", "Jest"]
    },
    {
        "id": "jd-14", "company": "Snowflake", "title": "Database Kernel Engineer",
        "text": "Cloud data warehouse. Required: C++, SQL, Database Indexing, Distributed Systems, Concurrency.",
        "ground_truth_skills": ["C++", "SQL", "Database Indexing", "Distributed Systems"]
    },
    {
        "id": "jd-15", "company": "DoorDash", "title": "Backend Engineer, Logistics",
        "text": "Routing optimization. Required: Kotlin, gRPC, Apache Kafka, PostgreSQL, AWS.",
        "ground_truth_skills": ["Kotlin", "gRPC", "Apache Kafka", "PostgreSQL", "Amazon Web Services"]
    },
    {
        "id": "jd-16", "company": "Figma", "title": "Web Performance Engineer",
        "text": "Collaborative browser editor. Required: WebAssembly, TypeScript, WebGL, C++, Canvas API.",
        "ground_truth_skills": ["WebAssembly", "TypeScript", "C++"]
    },
    {
        "id": "jd-17", "company": "Shopify", "title": "Senior Ruby Engineer",
        "text": "High scale commerce. Required: Ruby on Rails, MySQL, Redis, Background Jobs, Docker.",
        "ground_truth_skills": ["Ruby on Rails", "MySQL", "Redis", "Docker"]
    },
    {
        "id": "jd-18", "company": "Robinhood", "title": "Securities Backend Engineer",
        "text": "Order routing and execution. Required: Python, Go, PostgreSQL, Celery, Redis, Security Best Practices.",
        "ground_truth_skills": ["Python", "Go", "PostgreSQL", "Celery", "Redis", "Security Best Practices"]
    },
    {
        "id": "jd-19", "company": "Slack", "title": "Backend Messaging Engineer",
        "text": "Real-time communication. Required: Java, WebSocket, Redis, MySQL, Message Queues.",
        "ground_truth_skills": ["Java", "WebSocket", "Redis", "MySQL", "Message Queues"]
    },
    {
        "id": "jd-20", "company": "Cloudflare", "title": "Systems Engineer, Edge",
        "text": "Edge proxy routing. Required: Rust, Linux, TCP/IP, BGP, NGINX, DNS.",
        "ground_truth_skills": ["Rust", "Linux", "TCP/IP", "DNS", "NGINX"]
    },
    {
        "id": "jd-21", "company": "OpenAI", "title": "Inference Infrastructure Engineer",
        "text": "High performance serving. Required: Python, PyTorch, CUDA, Triton, Docker, Ray.",
        "ground_truth_skills": ["Python", "PyTorch", "CUDA", "Docker", "Ray"]
    },
    {
        "id": "jd-22", "company": "Discord", "title": "Voice and Video Infrastructure",
        "text": "Low latency voice routing. Required: Elixir, Rust, WebRTC, UDP, Linux.",
        "ground_truth_skills": ["Elixir", "Rust", "UDP", "Linux"]
    },
    {
        "id": "jd-23", "company": "Square", "title": "Payment Terminal Engineer",
        "text": "Hardware and mobile payments. Required: Android, Kotlin, Java, SQLite, RESTful APIs.",
        "ground_truth_skills": ["Kotlin", "Java", "SQLite", "RESTful APIs"]
    },
    {
        "id": "jd-24", "company": "Pinterest", "title": "Search & Discovery Engineer",
        "text": "Visual search. Required: Python, PyTorch, Elasticsearch, Apache Spark, Vector Embeddings.",
        "ground_truth_skills": ["Python", "PyTorch", "Elasticsearch", "Apache Spark", "Vector Embeddings"]
    },
    {
        "id": "jd-25", "company": "Twilio", "title": "Voice Platform Engineer",
        "text": "Telephony APIs. Required: Java, Go, SIP, WebRTC, AWS, Docker.",
        "ground_truth_skills": ["Java", "Go", "Amazon Web Services", "Docker"]
    },
    {
        "id": "jd-26", "company": "Coinbase", "title": "Blockchain Platform Engineer",
        "text": "Crypto custody platforms. Required: Go, Solidity, PostgreSQL, Docker, Cryptography.",
        "ground_truth_skills": ["Go", "Solidity", "PostgreSQL", "Docker"]
    },
    {
        "id": "jd-27", "company": "GitHub", "title": "Platform Infrastructure Engineer",
        "text": "Developer tool hosting. Required: Ruby, Go, Git, MySQL, Kubernetes, Prometheus.",
        "ground_truth_skills": ["Ruby", "Go", "Git", "MySQL", "Kubernetes", "Prometheus"]
    },
    {
        "id": "jd-28", "company": "Lyft", "title": "Fleet Orchestration Engineer",
        "text": "Autonomous fleet routing. Required: Python, C++, Go, Docker, Microservices, Kubernetes.",
        "ground_truth_skills": ["Python", "C++", "Go", "Docker", "Microservices", "Kubernetes"]
    },
    {
        "id": "jd-29", "company": "Palantir", "title": "Forward Deployed Software Engineer",
        "text": "Data integration platforms. Required: Java, TypeScript, React, PostgreSQL, Docker.",
        "ground_truth_skills": ["Java", "TypeScript", "React", "PostgreSQL", "Docker"]
    },
    {
        "id": "jd-30", "company": "ByteDance", "title": "Recommendation Engine Engineer",
        "text": "Video feed ranking. Required: C++, Python, PyTorch, Distributed Systems, High Concurrency.",
        "ground_truth_skills": ["C++", "Python", "PyTorch", "Distributed Systems"]
    }
]

EVAL_RESUMES = [
    {
        "id": "res-1",
        "text": "Jane Doe. Senior Backend Engineer with 5 years in Python, FastAPI, Docker, Kubernetes, PostgreSQL, Redis, and Git. Architected microservices.",
        "skills": ["Python", "FastAPI", "Docker", "Kubernetes", "PostgreSQL", "Redis", "Git"]
    },
    {
        "id": "res-2",
        "text": "John Smith. Java and Spring Boot developer. 4 years building enterprise solutions using Java, Spring Boot, MySQL, Apache Kafka, and AWS.",
        "skills": ["Java", "Spring Boot", "MySQL", "Apache Kafka", "Amazon Web Services"]
    },
    {
        "id": "res-3",
        "text": "Alice Johnson. Systems Programmer. Experienced in C++, Linux, Multithreading, TCP/IP, and Socket Programming.",
        "skills": ["C++", "Linux", "Multithreading", "TCP/IP"]
    },
    {
        "id": "res-4",
        "text": "Bob Lee. Full-Stack Developer with React, TypeScript, Node.js, Next.js, and MongoDB.",
        "skills": ["React", "TypeScript", "Node.js", "Next.js", "MongoDB"]
    },
    {
        "id": "res-5",
        "text": "Charlie Brown. DevOps Engineer. Kubernetes, Helm, Terraform, AWS, Docker, CI/CD, and Prometheus.",
        "skills": ["Kubernetes", "Helm", "Terraform", "Amazon Web Services", "Docker", "Continuous Integration", "Prometheus"]
    },
    {
        "id": "res-6",
        "text": "Diana Prince. Distributed systems in Go, gRPC, Apache Kafka, Docker, and PostgreSQL.",
        "skills": ["Go", "gRPC", "Apache Kafka", "Docker", "PostgreSQL"]
    },
    {
        "id": "res-7",
        "text": "Evan Wright. Data Engineer. Apache Spark, Python, SQL, Airflow, and Snowflake.",
        "skills": ["Apache Spark", "Python", "SQL", "Apache Airflow", "Snowflake"]
    },
    {
        "id": "res-8",
        "text": "Fiona Gallagher. Machine Learning Engineer with PyTorch, Python, Scikit-Learn, Pandas, and Docker.",
        "skills": ["PyTorch", "Python", "Scikit-Learn", "Pandas", "Docker"]
    },
    {
        "id": "res-9",
        "text": "George Clark. Ruby on Rails and backend developer. PostgreSQL, Redis, RSpec, and Docker.",
        "skills": ["Ruby on Rails", "PostgreSQL", "Redis", "Docker"]
    },
    {
        "id": "res-10",
        "text": "Hannah Abbott. Cloud platform engineer. Microsoft Azure, C#, ASP.NET Core, Docker, and SQL Server.",
        "skills": ["Microsoft Azure", "C#", "ASP.NET Core", "Docker", "Microsoft SQL Server"]
    }
]

# 20 Sample answers with human baseline ratings (0 to 5)
EVAL_ANSWERS = [
    ("How does a hash table achieve O(1) lookups?", "A hash table uses a hash function to map keys to array indices. If collisions occur, chaining with linked lists or open addressing resolves them. Average time is O(1).", 4.5),
    ("Explain process versus thread.", "A process has its own address space, whereas threads share the memory of their parent process. Threads are lighter to create.", 4.0),
    ("What are ACID properties?", "Atomicity, Consistency, Isolation, Durability. Atomicity means all-or-nothing, consistency maintains constraints, isolation handles concurrency, durability persists data via WAL.", 5.0),
    ("What is deadlock?", "Deadlock happens when processes block each other holding resources. The four Coffman conditions are mutual exclusion, hold and wait, no preemption, circular wait.", 4.8),
    ("Difference between TCP and UDP?", "TCP is connection-oriented and reliable with three-way handshake. UDP is connectionless and faster, used for streaming and games.", 4.2),
    ("What is virtual memory?", "It maps physical RAM to virtual addresses using paging and MMU, allowing isolation and exceeding physical memory capacity.", 4.3),
    ("Explain B+ trees in databases.", "B+ trees store keys in internal nodes and all records in leaf nodes linked together, providing balanced height and efficient disk range scans.", 4.7),
    ("What is DNS?", "It translates domain names to IP addresses.", 2.5),
    ("Explain CORS.", "CORS is cross origin sharing. Browser blocks requests without access control allow origin header.", 3.0),
    ("What is microservices?", "Splitting an app into smaller services communicating over network.", 2.8),
    ("How to design TinyURL?", "Use base62 encoding on unique 64-bit IDs, store in a key-value database, and cache hot redirects in Redis.", 4.5),
    ("Explain consistent hashing.", "Consistent hashing places nodes and keys on a virtual ring using hash functions. When a node is added, only K/N keys are moved, minimizing re-hashing.", 4.9),
    ("What is prompt injection?", "When untrusted user input contains instructions that override the system prompt, causing the LLM to behave improperly.", 4.4),
    ("How does JWT work?", "Header, payload, and signature separated by dots. Signed with secret key.", 3.5),
    ("Tell me about a bug you fixed.", "I fixed a race condition by adding a distributed lock in Redis with TTL expiration.", 3.8),
    ("What is Docker?", "Containers.", 1.2),
    ("Explain Python GIL.", "Global interpreter lock allows only one native thread to execute Python bytecode at a time.", 3.6),
    ("What is horizontal scaling?", "Adding more machines instead of bigger machines.", 3.0),
    ("Explain 2PC in distributed transactions.", "Two-Phase Commit has prepare phase where participants vote yes/no and commit phase where coordinator directs commit or abort.", 4.6),
    ("Why Argon2id for passwords?", "Argon2id combines resistance against side-channel and GPU cracking attacks using configurable memory cost and iterations.", 4.8)
]
