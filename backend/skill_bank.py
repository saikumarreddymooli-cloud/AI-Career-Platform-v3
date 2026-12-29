"""
CareerPilot skill question bank.

Every skill that the resume analyser can detect gets a multiple-choice test:
  * hand-written technical questions for the most common skills, plus
  * automatically generated concept questions (built from the skill catalogue
    below) so that *no* detected skill is left without a test.

Questions are deterministic: the same skill always produces the same questions
in the same order, so the submit endpoint can grade by question id.
"""

import json
import random
import zlib
from pathlib import Path

DATASET_DIR = Path(__file__).resolve().parent / "datasets"

PL = "Programming Languages"
WEB = "Web & Application Development"
DB = "Databases"
DATA = "Data & Analytics"
AI = "AI & Machine Learning"
CLOUD = "Cloud Computing"
DEVOPS = "DevOps & Automation"
VCS = "Version Control"
SYS = "Operating Systems & Networking"
SEC = "Cybersecurity"
QA = "Testing & QA"
ENT = "Enterprise Platforms"
MOB = "Mobile, Game & Embedded"
BC = "Blockchain & Web3"
MGMT = "Management & Professional Skills"
CS = "Computer Science Fundamentals"

# skill :: category :: one-line description
_CATALOGUE = """
C :: PL :: A low-level, compiled language that gives direct control over memory and hardware
C++ :: PL :: A compiled language that extends C with classes, templates and the standard template library
C# :: PL :: A modern object-oriented language from Microsoft used on the .NET platform
Java :: PL :: A class-based, object-oriented language that runs on the Java Virtual Machine
Python :: PL :: A high-level, readable language popular for scripting, automation, data science and web back ends
JavaScript :: PL :: The scripting language of the web that runs in browsers and on servers through Node.js
TypeScript :: PL :: A typed superset of JavaScript that compiles to plain JavaScript
Go :: PL :: A statically typed, compiled language from Google known for simple concurrency with goroutines
Rust :: PL :: A systems language that guarantees memory safety through ownership and borrowing
PHP :: PL :: A server-side scripting language widely used for dynamic websites
Ruby :: PL :: A dynamic, object-oriented language best known for the Rails web framework
Kotlin :: PL :: A concise JVM language that is the preferred language for Android development
Swift :: PL :: Apple's language for building iOS, macOS and watchOS applications
Scala :: PL :: A language that blends object-oriented and functional programming on the JVM
Perl :: PL :: A text-processing scripting language known for powerful regular expressions
Dart :: PL :: The language used by the Flutter framework to build cross-platform apps
R :: PL :: A language and environment designed for statistical computing and graphics
MATLAB :: PL :: A numerical computing environment for matrix operations, simulation and engineering analysis
Solidity :: PL :: A contract-oriented language for writing smart contracts on Ethereum
PowerShell :: PL :: A Microsoft task-automation shell and scripting language built on objects
Bash :: PL :: The common Unix shell and scripting language used to automate command-line tasks
HTML :: WEB :: The markup language that defines the structure and content of web pages
HTML5 :: WEB :: The current HTML standard adding semantic tags, audio, video and canvas support
CSS :: WEB :: The style sheet language that controls layout, colours and fonts of web pages
CSS3 :: WEB :: The modern CSS standard adding flexbox, grid, animations and media queries
React :: WEB :: A JavaScript library from Meta for building user interfaces from reusable components
React Native :: WEB :: A framework for building native mobile apps using React and JavaScript
Angular :: WEB :: A TypeScript-based front-end framework maintained by Google for single-page applications
Vue.js :: WEB :: A progressive JavaScript framework for building user interfaces and single-page apps
Next.js :: WEB :: A React framework that adds server-side rendering and file-based routing
Node.js :: WEB :: A JavaScript runtime that lets developers run JavaScript on the server
Express.js :: WEB :: A minimal web framework for building APIs and servers on Node.js
Django :: WEB :: A high-level Python web framework that follows the batteries-included philosophy
Flask :: WEB :: A lightweight Python micro-framework for building web applications and APIs
FastAPI :: WEB :: A modern, high-performance Python framework for APIs based on type hints
Spring Boot :: WEB :: A Java framework that simplifies building production-ready, stand-alone applications
ASP.NET :: WEB :: Microsoft's framework for building web applications and services on .NET
Laravel :: WEB :: A popular PHP framework with elegant syntax for building web applications
WordPress :: WEB :: An open-source content management system used to build websites and blogs
GraphQL :: WEB :: A query language for APIs that lets clients request exactly the data they need
REST API :: WEB :: An architectural style for web services that uses HTTP methods on resources
Microservices :: WEB :: An architecture that builds an application as small, independently deployable services
API Development :: WEB :: Designing and building interfaces that let software systems exchange data
OOP :: CS :: A programming paradigm based on objects, encapsulation, inheritance and polymorphism
Data Structures and Algorithms :: CS :: The study of organizing data efficiently and the step-by-step methods used to solve problems
Algorithms :: CS :: Well-defined step-by-step procedures for solving problems and processing data
Git :: VCS :: A distributed version control system for tracking changes in source code
GitHub :: VCS :: A hosting platform for Git repositories with pull requests and collaboration tools
GitLab :: VCS :: A Git hosting platform with built-in CI/CD pipelines and issue tracking
Bitbucket :: VCS :: Atlassian's Git repository hosting service that integrates with Jira
SQL :: DB :: The standard language for querying and managing data in relational databases
MySQL :: DB :: A popular open-source relational database management system
PostgreSQL :: DB :: An advanced open-source relational database known for standards compliance and extensibility
Oracle :: DB :: A commercial enterprise relational database from Oracle Corporation
SQL Server :: DB :: Microsoft's relational database management system that uses T-SQL
MongoDB :: DB :: A document-oriented NoSQL database that stores data as JSON-like documents
Redis :: DB :: An in-memory key-value store used for caching, queues and fast data access
SQLite :: DB :: A lightweight, serverless, file-based relational database engine
Cassandra :: DB :: A distributed wide-column NoSQL database designed for high availability at scale
DynamoDB :: DB :: A fully managed NoSQL key-value and document database from AWS
Snowflake :: DATA :: A cloud data warehouse platform that separates storage from compute
BigQuery :: DATA :: Google Cloud's serverless, highly scalable data warehouse for analytics
Databricks :: DATA :: A unified analytics platform built around Apache Spark for big data and machine learning
Hadoop :: DATA :: An open-source framework for distributed storage (HDFS) and processing of big data
Apache Spark :: DATA :: A fast distributed engine for large-scale data processing and analytics
ETL :: DATA :: The process of extracting, transforming and loading data into a target system
ELT :: DATA :: A pipeline pattern where raw data is loaded first and transformed inside the warehouse
Data Warehousing :: DATA :: Storing integrated historical data from many sources for reporting and analysis
Data Modeling :: DATA :: Designing the structure and relationships of data using entities, keys and schemas
Data Analysis :: DATA :: Inspecting, cleaning and interpreting data to discover insights and support decisions
Statistics :: DATA :: The science of collecting, analysing and interpreting numerical data
Excel :: DATA :: Microsoft's spreadsheet application for calculations, formulas, pivot tables and charts
Advanced Excel :: DATA :: Advanced spreadsheet techniques such as lookups, pivot tables, Power Query and macros
VBA :: DATA :: The scripting language used to automate tasks inside Microsoft Office applications
Power BI :: DATA :: Microsoft's business intelligence tool for interactive dashboards and reports
DAX :: DATA :: The formula language used for calculations in Power BI and Analysis Services
Power Query :: DATA :: A data connection and transformation tool used in Excel and Power BI
Tableau :: DATA :: A visual analytics platform for building interactive dashboards
Looker :: DATA :: Google Cloud's business intelligence platform built around the LookML modelling layer
Pandas :: DATA :: A Python library that provides DataFrames for data manipulation and analysis
NumPy :: DATA :: A Python library for fast numerical computing with multi-dimensional arrays
Matplotlib :: DATA :: A Python library for creating static, animated and interactive charts
Seaborn :: DATA :: A Python statistical visualization library built on top of Matplotlib
Scikit-learn :: AI :: A Python library offering classical machine learning algorithms and model tools
TensorFlow :: AI :: An open-source deep learning framework developed by Google
PyTorch :: AI :: An open-source deep learning framework from Meta known for dynamic computation graphs
Machine Learning :: AI :: Building systems that learn patterns from data to make predictions without explicit rules
Deep Learning :: AI :: Machine learning that uses multi-layer neural networks to learn complex patterns
Artificial Intelligence :: AI :: The field of building systems that perform tasks normally requiring human intelligence
Generative AI :: AI :: Models that create new content such as text, images or code from learned patterns
Natural Language Processing :: AI :: The area of AI that enables computers to understand and generate human language
NLP :: AI :: The area of AI that enables computers to understand and generate human language
Computer Vision :: AI :: The area of AI that enables computers to interpret images and video
LLM :: AI :: A large language model trained on massive text data to understand and generate language
MLOps :: AI :: Practices for deploying, monitoring and maintaining machine learning models in production
AWS :: CLOUD :: Amazon's cloud platform offering compute, storage, database and networking services
Amazon Web Services :: CLOUD :: Amazon's cloud platform offering compute, storage, database and networking services
Azure :: CLOUD :: Microsoft's cloud computing platform and services
Microsoft Azure :: CLOUD :: Microsoft's cloud computing platform and services
Google Cloud :: CLOUD :: Google's public cloud platform with compute, data and machine learning services
GCP :: CLOUD :: Google's public cloud platform with compute, data and machine learning services
EC2 :: CLOUD :: The AWS service that provides resizable virtual servers in the cloud
S3 :: CLOUD :: The AWS object storage service for storing and retrieving any amount of data
Lambda :: CLOUD :: The AWS serverless service that runs code in response to events without managing servers
IAM :: CLOUD :: Identity and Access Management: controls who can access which cloud resources
Cloud Computing :: CLOUD :: Delivering computing resources such as servers, storage and databases over the internet
Cloud Security :: CLOUD :: Protecting cloud data, applications and infrastructure from threats
Docker :: DEVOPS :: A platform that packages applications and dependencies into portable containers
Kubernetes :: DEVOPS :: An open-source system for orchestrating and scaling containerized applications
Jenkins :: DEVOPS :: An open-source automation server used to build CI/CD pipelines
Terraform :: DEVOPS :: An infrastructure-as-code tool that provisions resources from declarative configuration files
Ansible :: DEVOPS :: An agentless automation tool that configures systems using YAML playbooks
Helm :: DEVOPS :: The package manager for Kubernetes that deploys applications using charts
ArgoCD :: DEVOPS :: A declarative GitOps continuous-delivery tool for Kubernetes
CI/CD :: DEVOPS :: Automating the building, testing and deployment of code changes
DevOps :: DEVOPS :: A culture and set of practices that unite development and operations for faster delivery
GitOps :: DEVOPS :: Using Git as the single source of truth for infrastructure and application deployment
Site Reliability Engineering :: DEVOPS :: Applying software engineering to operations to keep services reliable and scalable
SRE :: DEVOPS :: Applying software engineering to operations to keep services reliable and scalable
Linux :: SYS :: An open-source, Unix-like operating system kernel used widely on servers
Ubuntu :: SYS :: A popular Debian-based Linux distribution for desktops and servers
Red Hat :: SYS :: A vendor of enterprise Linux distributions and open-source solutions
Windows Server :: SYS :: Microsoft's server operating system for managing networks, users and services
Active Directory :: SYS :: Microsoft's directory service for managing users, computers and policies in a domain
Networking :: SYS :: Connecting devices and systems so they can communicate and share data
TCP/IP :: SYS :: The suite of communication protocols that underlies the internet
DNS :: SYS :: The system that translates domain names into IP addresses
DHCP :: SYS :: A protocol that automatically assigns IP addresses to devices on a network
HTTP :: SYS :: The application protocol used to transfer web pages and API data
HTTPS :: SYS :: HTTP secured with TLS encryption
VPN :: SYS :: A virtual private network that creates an encrypted tunnel over a public network
Routing and Switching :: SYS :: Forwarding traffic between networks with routers and within a network with switches
Firewall :: SEC :: A security control that filters network traffic based on rules
Wireshark :: SEC :: A packet-capture tool for analysing network traffic in detail
Nmap :: SEC :: A network scanner used to discover hosts and open ports
Cybersecurity :: SEC :: Protecting systems, networks and data from digital attacks
Information Security :: SEC :: Protecting the confidentiality, integrity and availability of information
Ethical Hacking :: SEC :: Authorized testing of systems to find vulnerabilities before attackers do
Penetration Testing :: SEC :: A simulated, authorized attack used to assess the security of a system
Pen Testing :: SEC :: A simulated, authorized attack used to assess the security of a system
OWASP :: SEC :: A community that publishes web application security guidance such as the Top 10
Burp Suite :: SEC :: A proxy-based toolkit for testing the security of web applications
Metasploit :: SEC :: A framework used to develop and run exploits during penetration tests
SIEM :: SEC :: A platform that collects and correlates security logs to detect threats
Splunk :: SEC :: A platform for searching, monitoring and analysing machine-generated log data
Microsoft Sentinel :: SEC :: Microsoft's cloud-native SIEM and SOAR solution
SOC :: SEC :: A Security Operations Center that monitors and responds to security events
Incident Response :: SEC :: The structured process of detecting, containing and recovering from security incidents
Digital Forensics :: SEC :: Collecting and analysing digital evidence in a legally sound way
DFIR :: SEC :: Digital Forensics and Incident Response: investigating and handling security incidents
Malware Analysis :: SEC :: Studying malicious software to understand its behaviour and impact
Reverse Engineering :: SEC :: Analysing compiled software to understand how it works without source code
Threat Intelligence :: SEC :: Collecting and analysing information about adversaries and their techniques
Threat Hunting :: SEC :: Proactively searching networks for threats that evaded automated detection
Vulnerability Assessment :: SEC :: Identifying and rating weaknesses in systems and applications
Vulnerability Management :: SEC :: The continuous cycle of finding, prioritizing and fixing vulnerabilities
Red Team :: SEC :: A group that simulates real attackers to test an organization's defences
Blue Team :: SEC :: The defenders who monitor, detect and respond to attacks
Purple Team :: SEC :: Red and blue teams collaborating to improve detection and defences
Application Security :: SEC :: Building and testing software so that it resists attacks
AppSec :: SEC :: Building and testing software so that it resists attacks
Network Security :: SEC :: Protecting network infrastructure and traffic from unauthorized access and attacks
Endpoint Security :: SEC :: Protecting laptops, servers and mobile devices from threats
EDR :: SEC :: Endpoint Detection and Response: continuous monitoring and response on endpoints
IDS/IPS :: SEC :: Systems that detect and optionally block malicious network activity
Zero Trust :: SEC :: A security model that never trusts by default and verifies every access request
PAM :: SEC :: Privileged Access Management: controlling and auditing powerful accounts
PKI :: SEC :: Public Key Infrastructure: the system of certificates and keys that enables trusted encryption
Cryptography :: SEC :: The science of securing information using encryption, hashing and digital signatures
ISO 27001 :: SEC :: An international standard for information security management systems
GRC :: SEC :: Governance, Risk and Compliance: aligning security with policy and regulation
Risk Management :: SEC :: Identifying, assessing and treating risks to an organization
Compliance :: SEC :: Meeting legal, regulatory and policy requirements
PCI DSS :: SEC :: The security standard for organizations that handle payment card data
SAST :: SEC :: Static Application Security Testing: analysing source code for vulnerabilities
DAST :: SEC :: Dynamic Application Security Testing: testing a running application for vulnerabilities
DevSecOps :: SEC :: Integrating security practices throughout the DevOps pipeline
Secure Coding :: SEC :: Writing software in ways that avoid common security flaws
Data Loss Prevention :: SEC :: Technology and policy that stop sensitive data from leaving an organization
DLP :: SEC :: Technology and policy that stop sensitive data from leaving an organization
OT Security :: SEC :: Protecting operational technology such as industrial control systems
ICS Security :: SEC :: Protecting industrial control systems that run physical processes
SCADA :: SEC :: Supervisory control and data acquisition systems that monitor industrial processes
IoT Security :: SEC :: Protecting internet-connected devices and their data from attack
Fuzzing :: SEC :: Feeding random or malformed input to software to uncover bugs and vulnerabilities
Exploit Development :: SEC :: Writing code that takes advantage of a vulnerability
Cloud Security Posture Management :: SEC :: Continuously detecting cloud misconfigurations and compliance risks
CSPM :: SEC :: Continuously detecting cloud misconfigurations and compliance risks
CIEM :: SEC :: Cloud Infrastructure Entitlement Management: managing excessive cloud permissions
Phishing Analysis :: SEC :: Examining suspicious emails and links to identify social-engineering attacks
OSINT :: SEC :: Open-source intelligence: gathering information from publicly available sources
Agile :: MGMT :: An iterative approach to delivering software in small increments with frequent feedback
Scrum :: MGMT :: An Agile framework that uses sprints, roles and ceremonies
Jira :: MGMT :: Atlassian's tool for issue tracking and Agile project management
Confluence :: MGMT :: Atlassian's team wiki for documentation and collaboration
Selenium :: QA :: A tool for automating web browsers to test web applications
Playwright :: QA :: A Microsoft framework for reliable end-to-end browser testing
Cypress :: QA :: A JavaScript end-to-end testing framework that runs in the browser
JUnit :: QA :: The standard unit-testing framework for Java
PyTest :: QA :: A popular Python testing framework with simple syntax and fixtures
Postman :: QA :: A tool for designing, testing and documenting APIs
API Testing :: QA :: Verifying that APIs return correct data, status codes and error handling
Manual Testing :: QA :: Testing software by hand without automation scripts
Automation Testing :: QA :: Using scripts and tools to run tests automatically
Performance Testing :: QA :: Measuring how a system behaves under load for speed and stability
Software Testing :: QA :: Evaluating software to find defects and verify it meets requirements
QA :: QA :: Quality assurance: processes that ensure software meets quality standards
Power Platform :: ENT :: Microsoft's low-code suite of Power BI, Power Apps, Power Automate and Power Pages
SAP :: ENT :: Enterprise resource planning software used to run business processes
ABAP :: ENT :: SAP's proprietary programming language
Salesforce :: ENT :: A leading cloud CRM platform for sales, service and marketing
ServiceNow :: ENT :: A cloud platform for IT service management and workflow automation
Dynamics 365 :: ENT :: Microsoft's suite of ERP and CRM business applications
Unity :: MOB :: A cross-platform game engine that uses C# scripting
Unreal Engine :: MOB :: Epic Games' real-time engine known for high-fidelity 3D games
Flutter :: MOB :: Google's UI toolkit for building cross-platform apps from one Dart codebase
Android :: MOB :: Google's mobile operating system and app platform
iOS :: MOB :: Apple's mobile operating system and app platform
Embedded Systems :: MOB :: Computer systems built into devices to perform dedicated functions
Firmware :: MOB :: Low-level software that controls hardware devices
RTOS :: MOB :: A real-time operating system that guarantees tasks meet timing deadlines
Robotics :: MOB :: Designing and programming machines that sense, decide and act
Blockchain :: BC :: A distributed ledger that records transactions in linked, tamper-resistant blocks
Web3 :: BC :: A decentralized vision of the web built on blockchains and tokens
Smart Contracts :: BC :: Self-executing programs stored on a blockchain
Product Management :: MGMT :: Defining what to build by guiding a product from strategy through delivery
Project Management :: MGMT :: Planning, executing and delivering projects within scope, time and budget
Business Analysis :: MGMT :: Analysing business needs and translating them into requirements and solutions
Requirements Gathering :: MGMT :: Collecting and documenting what stakeholders need from a system
Communication :: MGMT :: Conveying ideas clearly and listening effectively to colleagues and stakeholders
Problem Solving :: MGMT :: Analysing a problem, generating options and choosing an effective solution
Programming :: CS :: Writing instructions in a language that a computer can execute
Security Fundamentals :: SEC :: Core security concepts such as the CIA triad, authentication and least privilege
Database Management :: DB :: Designing, administering, securing and tuning databases
"""

_CATEGORY_NAMES = {
    "PL": PL, "WEB": WEB, "DB": DB, "DATA": DATA, "AI": AI, "CLOUD": CLOUD,
    "DEVOPS": DEVOPS, "VCS": VCS, "SYS": SYS, "SEC": SEC, "QA": QA,
    "ENT": ENT, "MOB": MOB, "BC": BC, "MGMT": MGMT, "CS": CS,
}

SKILL_INFO = {}
for _line in _CATALOGUE.strip().splitlines():
    _name, _cat, _desc = [part.strip() for part in _line.split(" :: ", 2)]
    SKILL_INFO[_name] = (_CATEGORY_NAMES[_cat], _desc)

_EXTRA_ALIASES = {
    "js": "JavaScript", "ts": "TypeScript", "reactjs": "React", "react js": "React",
    "node": "Node.js", "nodejs": "Node.js", "node js": "Node.js", "vue": "Vue.js",
    "express": "Express.js", "postgres": "PostgreSQL", "google cloud platform": "Google Cloud",
    "k8s": "Kubernetes", "sklearn": "Scikit-learn", "scikit learn": "Scikit-learn",
    "ml": "Machine Learning", "ai": "Artificial Intelligence", "dsa": "Data Structures and Algorithms",
    "object oriented programming": "OOP", "restful api": "REST API", "rest": "REST API",
    "ms excel": "Excel", "powerbi": "Power BI", "ci cd": "CI/CD", "cicd": "CI/CD",
}


def _load_aliases():
    aliases = {k.casefold(): v for k, v in _EXTRA_ALIASES.items()}
    try:
        data = json.loads((DATASET_DIR / "technical_skills.json").read_text(encoding="utf-8"))
        aliases.update({k.casefold(): v for k, v in data.get("aliases", {}).items()})
    except (OSError, ValueError):
        pass
    return aliases


_ALIASES = _load_aliases()
_LOOKUP = {name.casefold(): name for name in SKILL_INFO}


def resolve_skill(name):
    """Return the canonical skill name that has a test, or None."""
    key = str(name or "").strip().casefold()
    if not key:
        return None
    if key in _LOOKUP:
        return _LOOKUP[key]
    alias = _ALIASES.get(key)
    if alias and alias.casefold() in _LOOKUP:
        return _LOOKUP[alias.casefold()]
    return None


def all_skills():
    return sorted(SKILL_INFO, key=str.casefold)


# ------------------------------------------------------------------
# "Having" a broad skill because you have a more specific one
# ------------------------------------------------------------------
_PROGRAMMING = {s for s, (c, _) in SKILL_INFO.items() if c == PL and s not in {"Bash", "PowerShell"}}
IMPLIED_BY = {
    "programming": _PROGRAMMING | {"oop", "bash", "powershell"},
    "security fundamentals": {s for s, (c, _) in SKILL_INFO.items() if c == SEC},
    "cybersecurity": {s for s, (c, _) in SKILL_INFO.items() if c == SEC and s != "Cybersecurity"},
    "database management": {s for s, (c, _) in SKILL_INFO.items() if c == DB},
    "cloud computing": {"AWS", "Azure", "Google Cloud", "EC2", "S3", "Lambda", "Cloud Security"},
    "networking": {"TCP/IP", "DNS", "DHCP", "Routing and Switching", "VPN", "HTTP", "HTTPS", "Wireshark", "Firewall"},
    "linux": {"Ubuntu", "Red Hat", "Bash"},
    "html": {"HTML5"}, "css": {"CSS3"}, "html5": {"HTML"}, "css3": {"CSS"},
    "data analysis": {"Pandas", "Power BI", "Tableau", "Excel", "Statistics"},
    "machine learning": {"Scikit-learn", "TensorFlow", "PyTorch", "Deep Learning"},
    "ci/cd": {"Jenkins", "GitLab", "GitOps", "ArgoCD"},
    "devops": {"Docker", "Kubernetes", "Terraform", "Ansible", "Jenkins"},
    "software testing": {"Selenium", "Playwright", "Cypress", "JUnit", "PyTest", "Postman", "Manual Testing", "Automation Testing"},
    "api testing": {"Postman"},
    "problem solving": {"Data Structures and Algorithms", "Algorithms"},
    "sql": {"MySQL", "PostgreSQL", "SQL Server", "Oracle", "SQLite"},
}
IMPLIED_BY = {k: {v.casefold() for v in vals} for k, vals in IMPLIED_BY.items()}


def skill_satisfied(required, have_lower):
    """True if the candidate (set of lower-case skills) covers a required skill."""
    key = str(required or "").strip().casefold()
    if key in have_lower:
        return True
    canon = resolve_skill(required)
    if canon and canon.casefold() in have_lower:
        return True
    return bool(IMPLIED_BY.get(key, set()) & have_lower)


# ------------------------------------------------------------------
# Hand-written questions: "question || correct || wrong1 || wrong2 || wrong3"
# ------------------------------------------------------------------
_HAND = {
"Java": """
Which keyword is used to inherit from a class in Java? || extends || implements || inherits || super
What does JVM stand for? || Java Virtual Machine || Java Variable Method || Joint Visual Module || Java Version Manager
Which collection does not allow duplicate elements? || Set || List || ArrayList || Queue
Which keyword prevents a method from being overridden? || final || static || abstract || private
What is the entry point method of a Java application? || public static void main(String[] args) || void start() || public void run() || static int main()
""",
"JavaScript": """
Which keyword declares a block-scoped variable that can be reassigned? || let || var || const || static
What does === check in JavaScript? || Value and type equality || Value equality only || Reference address only || Assignment
Which method adds an element to the end of an array? || push() || pop() || shift() || unshift()
What does a Promise represent? || The eventual result of an asynchronous operation || A synchronous loop || A CSS rule || A database table
What does JSON.parse() do? || Converts a JSON string into an object || Converts an object into a string || Sends an HTTP request || Deletes a property
""",
"TypeScript": """
What is TypeScript mainly used for? || Adding static types to JavaScript || Styling web pages || Managing databases || Compiling Java code
Which file configures the TypeScript compiler? || tsconfig.json || package.json || webpack.xml || typescript.ini
Which keyword defines a contract describing the shape of an object? || interface || function || module || loop
What type should be used when a value could be any type but must be checked before use? || unknown || any || never || void
TypeScript code is compiled into what? || JavaScript || Python || Java bytecode || Machine code
""",
"C": """
Which function is used to print formatted output in C? || printf() || cout || print() || echo()
What does a pointer store? || A memory address || A file name || A function return type || A loop counter
Which header provides printf and scanf? || stdio.h || string.h || stdlib.h || math.h
Which function allocates memory dynamically? || malloc() || alloc_new() || new() || create()
What character ends a C string? || '\\0' || '\\n' || ';' || ' '
""",
"C++": """
Which operator is used to allocate memory dynamically in C++? || new || malloc only || alloc || create
What is a constructor? || A special member function that initializes an object || A function that deletes objects || A loop construct || A header file
Which feature allows multiple functions with the same name but different parameters? || Function overloading || Inheritance || Encapsulation || Templates only
What does the STL stand for? || Standard Template Library || Simple Type Language || Static Template Loader || System Thread Library
Which keyword makes a class member accessible only inside the class? || private || public || friend || virtual
""",
"C#": """
C# applications typically run on which platform? || .NET || JVM || Node.js || LLVM only
Which keyword defines a property accessor that reads a value? || get || read || fetch || return
What is LINQ used for? || Querying collections and data in a uniform way || Drawing graphics || Compiling code || Managing servers
Which keyword is used for asynchronous methods in C#? || async || thread || defer || parallel
Which keyword prevents a class from being inherited in C#? || sealed || final || static readonly || closed
""",
"HTML": """
Which tag creates a hyperlink? || <a> || <link> || <href> || <url>
Which tag defines the largest heading? || <h1> || <head> || <h6> || <title>
Which attribute provides alternative text for an image? || alt || title || src || caption
Which tag is used to create an unordered list? || <ul> || <ol> || <li> || <list>
Which element contains the visible page content? || <body> || <head> || <meta> || <html>
""",
"CSS": """
Which property changes the text colour? || color || font-color || text-style || foreground
Which CSS layout module arranges items in rows or columns? || Flexbox || Float only || Table-layout || Position: static
What does the box model include? || Content, padding, border and margin || Only width and height || Header, body and footer || Colour and font
Which selector targets an element with id "main"? || #main || .main || main# || *main
Which property controls the space outside an element's border? || margin || padding || spacing || outline-offset
""",
"React": """
What is JSX? || A syntax extension that lets you write HTML-like code in JavaScript || A database query language || A CSS preprocessor || A testing library
Which hook manages local state in a function component? || useState || useFetch || useRoute || useClass
What are props in React? || Inputs passed from a parent to a child component || Internal private state || CSS properties || Database fields
Why do list items need a key prop? || To help React identify which items changed || To style the items || To sort the list || To make them clickable
Which hook runs side effects such as data fetching? || useEffect || useMemo || useRef || useReducer
""",
"Node.js": """
Node.js is built on which JavaScript engine? || V8 || SpiderMonkey || Chakra || Nashorn
Which command installs a package using npm? || npm install || node get || npm fetch || node add
What does package.json contain? || Project metadata and dependencies || Compiled binaries || Database records || Browser cache
Which module is used to create an HTTP server in core Node.js? || http || net-server || web || serve
Node.js uses which programming model for I/O? || Non-blocking, event-driven || Blocking, thread-per-request only || Batch only || Synchronous only
""",
"Django": """
Which design pattern does Django follow? || MTV (Model-Template-View) || MVP only || Singleton only || Observer only
Which command creates a new Django project? || django-admin startproject || django new || python create app || pip start
What is the Django ORM used for? || Interacting with the database using Python classes || Rendering CSS || Compiling templates to C || Managing DNS
Which file maps URLs to views? || urls.py || models.py || settings.py || admin.py
Which command applies database migrations? || python manage.py migrate || python manage.py runserver || django sync || python manage.py shell
""",
"Flask": """
Flask is best described as a what? || Lightweight Python micro-framework || Full-stack framework with a built-in ORM || JavaScript library || Database engine
Which decorator defines a route in Flask? || @app.route || @flask.url || @route.add || @app.link
Which template engine does Flask use by default? || Jinja2 || Mustache || Handlebars || Twig
Which object holds incoming request data in Flask? || request || response || session only || g.cookie
Which function returns JSON from a Flask view? || jsonify() || render_json() || to_json() || send_data()
""",
"FastAPI": """
FastAPI uses which Python feature to validate request data? || Type hints with Pydantic || Global variables || Print statements || Lambda functions
Which server is commonly used to run FastAPI apps? || Uvicorn || Apache Tomcat || IIS only || Gunicorn sync worker only
Where does FastAPI provide automatic interactive documentation? || /docs || /help || /swagger-ui.xml || /readme
Which keyword makes an endpoint asynchronous? || async def || await def || def async || thread def
Which exception returns an HTTP error from a FastAPI endpoint? || HTTPException || ValueError only || ErrorResponse || StopIteration
""",
"REST API": """
Which HTTP method is normally used to create a new resource? || POST || GET || DELETE || HEAD
What does a 404 status code mean? || Resource not found || Server error || Created successfully || Unauthorized
Which HTTP method is idempotent and used to replace a resource? || PUT || POST || PATCH only || CONNECT
What does "stateless" mean in REST? || Each request contains all information needed to process it || The server stores session data forever || No database is used || No HTTP is used
Which format is most commonly used in REST API responses? || JSON || BMP || EXE || MP3
""",
"MySQL": """
Which command creates a new database in MySQL? || CREATE DATABASE || NEW DATABASE || MAKE DATABASE || ADD DATABASE
Which storage engine supports transactions by default in MySQL? || InnoDB || MyISAM || CSV || Memory
Which clause filters rows after grouping? || HAVING || WHERE || ORDER BY || LIMIT
Which constraint uniquely identifies each row? || PRIMARY KEY || FOREIGN KEY || CHECK || DEFAULT
Which command shows all tables in the current MySQL database? || SHOW TABLES || LIST TABLES || DESCRIBE ALL || SELECT TABLES
""",
"PostgreSQL": """
Which data type stores JSON with indexing support in PostgreSQL? || JSONB || TEXTJSON || BLOBJSON || DOC
Which command opens the PostgreSQL command-line client? || psql || pgrun || postgres-cli only || sqlplus
What does MVCC provide in PostgreSQL? || Concurrent access without readers blocking writers || Automatic backups || Data compression only || Cloud hosting
Which keyword returns data from an INSERT in PostgreSQL? || RETURNING || OUTPUT || FETCH || YIELD
Which feature lets you reuse a named subquery in a single statement? || CTE (WITH clause) || Trigger || View materialization only || Sequence
""",
"MongoDB": """
MongoDB stores data in what format? || BSON documents || Fixed-width rows || XML tables || CSV files
What is a collection in MongoDB? || A group of documents || A single field || A user account || An index type
Which method inserts one document? || insertOne() || addRow() || putDoc() || create()
Which field uniquely identifies a MongoDB document by default? || _id || id_key || uuid || pk
Which query language feature processes documents through stages? || Aggregation pipeline || JOIN clause || Stored procedure || View table
""",
"Pandas": """
What is the main two-dimensional data structure in Pandas? || DataFrame || Tensor || Array only || Matrix list
Which method shows the first rows of a DataFrame? || head() || top() || first_rows() || peek()
Which method fills missing values? || fillna() || dropna() only || replace_missing() || fix()
Which function reads a CSV file into a DataFrame? || read_csv() || load_csv() || open_data() || import_csv()
Which method groups rows for aggregation? || groupby() || cluster() || aggregate_by() || partition()
""",
"NumPy": """
What is the core object of NumPy? || ndarray || DataFrame || Series || Tensor
Which function creates an array of zeros? || np.zeros() || np.empty_list() || np.null() || np.blank()
What is broadcasting in NumPy? || Applying operations on arrays of different shapes || Sending arrays over a network || Printing arrays || Sorting arrays
Which attribute returns the dimensions of an array? || shape || size_of || dim_list || length
Why are NumPy arrays faster than Python lists for math? || They use contiguous typed memory and vectorized operations || They use more memory || They run in the browser || They avoid CPU usage
""",
"Machine Learning": """
What is overfitting? || A model fits training data too closely and generalizes poorly || A model is too simple || Training stops early || Data has no labels
Which type of learning uses labelled data? || Supervised learning || Unsupervised learning || Reinforcement learning only || Clustering
Which algorithm is commonly used for classification? || Logistic regression || K-means || PCA || Apriori
Why split data into training and test sets? || To evaluate performance on unseen data || To reduce file size || To remove outliers || To encrypt data
Which metric suits a regression problem? || Mean squared error || Accuracy || Precision || Recall
""",
"Deep Learning": """
What is the basic unit of a neural network? || Neuron (node) || Pixel || Tree || Cluster
What does an activation function do? || Introduces non-linearity || Stores weights on disk || Splits the dataset || Normalizes file names
Which algorithm updates weights using gradients? || Backpropagation || Binary search || Merge sort || Hashing
Which network type is commonly used for images? || Convolutional neural network || Linked list || Decision stump || Bloom filter
What is an epoch? || One complete pass over the training data || One neuron || One layer || One test sample
""",
"Kubernetes": """
What is the smallest deployable unit in Kubernetes? || Pod || Node || Cluster || Namespace
Which object keeps a desired number of pod replicas running? || Deployment || Secret || Ingress || Volume claim
Which command lists pods? || kubectl get pods || kubectl show nodes || kubectl list || docker ps
What does a Service provide? || A stable network endpoint for pods || A container image registry || A CPU scheduler || Log storage
Which object stores sensitive data such as passwords? || Secret || ConfigMap || Namespace || Label
""",
"Terraform": """
Terraform configuration is written in which language? || HCL || YAML only || Bash || SQL
Which command previews changes before applying them? || terraform plan || terraform show-all || terraform preview-apply || terraform diff
What does the state file track? || Real-world resources managed by Terraform || Source code history || User passwords || CI logs
Which command initializes a working directory? || terraform init || terraform start || terraform setup || terraform begin
What is a Terraform module? || A reusable group of resources || A cloud provider || A state backend only || A CLI plugin for editors
""",
"Jenkins": """
What is a Jenkinsfile? || A file that defines a pipeline as code || A plugin binary || A log archive || A user list
Which language syntax is used for Jenkins declarative pipelines? || Groovy-based DSL || Java bytecode || SQL || HTML
What is a Jenkins agent? || A machine that executes pipeline work || A browser plugin || A Git branch || A user role
What commonly triggers a Jenkins build? || A code commit or webhook || A monitor resolution change || A DNS lookup || A spreadsheet edit
Which stage normally follows build in a typical pipeline? || Test || Delete repository || Format disk || Reboot server
""",
"Ansible": """
Ansible playbooks are written in which format? || YAML || XML || JSON only || Binary
Why is Ansible called agentless? || It connects over SSH without installing agents || It has no configuration || It needs no inventory || It runs only in the cloud
What is an inventory in Ansible? || A list of managed hosts || A list of playbook tasks || A log file || A role template
What does idempotent mean for Ansible modules? || Running them repeatedly gives the same end state || They run only once ever || They need root only || They skip checks
Which command runs a playbook? || ansible-playbook || ansible-run || play-ansible || ansible-start
""",
"Azure": """
Which Azure service provides virtual machines? || Azure Virtual Machines || Azure Blob Storage || Azure DevOps || Azure Monitor
Which service stores unstructured objects such as files and images? || Blob Storage || Azure SQL || Azure Functions || Azure Policy
What is an Azure Resource Group? || A logical container for related resources || A billing invoice || A virtual network || A user account
Which service is Microsoft's identity platform? || Microsoft Entra ID (Azure AD) || Azure Backup || Azure Advisor || Azure Cost Management
Which service runs event-driven serverless code? || Azure Functions || Azure Arc || Azure Bastion || Azure Lighthouse
""",
"Google Cloud": """
Which Google Cloud service provides virtual machines? || Compute Engine || Cloud Storage || BigQuery || Pub/Sub
Which service is a serverless data warehouse? || BigQuery || Cloud Run || Cloud Build || Firestore
Which service stores objects such as files and backups? || Cloud Storage || Cloud DNS || Cloud Armor || Cloud Scheduler
What is Google Kubernetes Engine (GKE)? || A managed Kubernetes service || A database engine || A CDN || An IDE
Which service handles asynchronous messaging? || Pub/Sub || Cloud Trace || Cloud Shell || Cloud CDN
""",
"CI/CD": """
What does CI stand for? || Continuous Integration || Code Inspection || Central Infrastructure || Cloud Instance
What is the main goal of continuous integration? || Merge and test code changes frequently || Delete old branches || Increase server cost || Avoid code review
What does continuous delivery ensure? || Code is always in a deployable state || Code is never tested || Servers never restart || No version control is needed
What is a pipeline? || An automated sequence of build, test and deploy steps || A network cable || A branch name || A database backup
Which practice reduces risk when releasing a new version? || Automated tests and gradual rollout || Deploying manually without tests || Skipping reviews || Editing production directly
""",
"Networking": """
How many layers does the OSI model have? || 7 || 5 || 4 || 9
Which device connects different networks and forwards packets between them? || Router || Hub || Repeater || Patch panel
What does an IP address identify? || A device on a network || A website's design || A user password || A file type
Which protocol resolves domain names to IP addresses? || DNS || ARP only || SMTP || FTP
What is a subnet mask used for? || Separating the network and host portions of an IP address || Encrypting traffic || Compressing packets || Assigning domain names
""",
"TCP/IP": """
Which protocol provides reliable, ordered delivery? || TCP || UDP || ICMP || ARP
What is the three-way handshake used for? || Establishing a TCP connection || Encrypting a session || Assigning an IP address || Resolving a hostname
Which protocol is connectionless and faster but unreliable? || UDP || TCP || HTTPS || SSH
What does ICMP ping test? || Reachability of a host || Disk speed || Password strength || DNS records
At which OSI layer does IP operate? || Network layer || Application layer || Physical layer || Session layer
""",
"Cybersecurity": """
What does the CIA triad stand for? || Confidentiality, Integrity, Availability || Control, Inspect, Authorize || Cryptography, Identity, Access || Confidentiality, Identity, Audit
What is phishing? || A social-engineering attack that tricks users into revealing information || A hardware failure || A network cable fault || A database backup method
What does multi-factor authentication add? || More than one proof of identity || A longer password only || Faster login only || Automatic updates
Which practice reduces the impact of ransomware? || Regular offline backups || Disabling updates || Sharing admin passwords || Opening unknown attachments
What is the purpose of a firewall? || Control network traffic using rules || Store passwords || Compile code || Speed up the internet
""",
"Excel": """
Which function adds a range of numbers? || SUM || ADDALL || TOTALS || PLUS
Which feature summarizes large data sets interactively? || PivotTable || Spell check || Page break || Freeze panes only
Which function looks up a value in the first column of a table and returns a value in the same row? || VLOOKUP || SUMIF || COUNT || ROUND
What does an absolute cell reference like $A$1 do? || Keeps the reference fixed when copied || Deletes cell A1 || Hides cell A1 || Formats cell A1 as currency
Which function counts cells that meet a condition? || COUNTIF || COUNTA only || SUMPRODUCT only || LEN
""",
"Power BI": """
What is a measure in Power BI? || A calculation evaluated based on report context || A data source || A visual theme || A user role
Which language is used to write calculations in Power BI? || DAX || SQL only || Python only || HTML
Which tool is used to clean and transform data before loading? || Power Query || Power Automate || Power Apps || Power Pages
What does a slicer do? || Filters the data shown in visuals || Exports to PDF || Adds a new table || Encrypts the report
Where are reports shared online with colleagues? || Power BI Service || Power BI Mobile only || Windows Registry || Task Manager
""",
"Tableau": """
What is a dashboard in Tableau? || A collection of views shown together || A database server || A scripting language || A user permission
What is the difference between a dimension and a measure? || Dimensions are categories, measures are numeric values || They are identical || Measures are text only || Dimensions are formulas only
What file format packages a workbook with its data? || .twbx || .exe || .tmp || .dll
Which feature lets you drill down using a hierarchy? || Hierarchies || Parameters only || Stories only || Packaged macros
What are filters used for? || Limiting the data displayed || Changing fonts only || Printing reports || Creating users
""",
"Agile": """
Which Agile document captures the Agile values? || Agile Manifesto || ISO 9001 || PMBOK Guide || Waterfall Charter
What is the main advantage of short iterations? || Faster feedback and adaptation || Fewer meetings only || No planning needed || No testing needed
What is a user story? || A short description of a feature from the user's perspective || A bug report || A server log || A contract clause
What is a retrospective? || A meeting to reflect and improve the process || A deployment tool || A code review || A budget approval
Which value does Agile prefer? || Responding to change over following a plan || Comprehensive documentation over working software || Contract negotiation over collaboration || Processes over individuals
""",
"Scrum": """
Who is responsible for maximizing the value of the product and managing the backlog? || Product Owner || Scrum Master || Developer only || Stakeholder
How long is a typical Scrum sprint? || One month or less || One year || Six months || One day only
What is the Daily Scrum? || A short meeting to plan the next 24 hours || A release meeting || A budget review || A customer demo
What is the Product Backlog? || An ordered list of work for the product || A bug database only || A list of team members || A meeting agenda
Who helps the team follow Scrum practices? || Scrum Master || Project sponsor || Line manager only || QA lead only
""",
"Data Structures and Algorithms": """
What is the time complexity of binary search on a sorted array? || O(log n) || O(n) || O(n log n) || O(1)
Which data structure follows Last In, First Out? || Stack || Queue || Array || Heap
Which data structure is best for fast key-based lookup on average? || Hash table || Linked list || Stack || Queue
Which sorting algorithm has an average time of O(n log n)? || Merge sort || Bubble sort || Insertion sort || Selection sort
What is a graph traversal that explores neighbours level by level? || Breadth-first search || Depth-first search || Binary search || Quick select
""",
"OOP": """
What does encapsulation mean? || Bundling data with methods and restricting access || Copying objects || Deleting objects || Writing loops
Which concept lets a class reuse another class's properties? || Inheritance || Compilation || Recursion || Looping
What is polymorphism? || One interface with different behaviours || A single object only || A memory leak || A database join
What is an abstract class? || A class that cannot be instantiated directly || A class with no methods || A deleted class || A global variable
What is an object? || An instance of a class || A programming language || A file extension || A compiler
""",
"Statistics": """
What does the mean represent? || The average of values || The most frequent value || The middle value || The largest value
What does standard deviation measure? || Spread of data around the mean || The number of rows || The data type || The sample name
What is the median? || The middle value of ordered data || The average || The most frequent value || The range
What does a p-value help assess? || Evidence against the null hypothesis || The sample size || The file size || The mean only
What is correlation? || A measure of how two variables move together || A cause-and-effect proof || A sampling method || A data format
""",
"Data Analysis": """
What is the first step after collecting raw data? || Clean and validate it || Publish it || Delete half of it || Encrypt it
What does an outlier refer to? || A value far from the other values || The mean || A missing column || A duplicate table
Which chart is best for showing a trend over time? || Line chart || Pie chart || Scatter map only || Word cloud
What is data normalization in analysis? || Scaling or standardizing values to a common range || Deleting duplicates only || Encrypting columns || Sorting rows
What is exploratory data analysis (EDA)? || Summarizing and visualizing data to find patterns || Deploying a model || Writing documentation || Backing up data
""",
"Spring Boot": """
What does Spring Boot mainly simplify? || Setting up and running Spring applications || Writing CSS || Managing DNS || Compiling C code
Which annotation marks the main application class? || @SpringBootApplication || @Main || @StartApp || @EnableAll
Which annotation creates a REST controller? || @RestController || @Component only || @Entity || @Bean
What feature provides sensible defaults based on dependencies? || Auto-configuration || Reflection API only || Garbage collection || Servlet filters only
Which file commonly holds Spring Boot configuration? || application.properties || pom.xml only || Dockerfile || web.config
""",
"GitHub": """
What is a pull request? || A request to merge changes after review || A request to delete a repo || A server restart || A download button
What does forking a repository do? || Creates your own copy of the repository || Deletes it || Locks it || Compresses it
What is GitHub Actions used for? || Automating workflows such as build and test || Writing documentation only || Hosting databases || Designing logos
Which file describes a project to visitors? || README.md || .gitignore || LICENSE only || package.json
What are issues used for? || Tracking bugs, tasks and ideas || Compiling code || Storing passwords || Hosting images only
""",
"Selenium": """
What is Selenium used for? || Automating web browser testing || Managing databases || Writing documentation || Monitoring servers
Which component controls the browser? || WebDriver || Selenium Grid only || JUnit || Maven
Which locator finds an element by its id? || By.id || By.tagging || By.path only || By.value
What is an explicit wait? || Waiting for a specific condition before continuing || Sleeping for a fixed time always || Restarting the browser || Closing the page
What does Selenium Grid do? || Runs tests in parallel on multiple machines || Records video only || Edits HTML || Scans ports
""",
"Cryptography": """
Which type of encryption uses the same key to encrypt and decrypt? || Symmetric || Asymmetric || Hashing || Steganography
Which is a hashing algorithm? || SHA-256 || AES || RSA || TLS
What is a digital signature used for? || Verifying authenticity and integrity || Compressing files || Speeding up networks || Hiding IP addresses
Which algorithm is asymmetric? || RSA || AES || DES || Blowfish
Why are passwords salted before hashing? || To make identical passwords hash differently || To shorten the hash || To encrypt the database || To allow reversing the hash
""",
"Penetration Testing": """
What is the first phase of a penetration test? || Planning and reconnaissance || Exploitation || Reporting || Cleanup
What must be obtained before testing? || Written authorization || A public announcement || Administrator passwords of all staff || Nothing
Which tool is a common port scanner? || Nmap || Excel || Figma || Jira
What is privilege escalation? || Gaining higher access than initially granted || Deleting logs || Updating software || Resetting a password
What is the main deliverable of a penetration test? || A report with findings and remediation advice || A list of stolen passwords || A new firewall || A backup
""",
"Cloud Computing": """
What does IaaS provide? || Virtualized infrastructure such as servers and storage || Ready-made applications || Only a development framework || Only an operating system licence
What is elasticity in the cloud? || Scaling resources up and down with demand || Fixed capacity || Free storage || Offline mode
Which model gives ready-to-use software over the internet? || SaaS || IaaS || On-premises || Bare metal
What is a region in cloud computing? || A geographic area with data centres || A user group || A billing plan || A programming language
What does the shared responsibility model mean? || Provider and customer each secure different layers || The provider secures everything || The customer secures everything || Security is optional
""",
}


def _parse_hand(skill):
    block = _HAND.get(skill, "")
    questions = []
    for line in block.strip().splitlines():
        parts = [p.strip() for p in line.split(" || ")]
        if len(parts) == 5:
            questions.append({"question": parts[0], "answer": parts[1], "options": parts[1:], "kind": "technical"})
    return questions


def _rng(skill, salt=""):
    return random.Random(zlib.crc32(f"{skill}|{salt}".encode("utf-8")))


def _unique_descriptions():
    """Descriptions shared by aliases (e.g. AWS / Amazon Web Services) are de-duplicated."""
    seen = {}
    for name, (_, desc) in SKILL_INFO.items():
        seen.setdefault(desc, name)
    return seen


_DESC_OWNER = _unique_descriptions()


_RELATED = {
    DEVOPS: {CLOUD, VCS, QA, SEC, SYS}, CLOUD: {DEVOPS, SEC, DB, DATA, SYS}, WEB: {PL, MOB, QA, DB, CS},
    DATA: {DB, AI, ENT}, AI: {DATA, PL}, SEC: {SYS, CLOUD, DEVOPS, BC}, SYS: {SEC, CLOUD, DEVOPS},
    DB: {DATA, CLOUD, ENT}, PL: {WEB, CS, MOB, AI, BC}, QA: {DEVOPS, WEB, MGMT}, MOB: {PL, WEB},
    ENT: {DATA, MGMT, CLOUD}, MGMT: {ENT, QA, DEVOPS}, BC: {PL, SEC}, VCS: {DEVOPS, MGMT}, CS: {PL, WEB, DATA},
}


def _generated_questions(skill):
    category, desc = SKILL_INFO[skill]
    rng = _rng(skill, "gen")
    same_cat = [s for s, (c, d) in SKILL_INFO.items() if c == category and s != skill and d != desc and _DESC_OWNER[d] == s]
    far = lambda c: c != category and c not in _RELATED.get(category, set())
    other_cat = [s for s, (c, d) in SKILL_INFO.items() if far(c) and _DESC_OWNER[d] == s]
    categories = sorted({c for c, _ in SKILL_INFO.values() if far(c)})
    out = []

    def pick(pool, n):
        pool = list(pool)
        rng.shuffle(pool)
        return pool[:n]

    # 1. Which statement describes the skill?
    wrong_pool = same_cat if len(same_cat) >= 3 else same_cat + other_cat
    wrong = pick(wrong_pool, 3)
    out.append({"question": f"Which statement best describes {skill}?", "answer": desc,
                "options": [desc] + [SKILL_INFO[w][1] for w in wrong], "kind": "concept"})

    # 2. Which skill does the description match?
    wrong = pick(same_cat if len(same_cat) >= 3 else same_cat + other_cat, 3)
    out.append({"question": f"Which skill is described as: \"{desc}\"?", "answer": skill,
                "options": [skill] + wrong, "kind": "concept"})

    # 3. Area / category
    out.append({"question": f"{skill} belongs mainly to which area of technology?", "answer": category,
                "options": [category] + pick(categories, 3), "kind": "concept"})

    # 4. Same-area skill
    if same_cat:
        right = pick(same_cat, 1)[0]
        out.append({"question": f"Which of the following is in the same area as {skill} ({category})?", "answer": right,
                    "options": [right] + pick(other_cat, 3), "kind": "concept"})
    else:
        right = pick(other_cat, 1)[0]
        out.append({"question": f"Which of the following skills is NOT part of {category}?", "answer": right,
                    "options": [right] + pick([s for s in other_cat if s != right], 3), "kind": "concept"})

    # 5. Odd one out
    if len(same_cat) >= 3:
        odd = pick(other_cat, 1)[0]
        trio = pick(same_cat, 3)
        out.append({"question": f"Which of these does NOT belong to the {category} area?", "answer": odd,
                    "options": [odd] + trio, "kind": "concept"})
    else:
        wrong = pick(other_cat, 3)
        out.append({"question": f"Which of the following is a typical use of {skill}?", "answer": desc,
                    "options": [desc] + [SKILL_INFO[w][1] for w in wrong], "kind": "concept"})
    return out


_CACHE = {}


def get_questions(skill):
    """Return the full deterministic question list for a skill (with answers)."""
    canon = resolve_skill(skill)
    if not canon:
        return None
    if canon in _CACHE:
        return _CACHE[canon]
    questions = []
    seen = set()
    for item in _parse_hand(canon) + _generated_questions(canon):
        key = item["question"].casefold()
        if key in seen:
            continue
        seen.add(key)
        options = list(dict.fromkeys(item["options"]))  # remove duplicate options
        if item["answer"] not in options or len(options) < 2:
            continue
        _rng(canon, item["question"]).shuffle(options)
        questions.append({"question": item["question"], "options": options, "answer": item["answer"],
                          "kind": item.get("kind", "concept")})
    _CACHE[canon] = questions
    return questions


def skill_overview(skill):
    canon = resolve_skill(skill)
    if not canon:
        return None
    category, desc = SKILL_INFO[canon]
    return {"skill": canon, "category": category, "description": desc}
