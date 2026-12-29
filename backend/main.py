import random
from fastapi import FastAPI, UploadFile, File, Form, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware

from io import BytesIO
from pathlib import Path
import re
import sqlite3
import json
import base64
import hashlib
import secrets
import os
import skill_bank
from datetime import datetime, timedelta, timezone

import pytesseract
from PIL import Image
from pypdf import PdfReader
from docx import Document
from striprtf.striprtf import rtf_to_text
from odf import text as odf_text
from odf import teletype
from odf.opendocument import load as load_odt


# ============================================================
# TESSERACT OCR
# ============================================================

# Only override the default when the usual Windows install exists, so the API
# also starts on machines where Tesseract is on PATH (or not installed at all).
_TESSERACT_WINDOWS = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
if os.path.exists(_TESSERACT_WINDOWS):
    pytesseract.pytesseract.tesseract_cmd = _TESSERACT_WINDOWS


# ============================================================
# FASTAPI APPLICATION
# ============================================================

app = FastAPI(
    title="CareerPilot API",
    version="2.0.0",
    description="AI Career Platform backend"
)


# ============================================================
# CORS
# ============================================================

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:4173",
        "http://127.0.0.1:4173",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============================================================
# CONFIGURATION
# ============================================================

MAX_FILE_SIZE = 100 * 1024 * 1024

SUPPORTED_EXTENSIONS = {
    ".pdf",
    ".docx",
    ".txt",
    ".rtf",
    ".odt",
    ".png",
    ".jpg",
    ".jpeg",
    ".webp",
    ".tif",
    ".tiff",
    ".bmp",
}


# ============================================================
# SKILL DATABASE
# ============================================================

SKILL_KEYWORDS = [
    # Programming
    "Python",
    "Java",
    "JavaScript",
    "TypeScript",
    "C++",
    "C#",
    "Go",
    "Rust",

    # Web
    "HTML",
    "HTML5",
    "CSS",
    "CSS3",
    "React",

    # Backend
    "FastAPI",
    "Flask",
    "Django",
    "REST API",

    # Database
    "SQL",
    "MySQL",
    "PostgreSQL",
    "Oracle",
    "MongoDB",

    # AI / ML / Data
    "Artificial Intelligence",
    "Machine Learning",
    "Deep Learning",
    "Data Analysis",
    "Pandas",
    "NumPy",
    "TensorFlow",
    "PyTorch",
    "Scikit-learn",

    # Cloud
    "AWS",
    "Azure",
    "Google Cloud",

    # DevOps
    "Docker",
    "Kubernetes",
    "Jenkins",
    "Terraform",
    "Ansible",
    "Helm",
    "ArgoCD",
    "CI/CD",
    "DevOps",

    # Systems / Version Control
    "Linux",
    "Git",
    "GitHub",

    # Security / Networking
    "Cybersecurity",
    "Networking",

    # Analytics
    "Excel",
    "Power BI",
    "Tableau",

    # Methodologies
    "Agile",
    "Scrum",
]


# Expand resume skill detection from the maintained dataset.
DATASET_DIR = Path(__file__).resolve().parent / "datasets"
try:
    _skill_dataset = json.loads((DATASET_DIR / "technical_skills.json").read_text(encoding="utf-8"))
    SKILL_KEYWORDS.extend(skill for skill in _skill_dataset.get("skills", []) if skill not in SKILL_KEYWORDS)
except (OSError, json.JSONDecodeError):
    _skill_dataset = {"skills": SKILL_KEYWORDS, "aliases": {}}

# ============================================================
# CAREER ROLES
# ============================================================

CAREER_ROLES = {
    "DevOps Engineer": [
        "AWS",
        "Docker",
        "Kubernetes",
        "Jenkins",
        "Terraform",
        "Ansible",
        "Linux",
        "Git",
        "GitHub",
        "CI/CD",
    ],

    "Cloud Engineer": [
        "AWS",
        "Azure",
        "Google Cloud",
        "Linux",
        "Docker",
        "Kubernetes",
        "Terraform",
        "Networking",
        "Git",
    ],

    "Python Developer": [
        "Python",
        "FastAPI",
        "Flask",
        "Django",
        "SQL",
        "REST API",
        "Git",
        "GitHub",
    ],

    "Data Analyst": [
        "Python",
        "SQL",
        "Pandas",
        "NumPy",
        "Data Analysis",
        "Excel",
        "Power BI",
        "Tableau",
    ],

    "Machine Learning Engineer": [
        "Python",
        "Machine Learning",
        "Deep Learning",
        "Artificial Intelligence",
        "Pandas",
        "NumPy",
        "TensorFlow",
        "PyTorch",
        "Scikit-learn",
    ],

    "Cybersecurity Engineer": [
        "Cybersecurity",
        "Networking",
        "Linux",
        "Python",
        "Git",
    ],
}


# Make the expanded role taxonomy available to skill-gap and roadmap endpoints.
try:
    _career_role_records = json.loads((DATASET_DIR / "job_roles.json").read_text(encoding="utf-8"))
    for _role_record in _career_role_records:
        _title = str(_role_record.get("title", "")).strip()
        if _title:
            CAREER_ROLES.setdefault(_title, _role_record.get("skills", []))
except (OSError, json.JSONDecodeError):
    pass

# ============================================================
# SKILL ASSESSMENT QUESTION BANK
# ============================================================

SKILL_ASSESSMENTS = {

    "Python": [
        {
            "question": "Which keyword is used to define a function in Python?",
            "options": [
                "function",
                "def",
                "fun",
                "define",
            ],
            "answer": "def",
        },
        {
            "question": "Which data type is mutable in Python?",
            "options": [
                "Tuple",
                "String",
                "List",
                "Integer",
            ],
            "answer": "List",
        },
        {
            "question": "Which symbol is used for comments in Python?",
            "options": [
                "//",
                "#",
                "/*",
                "--",
            ],
            "answer": "#",
        },
        {
            "question": "What does len() return?",
            "options": [
                "The data type",
                "The length of an object",
                "The memory address",
                "The last element",
            ],
            "answer": "The length of an object",
        },
        {
            "question": "Which keyword is used to handle exceptions?",
            "options": [
                "catch",
                "error",
                "try",
                "throw",
            ],
            "answer": "try",
        },
    ],

    "SQL": [
        {
            "question": "Which SQL command is used to retrieve data?",
            "options": [
                "GET",
                "SELECT",
                "FETCH",
                "READ",
            ],
            "answer": "SELECT",
        },
        {
            "question": "Which clause filters rows?",
            "options": [
                "ORDER BY",
                "GROUP BY",
                "WHERE",
                "FILTER",
            ],
            "answer": "WHERE",
        },
        {
            "question": "Which command adds a new row?",
            "options": [
                "ADD",
                "INSERT",
                "CREATE",
                "APPEND",
            ],
            "answer": "INSERT",
        },
        {
            "question": "Which keyword removes duplicate results?",
            "options": [
                "UNIQUE",
                "DISTINCT",
                "REMOVE",
                "SINGLE",
            ],
            "answer": "DISTINCT",
        },
        {
            "question": "Which clause sorts query results?",
            "options": [
                "SORT BY",
                "ORDER BY",
                "GROUP BY",
                "ARRANGE",
            ],
            "answer": "ORDER BY",
        },
    ],

    "AWS": [
        {
            "question": "Which AWS service provides virtual servers?",
            "options": [
                "S3",
                "EC2",
                "RDS",
                "IAM",
            ],
            "answer": "EC2",
        },
        {
            "question": "Which AWS service is object storage?",
            "options": [
                "EC2",
                "S3",
                "Lambda",
                "VPC",
            ],
            "answer": "S3",
        },
        {
            "question": "Which AWS service provides managed relational databases?",
            "options": [
                "RDS",
                "S3",
                "EC2",
                "CloudFront",
            ],
            "answer": "RDS",
        },
        {
            "question": "Which AWS service is used for serverless functions?",
            "options": [
                "Lambda",
                "EC2",
                "EBS",
                "Route 53",
            ],
            "answer": "Lambda",
        },
        {
            "question": "Which AWS service manages users and permissions?",
            "options": [
                "IAM",
                "S3",
                "VPC",
                "SNS",
            ],
            "answer": "IAM",
        },
    ],

    "Docker": [
        {
            "question": "What is Docker primarily used for?",
            "options": [
                "Database management",
                "Containerization",
                "Email delivery",
                "DNS management",
            ],
            "answer": "Containerization",
        },
        {
            "question": "Which file commonly defines Docker image instructions?",
            "options": [
                "docker.json",
                "Dockerfile",
                "docker.yaml",
                "container.txt",
            ],
            "answer": "Dockerfile",
        },
        {
            "question": "Which command lists running containers?",
            "options": [
                "docker list",
                "docker ps",
                "docker containers",
                "docker running",
            ],
            "answer": "docker ps",
        },
        {
            "question": "Which command builds a Docker image?",
            "options": [
                "docker make",
                "docker create",
                "docker build",
                "docker image-build",
            ],
            "answer": "docker build",
        },
        {
            "question": "What is a Docker image?",
            "options": [
                "A running process",
                "A template used to create containers",
                "A physical server",
                "A network",
            ],
            "answer": "A template used to create containers",
        },
    ],

    "Git": [
        {
            "question": "Which command initializes a Git repository?",
            "options": [
                "git start",
                "git init",
                "git create",
                "git repository",
            ],
            "answer": "git init",
        },
        {
            "question": "Which command downloads a repository?",
            "options": [
                "git download",
                "git clone",
                "git pull-new",
                "git copy",
            ],
            "answer": "git clone",
        },
        {
            "question": "Which command records changes?",
            "options": [
                "git save",
                "git commit",
                "git record",
                "git store",
            ],
            "answer": "git commit",
        },
        {
            "question": "Which command uploads local commits to a remote repository?",
            "options": [
                "git upload",
                "git push",
                "git send",
                "git publish",
            ],
            "answer": "git push",
        },
        {
            "question": "Which command shows repository status?",
            "options": [
                "git check",
                "git status",
                "git state",
                "git info",
            ],
            "answer": "git status",
        },
    ],

    "Linux": [
        {
            "question": "Which command lists files in Linux?",
            "options": [
                "dir",
                "ls",
                "show",
                "list",
            ],
            "answer": "ls",
        },
        {
            "question": "Which command displays the current directory?",
            "options": [
                "where",
                "pwd",
                "cd",
                "location",
            ],
            "answer": "pwd",
        },
        {
            "question": "Which command changes directories?",
            "options": [
                "move",
                "cd",
                "change",
                "dir",
            ],
            "answer": "cd",
        },
        {
            "question": "Which command creates a directory?",
            "options": [
                "mkdir",
                "newdir",
                "makedir",
                "dircreate",
            ],
            "answer": "mkdir",
        },
        {
            "question": "Which command displays running processes?",
            "options": [
                "ps",
                "process",
                "run",
                "jobs",
            ],
            "answer": "ps",
        },
    ],
}


# Additional curated assessment banks. Skills without a question bank remain
# visible in resume analysis but are marked as not yet assessable in the UI.
SKILL_ASSESSMENTS.update({
    "C": [
        {"question":"Which header declares printf()?", "options":["stdio.h","stdlib.h","string.h","math.h"], "answer":"stdio.h"},
        {"question":"Which operator obtains the address of a variable?", "options":["*","&","%","->"], "answer":"&"},
        {"question":"Which loop checks its condition before each iteration?", "options":["do-while","while","Both always run once","Neither"], "answer":"while"},
    ],
    "C++": [
        {"question":"Which feature lets a class have multiple functions with the same name but different parameters?", "options":["Overloading","Overriding only","Casting","Linking"], "answer":"Overloading"},
        {"question":"Which keyword creates an object dynamically in C++?", "options":["alloc","new","create","malloc only"], "answer":"new"},
        {"question":"Which C++ feature supports runtime polymorphism?", "options":["virtual functions","macros","typedef","namespaces"], "answer":"virtual functions"},
    ],
    "C#": [
        {"question":"Which runtime executes .NET managed code?", "options":["CLR","JVM","V8","CPython"], "answer":"CLR"},
        {"question":"Which keyword declares a class in C#?", "options":["class","structural","object","define"], "answer":"class"},
        {"question":"Which type represents true or false?", "options":["bool","bit","binary","flag"], "answer":"bool"},
    ],
    "Java": [
        {"question":"Which method is the usual Java application entry point?", "options":["start()","main()","runApp()","init()"], "answer":"main()"},
        {"question":"Which keyword is used to inherit a class?", "options":["implements","extends","inherits","superclass"], "answer":"extends"},
        {"question":"Which collection does not allow duplicate elements?", "options":["List","Set","ArrayList","Queue"], "answer":"Set"},
    ],
    "JavaScript": [
        {"question":"Which keyword declares a block-scoped variable that can be reassigned?", "options":["let","const","static","define"], "answer":"let"},
        {"question":"Which method converts JSON text into a JavaScript value?", "options":["JSON.parse()","JSON.read()","JSON.convert()","parse.JSON()"], "answer":"JSON.parse()"},
        {"question":"What does === compare?", "options":["Value only","Value and type without coercion","Only types","Object keys"], "answer":"Value and type without coercion"},
    ],
    "HTML": [
        {"question":"Which element creates a hyperlink?", "options":["<link>","<a>","<href>","<url>"], "answer":"<a>"},
        {"question":"Which attribute provides alternative text for an image?", "options":["title","alt","src","label"], "answer":"alt"},
        {"question":"Which element is used for the main page heading?", "options":["<head>","<h1>","<header1>","<title>"], "answer":"<h1>"},
    ],
    "CSS": [
        {"question":"Which selector targets an element with id=main?", "options":[".main","#main","main*","@main"], "answer":"#main"},
        {"question":"Which property controls text color?", "options":["font-style","color","background","text-decoration"], "answer":"color"},
        {"question":"Which layout system is designed for one-dimensional rows or columns?", "options":["Flexbox","Float only","Table markup","Position absolute"], "answer":"Flexbox"},
    ],
    "React": [
        {"question":"Which hook stores component state?", "options":["useState","useRoute","useClass","useMarkup"], "answer":"useState"},
        {"question":"What is used to render a list with stable identity?", "options":["key prop","id attribute only","index is always required","ref prop"], "answer":"key prop"},
        {"question":"What syntax is commonly used to describe React UI?", "options":["JSX","SQL","XML Schema","Bash"], "answer":"JSX"},
    ],
    "Networking": [
        {"question":"Which protocol translates domain names to IP addresses?", "options":["DNS","DHCP","FTP","SMTP"], "answer":"DNS"},
        {"question":"Which protocol is connection-oriented at the transport layer?", "options":["UDP","TCP","ICMP","ARP"], "answer":"TCP"},
        {"question":"Which device commonly forwards traffic between IP networks?", "options":["Router","Hub","Repeater","Patch panel"], "answer":"Router"},
    ],
    "Cybersecurity": [
        {"question":"What is the principle of least privilege?", "options":["Give users all access","Give only the access needed","Disable all logging","Share administrator accounts"], "answer":"Give only the access needed"},
        {"question":"What does MFA add to authentication?", "options":["Multiple independent verification factors","Multiple usernames","A longer URL","A public password"], "answer":"Multiple independent verification factors"},
        {"question":"What is the primary purpose of a SIEM?", "options":["Centralize and correlate security logs","Compile source code","Manage payroll","Compress backups"], "answer":"Centralize and correlate security logs"},
    ],
    "Excel": [
        {"question":"Which function adds values in a range?", "options":["SUM","COUNTIF only","JOIN","LOOKUP"], "answer":"SUM"},
        {"question":"Which reference stays fixed when copied?", "options":["A1","$A$1","A$","1A"], "answer":"$A$1"},
        {"question":"Which function can look up a value in a table by matching a key?", "options":["XLOOKUP","NOW","ROUND","LEN"], "answer":"XLOOKUP"},
    ],
    "Power BI": [
        {"question":"What language is primarily used for Power BI measures?", "options":["DAX","Java","Bash","CSS"], "answer":"DAX"},
        {"question":"Which Power BI tool transforms data before loading?", "options":["Power Query","PowerPoint","Task Manager","Git"], "answer":"Power Query"},
        {"question":"What is a measure typically used for?", "options":["Dynamic calculations in reports","Changing file extensions","Managing source control","Creating HTML tags"], "answer":"Dynamic calculations in reports"},
    ],
    "Tableau": [
        {"question":"In Tableau, what is a worksheet mainly used to create?", "options":["A visualization","A database server","A source-control branch","A network route"], "answer":"A visualization"},
        {"question":"What is a dashboard?", "options":["A view combining multiple visualizations","A single SQL keyword","A data type","A file compressor"], "answer":"A view combining multiple visualizations"},
        {"question":"Which shelf commonly controls horizontal positioning of fields?", "options":["Columns","Pages only","Marks only","Filters only"], "answer":"Columns"},
    ],
    "Azure": [
        {"question":"Which Azure service provides virtual machines?", "options":["Azure Virtual Machines","Azure Boards","Azure DevOps Wiki","Microsoft Forms"], "answer":"Azure Virtual Machines"},
        {"question":"Which service manages identities and access in Azure?", "options":["Microsoft Entra ID","Azure Files only","Azure CDN","Azure Monitor only"], "answer":"Microsoft Entra ID"},
        {"question":"Which Azure service is commonly used for object storage?", "options":["Blob Storage","Azure DNS only","Azure Boards","Azure Queue only"], "answer":"Blob Storage"},
    ],
    "Git": [
        {"question":"Which command creates a new branch?", "options":["git branch branch-name","git clone branch-name","git add branch-name","git init branch-name"], "answer":"git branch branch-name"},
        {"question":"Which command records staged changes in repository history?", "options":["git commit","git status","git fetch","git diff"], "answer":"git commit"},
        {"question":"Which command downloads remote changes without merging them?", "options":["git fetch","git push","git init","git reset"], "answer":"git fetch"},
    ],
    "Docker": [
        {"question":"What is a Docker image?", "options":["A template used to create containers","A running process only","A Kubernetes node","A network cable"], "answer":"A template used to create containers"},
        {"question":"Which file commonly defines image build instructions?", "options":["Dockerfile","package-lock.json","hosts.txt","Makefile only"], "answer":"Dockerfile"},
        {"question":"Which command lists running containers?", "options":["docker ps","docker images only","docker build","docker login"], "answer":"docker ps"},
    ],
    "Kubernetes": [
        {"question":"What is the smallest deployable Kubernetes unit?", "options":["Pod","ClusterRole","Namespace","Node pool"], "answer":"Pod"},
        {"question":"Which Kubernetes object maintains a desired number of pod replicas?", "options":["Deployment","Secret","ConfigMap","Ingress"], "answer":"Deployment"},
        {"question":"Which command-line tool is used to interact with Kubernetes?", "options":["kubectl","kubeedit","docker-compose","helmfile only"], "answer":"kubectl"},
    ],
    "AWS": [
        {"question":"Which AWS service provides object storage?", "options":["Amazon S3","Amazon EC2","Amazon VPC","Amazon Route 53"], "answer":"Amazon S3"},
        {"question":"Which AWS service provides resizable virtual servers?", "options":["Amazon EC2","Amazon S3","Amazon SNS","AWS IAM"], "answer":"Amazon EC2"},
        {"question":"Which AWS service manages users, roles and permissions?", "options":["AWS IAM","Amazon CloudFront","Amazon EBS","AWS Budgets"], "answer":"AWS IAM"},
    ],
    "C++": [
        {"question":"Which feature lets a class have multiple functions with the same name but different parameters?", "options":["Overloading","Overriding only","Casting","Linking"], "answer":"Overloading"},
        {"question":"Which keyword creates an object dynamically in C++?", "options":["alloc","new","create","malloc only"], "answer":"new"},
        {"question":"Which C++ feature supports runtime polymorphism?", "options":["virtual functions","macros","typedef","namespaces"], "answer":"virtual functions"},
    ],
})


# ============================================================
# TEXT EXTRACTION
# ============================================================

def extract_pdf_text(file_bytes: bytes) -> str:

    try:
        reader = PdfReader(BytesIO(file_bytes))

        pages = []

        for page in reader.pages:
            text = page.extract_text()

            if text:
                pages.append(text)

        return "\n".join(pages).strip()

    except Exception as exc:
        raise ValueError(
            f"Unable to read PDF file: {exc}"
        )


def extract_docx_text(file_bytes: bytes) -> str:

    try:
        document = Document(BytesIO(file_bytes))

        paragraphs = []

        for paragraph in document.paragraphs:

            if paragraph.text.strip():
                paragraphs.append(
                    paragraph.text
                )

        return "\n".join(paragraphs).strip()

    except Exception as exc:
        raise ValueError(
            f"Unable to read DOCX file: {exc}"
        )


def extract_txt_text(file_bytes: bytes) -> str:

    encodings = [
        "utf-8",
        "utf-8-sig",
        "cp1252",
        "latin-1",
    ]

    for encoding in encodings:

        try:
            return file_bytes.decode(
                encoding
            ).strip()

        except UnicodeDecodeError:
            continue

    return file_bytes.decode(
        "utf-8",
        errors="replace",
    ).strip()


def extract_rtf_text(file_bytes: bytes) -> str:

    try:
        content = file_bytes.decode(
            "utf-8",
            errors="ignore",
        )

        return rtf_to_text(
            content
        ).strip()

    except Exception as exc:
        raise ValueError(
            f"Unable to read RTF file: {exc}"
        )


def extract_odt_text(file_bytes: bytes) -> str:

    temp_path = Path(
        "temp_careerpilot_resume.odt"
    )

    try:
        temp_path.write_bytes(
            file_bytes
        )

        document = load_odt(
            str(temp_path)
        )

        paragraphs = []

        for paragraph in document.getElementsByType(
            odf_text.P
        ):

            text = teletype.extractText(
                paragraph
            )

            if text.strip():
                paragraphs.append(text)

        return "\n".join(
            paragraphs
        ).strip()

    except Exception as exc:
        raise ValueError(
            f"Unable to read ODT file: {exc}"
        )

    finally:

        if temp_path.exists():

            try:
                temp_path.unlink()

            except Exception:
                pass


def extract_image_text(file_bytes: bytes) -> str:

    try:

        image = Image.open(
            BytesIO(file_bytes)
        )

        if image.mode != "RGB":
            image = image.convert(
                "RGB"
            )

        text = pytesseract.image_to_string(
            image
        )

        return text.strip()

    except Exception as exc:

        raise ValueError(
            f"OCR failed: {exc}"
        )


def extract_text(
    filename: str,
    file_bytes: bytes,
) -> str:

    extension = Path(
        filename
    ).suffix.lower()

    if extension == ".pdf":
        return extract_pdf_text(
            file_bytes
        )

    if extension == ".docx":
        return extract_docx_text(
            file_bytes
        )

    if extension == ".txt":
        return extract_txt_text(
            file_bytes
        )

    if extension == ".rtf":
        return extract_rtf_text(
            file_bytes
        )

    if extension == ".odt":
        return extract_odt_text(
            file_bytes
        )

    if extension in {
        ".png",
        ".jpg",
        ".jpeg",
        ".webp",
        ".tif",
        ".tiff",
        ".bmp",
    }:
        return extract_image_text(
            file_bytes
        )

    raise ValueError(
        f"Unsupported file type: {extension}"
    )


# ============================================================
# SKILL EXTRACTION
# ============================================================

# Skills whose names are also ordinary English words or single letters. They are only
# detected when written the way a skill is normally written (e.g. "Go", "R", "Excel")
# or in ALL CAPS, so that "go ahead", "R&D" or "excel at" do not create fake skills.
CASE_SENSITIVE_SKILLS = {
    "Go", "R", "C", "SOC", "PAM", "IAM", "DAX", "S3", "EC2", "Unity", "Swift", "Lambda",
    "Dart", "Ruby", "Perl", "Rust", "Scala", "Oracle", "Looker", "Excel", "Helm", "Communication",
    "Compliance", "Algorithms", "Android", "Firmware", "Robotics", "Blockchain",
}


# Words that, when they follow, show the capitalised word is ordinary English ("Excel in teamwork").
AMBIGUOUS_FOLLOWERS = {
    "Excel": r"(?!\s+(?:in|at|as|with|and|your)\b)",
    "Go": r"(?!\s+(?:to|ahead|live|through|beyond|above|back|forward|for|on)\b)",
    "Unity": r"(?!\s+(?:of|in|and)\b)",
    "Swift": r"(?!\s+(?:and|response|delivery|action)\b)",
    "Communication": r"",
}


def extract_skills(text: str) -> list[str]:

    if not text:
        return []

    detected = []
    search_text = text
    aliases = dict(_skill_dataset.get("aliases", {}))
    aliases.setdefault("Golang", "Go")
    for alias, canonical in aliases.items():
        alias_pattern = r"(?<![A-Za-z0-9])" + re.escape(alias) + r"(?![A-Za-z0-9])"
        search_text = re.sub(alias_pattern, canonical, search_text, flags=re.IGNORECASE)

    for skill in SKILL_KEYWORDS:

        if skill == "C":
            # Avoid incorrectly detecting C inside C++ or C#.
            pattern = r"(?<![A-Za-z0-9+#&/.])C(?![A-Za-z0-9+#&])"
            flags = 0
        elif skill == "R":
            pattern = r"(?<![A-Za-z0-9+#&/.])R(?![A-Za-z0-9+#&])"
            flags = 0
        elif skill == "C++":
            pattern = r"(?<![A-Za-z0-9])C\+\+(?![A-Za-z0-9])"
            flags = re.IGNORECASE
        elif skill == "C#":
            pattern = r"(?<![A-Za-z0-9])C#(?![A-Za-z0-9])"
            flags = re.IGNORECASE
        elif skill in CASE_SENSITIVE_SKILLS:
            pattern = (
                r"(?<![A-Za-z0-9])(?:" + re.escape(skill) + "|" + re.escape(skill.upper()) + r")(?![A-Za-z0-9])"
                + AMBIGUOUS_FOLLOWERS.get(skill, "")
            )
            flags = 0
        else:
            pattern = (
                r"(?<![A-Za-z0-9])"
                + re.escape(skill)
                + r"(?![A-Za-z0-9])"
            )
            flags = re.IGNORECASE

        if re.search(pattern, search_text, flags):
            detected.append(skill)

    # Keep each concept once (e.g. NLP and Natural Language Processing).
    unique, seen = [], set()
    for skill in detected:
        canonical = skill_bank.resolve_skill(skill) or skill
        key = skill_bank.SKILL_INFO.get(canonical, ("", skill))[1] if canonical in skill_bank.SKILL_INFO and skill in _DUPLICATE_NAMES else canonical.casefold()
        if key in seen:
            continue
        seen.add(key)
        unique.append(skill)
    return unique


# Alias pairs that describe the same skill; only the first name found is shown.
_DUPLICATE_NAMES = {"NLP", "Natural Language Processing", "AWS", "Amazon Web Services", "Azure", "Microsoft Azure",
                    "Google Cloud", "GCP", "SRE", "Site Reliability Engineering", "Pen Testing", "Penetration Testing",
                    "AppSec", "Application Security", "DFIR", "DLP", "Data Loss Prevention", "CSPM",
                    "Cloud Security Posture Management"}


# ============================================================
# RESUME PROFILE CLASSIFICATION
# Works for freshers and experienced candidates.
# This does not require previous work experience.
# ============================================================

def analyze_candidate_profile(text: str) -> dict:

    normalized = re.sub(r"\s+", " ", text or "").strip()
    lower = normalized.lower()

    # Look for explicit experience information first.
    year_matches = re.findall(
        r"(?:\b|~)(\d+(?:\.\d+)?)\s*\+?\s*(?:years?|yrs?)\b",
        lower,
    )
    experience_years = 0.0
    if year_matches:
        experience_years = max(float(value) for value in year_matches)

    experience_terms = [
        "work experience",
        "professional experience",
        "employment history",
        "work history",
        "full-time",
        "full time",
        "software engineer",
        "developer",
        "analyst",
        "engineer",
    ]
    fresher_terms = [
        "fresher",
        "fresh graduate",
        "recent graduate",
        "recently graduated",
        "entry level",
        "entry-level",
        "student",
        "undergraduate",
        "final year",
        "final-year",
        "graduate trainee",
    ]

    explicit_fresher = any(term in lower for term in fresher_terms)
    has_experience_section = any(term in lower for term in experience_terms)

    if explicit_fresher and experience_years == 0:
        candidate_type = "Fresher"
    elif experience_years > 0 or has_experience_section:
        candidate_type = "Experienced"
    else:
        candidate_type = "Entry-level"

    education_keywords = [
        "b.tech", "b.e", "b.sc", "bca", "mca", "m.tech",
        "m.sc", "mba", "bachelor", "master", "degree",
        "computer science", "information technology",
    ]
    education_found = [
        term for term in education_keywords if term in lower
    ]

    project_keywords = [
        "project", "projects", "capstone", "academic project",
    ]
    internship_keywords = [
        "internship", "intern", "trainee",
    ]
    certification_keywords = [
        "certification", "certified", "certificate",
    ]

    return {
        "candidate_type": candidate_type,
        "experience_years": experience_years,
        "years_of_experience": experience_years,
        "education_indicators": education_found[:8],
        "has_education": bool(education_found),
        "has_projects": any(term in lower for term in project_keywords),
        "has_internship": any(term in lower for term in internship_keywords),
        "has_certifications": any(term in lower for term in certification_keywords),
    }


# ============================================================
# RESUME REVIEW (score, strengths, missing sections / keywords)
# ============================================================

ACTION_VERBS = (
    "built", "developed", "designed", "implemented", "led", "created", "automated", "deployed",
    "optimized", "optimised", "improved", "analyzed", "analysed", "integrated", "managed", "configured",
    "engineered", "migrated", "reduced", "increased", "launched", "tested", "secured",
)


def review_resume(text: str, skills: list[str], profile: dict) -> dict:
    lower = (text or "").lower()
    has = lambda *terms: any(term in lower for term in terms)

    checks = [
        ("Contact details", 10, bool(re.search(r"[\w.+-]+@[\w-]+\.[\w.]+", text or "")) or bool(re.search(r"\+?\d[\d\s-]{8,}", text or ""))),
        ("Career summary / objective", 10, has("summary", "objective", "profile", "about me")),
        ("Education", 15, bool(profile.get("has_education")) or has("education", "university", "college")),
        ("Projects", 15, has("project")),
        ("Experience or internship", 15, has("experience", "internship", "intern ", "trainee", "employment")),
        ("Certifications", 5, has("certification", "certified", "certificate", "course")),
        ("Professional links (GitHub / LinkedIn)", 5, has("github.com", "linkedin.com", "portfolio")),
        ("Measurable achievements", 5, bool(re.search(r"\d+\s*%|\b\d{2,}\b\s*(users|customers|records|requests|projects|tests)", lower))),
    ]
    skill_points = round(min(len(skills), 10) / 10 * 20)
    score = skill_points + sum(weight for _, weight, ok in checks if ok)
    score = max(0, min(100, score))
    if len(skills) == 0:
        score = min(score, 40)

    present = [name for name, _, ok in checks if ok]
    missing_sections = [name for name, _, ok in checks if not ok]
    if len(skills) < 8:
        missing_sections.append("Technical skills section with at least 8 relevant skills")

    strengths = []
    if len(skills) >= 8:
        strengths.append(f"{len(skills)} technical skills detected, which gives a strong keyword base.")
    elif skills:
        strengths.append(f"{len(skills)} technical skills detected.")
    if profile.get("has_projects"):
        strengths.append("Includes project work that shows practical experience.")
    if profile.get("has_internship") or profile.get("years_of_experience"):
        strengths.append("Shows internship or work experience.")
    if profile.get("has_certifications"):
        strengths.append("Lists certifications or courses.")
    if "Measurable achievements" in present:
        strengths.append("Uses numbers to show impact.")
    if not strengths:
        strengths.append("Resume text was read successfully; add more detail to create strengths.")

    highlights = []
    for raw in re.split(r"[\n\r]+|(?<=[.!?])\s+", text or ""):
        line = re.sub(r"\s+", " ", raw).strip(" -•*\t")
        if 25 <= len(line) <= 220 and (line.lower().startswith(ACTION_VERBS) or re.search(r"\d+\s*%|\b\d+\+?\s*(years?|months?)", line.lower())):
            highlights.append(line)
        if len(highlights) == 5:
            break

    grade = "Strong" if score >= 80 else "Good" if score >= 60 else "Needs work"
    return {
        "score": score,
        "grade": grade,
        "sections_present": present,
        "missing_sections": missing_sections,
        "strengths": strengths,
        "experience_highlights": highlights,
    }


def missing_keywords_for(skills: list[str], limit: int = 8) -> list[str]:
    """Skills required by the candidate's best-fit roles that the resume does not mention."""
    recommendations = calculate_career_recommendations_from_skills(skills, [])[:3]
    keywords = []
    for item in recommendations:
        for skill in item["missing_skills"]:
            if skill not in keywords:
                keywords.append(skill)
    return keywords[:limit]


# ============================================================
# CAREER RECOMMENDATIONS
# ============================================================

def normalize_skill_name(skill: str) -> str:
    return str(skill or "").strip().lower()


def calculate_career_recommendations_from_skills(resume_skills, assessment_results=None) -> list[dict]:
    have = {normalize_skill_name(skill) for skill in resume_skills}
    assessment_map = {}
    for result in assessment_results or []:
        if isinstance(result, dict) and result.get("skill"):
            try:
                assessment_map[normalize_skill_name(result["skill"])] = float(result.get("score", 0))
            except (TypeError, ValueError):
                pass

    catalogue = _load_dataset("job_roles.json", [])
    if not isinstance(catalogue, list) or not catalogue:
        catalogue = [{"title": name, "category": "Technology", "skills": skills} for name, skills in CAREER_ROLES.items()]

    ranked = []
    for role in catalogue:
        required_skills = role.get("skills") or []
        if not required_skills:
            continue
        matched_skills = [skill for skill in required_skills if skill_bank.skill_satisfied(skill, have)]
        missing_skills = [skill for skill in required_skills if skill not in matched_skills]
        tested = [assessment_map[normalize_skill_name(skill)] for skill in required_skills if normalize_skill_name(skill) in assessment_map]
        resume_fit = len(matched_skills) / len(required_skills) * 100
        assessment_fit = (sum(tested) / len(tested)) if tested else None
        match_percentage = round(resume_fit * 0.7 + assessment_fit * 0.3) if tested else round(resume_fit)
        improve = [skill for skill in required_skills if normalize_skill_name(skill) in assessment_map and assessment_map[normalize_skill_name(skill)] < 60]
        if matched_skills:
            reason = f"Your resume shows {', '.join(matched_skills[:4])}" + (f" ({len(matched_skills)} of {len(required_skills)} required skills)." if len(matched_skills) > 4 else ".")
        else:
            reason = "No required skills were found on your resume yet."
        if missing_skills:
            reason += f" To strengthen this fit, add {', '.join(missing_skills[:3])}."
        if tested:
            reason += f" Your skill tests for this role average {round(assessment_fit)}%."
        ranked.append({
            "role": role["title"], "category": role.get("category", ""),
            "match_percentage": match_percentage,
            "resume_match_percentage": round(resume_fit),
            "assessment_match_percentage": round(assessment_fit) if tested else None,
            "matched_skills": matched_skills, "missing_skills": missing_skills,
            "skills_to_improve": improve,
            "skill_gap_count": len(missing_skills), "total_required_skills": len(required_skills),
            "reason": reason,
        })
    ranked.sort(key=lambda item: (-item["match_percentage"], -len(item["matched_skills"]), item["role"]))

    # Keep the top list varied: at most two roles per category before filling the rest.
    selected, per_category = [], {}
    for item in ranked:
        if per_category.get(item["category"], 0) < 2:
            selected.append(item)
            per_category[item["category"]] = per_category.get(item["category"], 0) + 1
        if len(selected) == 8:
            break
    return selected


def calculate_career_recommendations(resume_text: str, assessment_results=None) -> list[dict]:
    return calculate_career_recommendations_from_skills(extract_skills(resume_text), assessment_results)

def calculate_domain_matches(resume_skills, assessment_results=None) -> list[dict]:
    """Match the resume against whole career domains (not individual job roles)."""
    have = {normalize_skill_name(s) for s in resume_skills}
    scores = {normalize_skill_name(r["skill"]): float(r.get("score", 0))
              for r in assessment_results or [] if isinstance(r, dict) and r.get("skill")}
    domains = {}
    for role in _load_dataset("job_roles.json", []):
        counts = domains.setdefault(role.get("category", "Technology"), {})
        for skill in role.get("skills") or []:
            counts[skill] = counts.get(skill, 0) + 1
    result = []
    for name, counts in domains.items():
        core = sorted(counts, key=lambda s: (-counts[s], s))[:10]
        if not core:
            continue
        matched = [s for s in core if skill_bank.skill_satisfied(s, have)]
        tested = [scores[normalize_skill_name(s)] for s in core if normalize_skill_name(s) in scores]
        fit = len(matched) / len(core) * 100
        total = fit * 0.7 + sum(tested) / len(tested) * 0.3 if tested else fit
        result.append({"role": name, "match_percentage": round(total), "matched_skills": matched})
    return sorted(result, key=lambda d: (-d["match_percentage"], d["role"]))


@app.post("/resume-assessment")
def resume_assessment(request: dict):
    """A fresh mixed test from the resume skills; unseen questions come first."""
    seen = set(request.get("seen") or [])
    pools = []
    for skill in dict.fromkeys(request.get("skills") or []):
        name, bank = get_skill_question_bank(skill)
        if not name or any(p[0] == name for p in pools):
            continue
        items = [(f"{name}::{i}", q) for i, q in enumerate(bank)]
        random.shuffle(items)
        items.sort(key=lambda x: x[0] in seen)
        pools.append((name, items))
    random.shuffle(pools)
    limit = min(20, max(10, 2 * len(pools)))
    questions = []
    for round_index in range(limit):
        for name, items in pools:
            if len(questions) < limit and round_index < len(items):
                key, q = items[round_index]
                questions.append({"id": key, "source_skill": name, "question": q["question"], "options": q["options"]})
    return {"questions": questions}


@app.post("/resume-assessment/submit")
def submit_resume_assessment(request: dict):
    stats, feedback, correct = {}, [], 0
    for key, answer in (request.get("answers") or {}).items():
        skill, _, index = key.rpartition("::")
        name, bank = get_skill_question_bank(skill)
        if not name or not index.isdigit() or int(index) >= len(bank):
            raise HTTPException(status_code=400, detail="Unknown question. Load a new test.")
        q = bank[int(index)]
        ok = answer == q["answer"]
        correct += ok
        bucket = stats.setdefault(name, {"skill": name, "correct": 0, "total": 0})
        bucket["correct"] += ok
        bucket["total"] += 1
        feedback.append({"question_id": key, "question": q["question"], "correct": ok,
                         "your_answer": answer, "correct_answer": q["answer"]})
    breakdown = [{**b, "score": round(b["correct"] / b["total"] * 100)} for b in stats.values()]
    score = round(correct / len(feedback) * 100) if feedback else 0
    return {"score": score, "correct_answers": correct, "total_questions": len(feedback),
            "level": "Advanced" if score >= 80 else "Intermediate" if score >= 50 else "Beginner",
            "skill_breakdown": breakdown, "question_feedback": feedback}


# ============================================================
# HELPER FOR ASSESSMENT SKILL
# ============================================================

def find_assessment_skill(
    skill: str,
):
    """Resolve any known skill name or alias to the skill that has a test."""
    return skill_bank.resolve_skill(skill)


def get_skill_question_bank(skill: str):
    """Full ordered question list for a skill: legacy questions first, then the new bank."""
    canonical = find_assessment_skill(skill)
    if not canonical:
        return None, None
    questions, seen = [], set()
    legacy_name = next((name for name in SKILL_ASSESSMENTS if name.casefold() == canonical.casefold()), None)
    for item in (SKILL_ASSESSMENTS.get(legacy_name, []) if legacy_name else []) + skill_bank.get_questions(canonical):
        key = item["question"].strip().casefold()
        if key in seen:
            continue
        seen.add(key)
        questions.append({"question": item["question"], "options": item["options"], "answer": item["answer"]})
    return canonical, questions


# ============================================================
# ROLE-BASED ASSESSMENT (minimum 10 questions per selected role)
# ============================================================

ROLE_CATEGORY_QUESTIONS = {
    "cybersecurity": [
        {"question": "What is the primary purpose of a SIEM platform?", "options": ["Centralize and correlate security events", "Compile source code", "Replace endpoint backups", "Manage payroll records"], "answer": "Centralize and correlate security events"},
        {"question": "What should a penetration tester do before testing a system?", "options": ["Confirm written authorization and scope", "Scan any public target without permission", "Disable the client's monitoring", "Publish discovered credentials"], "answer": "Confirm written authorization and scope"},
        {"question": "Which action is most appropriate after confirming a serious security incident?", "options": ["Follow the incident response process and preserve evidence", "Delete logs to reduce noise", "Share evidence publicly", "Ignore the alert until the next day"], "answer": "Follow the incident response process and preserve evidence"},
        {"question": "What does multi-factor authentication require?", "options": ["Two or more different authentication factor types", "Two passwords of the same type only", "A username without a password", "A longer session timeout"], "answer": "Two or more different authentication factor types"},
        {"question": "Which practice helps reduce SQL injection risk?", "options": ["Parameterized queries", "Building SQL by concatenating untrusted input", "Disabling database logs", "Using longer table names"], "answer": "Parameterized queries"},
        {"question": "What is the purpose of vulnerability prioritization?", "options": ["Rank remediation using risk and context", "Treat every finding as equally urgent", "Hide all low-severity findings", "Replace patch management"], "answer": "Rank remediation using risk and context"},
        {"question": "Which log source is especially useful for investigating suspicious endpoint process activity?", "options": ["Endpoint telemetry", "Printer paper inventory", "Marketing calendar", "Office seating chart"], "answer": "Endpoint telemetry"},
        {"question": "What does the principle of least privilege reduce?", "options": ["Unnecessary access and potential impact", "The need for account monitoring", "The need for authentication", "All software defects"], "answer": "Unnecessary access and potential impact"},
        {"question": "Why should forensic evidence be hashed and documented?", "options": ["To help verify integrity and maintain traceability", "To make evidence editable", "To remove the need for authorization", "To guarantee a particular legal outcome"], "answer": "To help verify integrity and maintain traceability"},
        {"question": "What is a useful first step when triaging a suspicious email?", "options": ["Inspect sender, links, attachments, and reporting context safely", "Open every attachment on a production machine", "Forward it to all staff", "Reply with account credentials"], "answer": "Inspect sender, links, attachments, and reporting context safely"},
    ],
    "software development": [
        {"question": "What is the main purpose of a function in a program?", "options": ["Encapsulate reusable behavior", "Store every program variable permanently", "Replace all data structures", "Automatically encrypt network traffic"], "answer": "Encapsulate reusable behavior"},
        {"question": "What does an API define?", "options": ["A contract for software components to communicate", "A physical server rack layout", "A database backup schedule only", "A programming language's color theme"], "answer": "A contract for software components to communicate"},
        {"question": "Why use unit tests?", "options": ["Check small units of behavior in isolation", "Prove an entire system has no bugs", "Replace all integration tests", "Automatically write user requirements"], "answer": "Check small units of behavior in isolation"},
        {"question": "What is a pull request commonly used for?", "options": ["Review proposed code changes before merging", "Delete the entire repository", "Replace automated testing", "Store production passwords"], "answer": "Review proposed code changes before merging"},
        {"question": "What does object-oriented encapsulation aim to do?", "options": ["Bundle state and behavior while controlling access", "Make every variable globally accessible", "Remove all methods from classes", "Convert source code into database rows"], "answer": "Bundle state and behavior while controlling access"},
        {"question": "What is a common purpose of a package manager?", "options": ["Install and manage project dependencies", "Design application logos", "Monitor physical office access", "Replace version control"], "answer": "Install and manage project dependencies"},
        {"question": "What is a regression bug?", "options": ["A change causes previously working behavior to fail", "A feature is documented clearly", "A build is stored in version control", "A test passes consistently"], "answer": "A change causes previously working behavior to fail"},
        {"question": "Why separate application logic into modules?", "options": ["Improve organization, reuse, and maintainability", "Guarantee the app needs no tests", "Prevent all runtime errors", "Avoid naming functions"], "answer": "Improve organization, reuse, and maintainability"},
        {"question": "What is the purpose of input validation?", "options": ["Reject or handle data that violates expected rules", "Make every input valid automatically", "Replace authorization checks", "Remove the need for error handling"], "answer": "Reject or handle data that violates expected rules"},
        {"question": "What does semantic versioning commonly communicate?", "options": ["The nature of changes across major, minor, and patch versions", "The developer's typing speed", "The number of database tables", "The physical size of the server"], "answer": "The nature of changes across major, minor, and patch versions"},
    ],
}

ROLE_CORE_QUESTIONS = [
    {"question": "Which practice helps prevent accidental loss of source-code changes?", "options": ["Use version control commits", "Keep only one local copy", "Disable code reviews", "Delete old branches daily"], "answer": "Use version control commits"},
    {"question": "What is the main purpose of testing software before release?", "options": ["Find defects and verify expected behavior", "Guarantee zero future maintenance", "Replace requirements gathering", "Avoid documenting the system"], "answer": "Find defects and verify expected behavior"},
    {"question": "Which approach is safest when handling user-supplied input?", "options": ["Validate input and use safe parameterized operations", "Trust all input from the browser", "Disable all error handling", "Store raw input as executable code"], "answer": "Validate input and use safe parameterized operations"},
    {"question": "What does the principle of least privilege mean?", "options": ["Grant only the access needed for a task", "Give every user administrator access", "Share one account across a team", "Disable authentication for internal tools"], "answer": "Grant only the access needed for a task"},
    {"question": "Which HTTP status code usually means a request succeeded?", "options": ["200", "301", "404", "500"], "answer": "200"},
    {"question": "What is the main purpose of a database index?", "options": ["Speed up suitable data lookups", "Encrypt every database column", "Replace database backups", "Guarantee every query is faster"], "answer": "Speed up suitable data lookups"},
    {"question": "What should an engineer do first when investigating an unexpected production error?", "options": ["Check logs, metrics, and the recent change history", "Delete the logs", "Restart every service without checking evidence", "Disable monitoring"], "answer": "Check logs, metrics, and the recent change history"},
    {"question": "Why are automated tests commonly run in a CI pipeline?", "options": ["To catch regressions consistently during changes", "To eliminate the need for source control", "To make deployments impossible to roll back", "To replace all security controls"], "answer": "To catch regressions consistently during changes"},
    {"question": "Which measure is most appropriate for protecting passwords stored by an application?", "options": ["Use a purpose-built password hashing algorithm with salts", "Store passwords as plain text", "Encode passwords with Base64 only", "Put passwords in source code"], "answer": "Use a purpose-built password hashing algorithm with salts"},
    {"question": "What is the main benefit of documenting an incident and its resolution?", "options": ["It supports learning, auditability, and repeatable recovery", "It guarantees an incident cannot happen again", "It replaces monitoring tools", "It removes the need to test fixes"], "answer": "It supports learning, auditability, and repeatable recovery"},
]


def build_role_assessment(role_title: str, seed: int = 0):
    """Return a stable, role-aware set of exactly 10 multiple-choice questions."""
    roles = _load_dataset("job_roles.json", [])
    role = next((item for item in roles if item.get("title", "").casefold() == role_title.strip().casefold()), None)
    if role is None:
        raise HTTPException(status_code=404, detail="Career role was not found in the dataset.")

    selected = []
    seen_questions = set()
    required_skills = role.get("skills", [])
    # Round-robin through the role's skills so every required skill is tested
    # (and a single skill cannot use up all 10 questions).
    banks = []
    for required_skill in required_skills:
        canonical, bank = get_skill_question_bank(required_skill)
        if canonical and bank:
            random.Random(f"{seed}|{required_skill}").shuffle(bank)
            banks.append((required_skill, bank))
    for round_index in range(10):
        for label, bank in banks:
            if len(selected) >= 10:
                break
            if round_index < len(bank):
                item = bank[round_index]
                fingerprint = item["question"].strip().casefold()
                if fingerprint not in seen_questions:
                    selected.append({"question": item["question"], "options": item["options"], "answer": item["answer"], "source_skill": label})
                    seen_questions.add(fingerprint)
        if len(selected) >= 10:
            break

    category = str(role.get("category", "")).strip().casefold()
    assessment_catalogue = _load_dataset("role_assessment_questions.json", {})
    category_banks = assessment_catalogue.get("categories", {}) if isinstance(assessment_catalogue, dict) else {}
    category_questions = next(
        (
            bank
            for category_name, bank in category_banks.items()
            if str(category_name).strip().casefold() in category
            or category in str(category_name).strip().casefold()
        ),
        None,
    )
    if category_questions is None:
        category_questions = next(
            (bank for category_name, bank in ROLE_CATEGORY_QUESTIONS.items() if category_name in category),
            [],
        )
    fallback_questions = category_questions + ROLE_CORE_QUESTIONS
    for item in fallback_questions:
        fingerprint = item["question"].strip().casefold()
        if len(selected) >= 10:
            break
        if fingerprint not in seen_questions:
            selected.append({**item, "source_skill": role.get("category", "Role fundamentals")})
            seen_questions.add(fingerprint)

    selected = selected[:10]
    return role, [
        {"id": index + 1, "question": item["question"], "options": item["options"], "source_skill": item.get("source_skill", "Role fundamentals"), "answer": item["answer"]}
        for index, item in enumerate(selected)
    ]


@app.get("/job-role-assessment/{role_title:path}")
def get_job_role_assessment(role_title: str, seed: int = 0):
    role, questions = build_role_assessment(role_title, seed)
    return {
        "role": role["title"],
        "category": role.get("category", "Technology"),
        "question_count": len(questions),
        "questions": [{key: value for key, value in question.items() if key != "answer"} for question in questions],
        "notice": "Questions combine available skill-specific banks, curated questions for this career category, and role-readiness fundamentals to provide exactly 10 questions.",
    }


@app.post("/job-role-assessment/{role_title:path}/submit")
def submit_job_role_assessment(role_title: str, answers: dict, seed: int = 0):
    role, questions = build_role_assessment(role_title, seed)
    correct_answers = 0
    skill_stats = {}
    question_feedback = []
    for question in questions:
        user_answer = answers.get(str(question["id"]))
        if user_answer is None:
            user_answer = answers.get(str(question["id"] - 1))
        is_correct = user_answer == question["answer"]
        if is_correct:
            correct_answers += 1
        skill = question.get("source_skill") or "Role fundamentals"
        bucket = skill_stats.setdefault(skill, {"skill": skill, "correct": 0, "total": 0})
        bucket["total"] += 1
        if is_correct:
            bucket["correct"] += 1
        question_feedback.append({
            "question_id": question["id"],
            "source_skill": skill,
            "correct": is_correct,
            "correct_answer": question["answer"],
        })
    total_questions = len(questions)
    score = round((correct_answers / total_questions) * 100) if total_questions else 0
    level = "Advanced" if score >= 80 else "Intermediate" if score >= 60 else "Beginner"
    breakdown = []
    for item in skill_stats.values():
        percentage = round((item["correct"] / item["total"]) * 100) if item["total"] else 0
        status = "Strong" if percentage >= 80 else "Developing" if percentage >= 60 else "Needs improvement"
        breakdown.append({**item, "score": percentage, "status": status})
    improvements = [
        {"skill": item["skill"], "score": item["score"], "priority": "High" if item["score"] < 60 else "Medium", "advice": f"Review the core concepts of {item['skill']}, practise hands-on tasks, and retake a focused assessment."}
        for item in breakdown if item["score"] < 80
    ]
    strengths = [item["skill"] for item in breakdown if item["score"] >= 80]
    return {
        "role": role["title"],
        "score": score,
        "correct_answers": correct_answers,
        "total_questions": total_questions,
        "level": level,
        "skill_breakdown": breakdown,
        "strengths": strengths,
        "improvement_plan": improvements,
        "question_feedback": question_feedback,
        "message": "Job assessment completed successfully. Use the skill breakdown to decide what to practise next.",
    }


# ============================================================
# ROOT
# ============================================================

@app.get("/")
def root():

    return {
        "status": "success",
        "message": "CareerPilot API is running.",
        "version": "2.0.0",
        "ocr": "enabled",
        "docs": "/docs",
    }


# ============================================================
# HEALTH
# ============================================================

@app.get("/health")
def health():

    return {
        "status": "healthy",
        "service": "CareerPilot API",
        "ocr": "Tesseract OCR enabled",
    }


# ============================================================
# RESUME UPLOAD
# ============================================================

@app.post("/upload-resume")
async def upload_resume(
    file: UploadFile = File(...),
):

    if not file.filename:

        raise HTTPException(
            status_code=400,
            detail="Filename is missing.",
        )

    extension = Path(
        file.filename
    ).suffix.lower()

    if extension not in SUPPORTED_EXTENSIONS:

        raise HTTPException(
            status_code=400,
            detail=(
                f"Unsupported file type: {extension}. "
                "Supported types: PDF, DOCX, TXT, RTF, "
                "ODT, PNG, JPG, JPEG, WEBP, TIF, TIFF and BMP."
            ),
        )

    file_bytes = await file.read()

    if len(file_bytes) > MAX_FILE_SIZE:

        raise HTTPException(
            status_code=413,
            detail="File exceeds the 100 MB limit.",
        )

    if len(file_bytes) == 0:

        raise HTTPException(
            status_code=400,
            detail="Uploaded file is empty.",
        )

    try:

        extracted_text = extract_text(
            file.filename,
            file_bytes,
        )

    except ValueError as exc:

        raise HTTPException(
            status_code=400,
            detail=str(exc),
        )

    except Exception as exc:

        raise HTTPException(
            status_code=500,
            detail=f"File processing failed: {exc}",
        )

    if not extracted_text.strip():

        raise HTTPException(
            status_code=400,
            detail=(
                "No readable text was found. "
                "For image resumes, make sure the image "
                "is clear and readable."
            ),
        )

    skills = extract_skills(
        extracted_text
    )

    profile = analyze_candidate_profile(
        extracted_text
    )
    review = review_resume(extracted_text, skills, profile)
    review["missing_keywords"] = missing_keywords_for(skills)

    return {
        "review": review,
        "resume_score": review["score"],
        "filename": file.filename,
        "character_count": len(
            extracted_text
        ),
        "extracted_text": extracted_text,
        "skills": skills,
        "skill_count": len(skills),
        "profile": profile,
    }


# ============================================================
# JOB DESCRIPTION MATCHER
# ============================================================

@app.post("/match-job-description")
async def match_job_description(
    resume_text: str = Form(...),
    job_description: str = Form(""),
    job_file: UploadFile | None = File(None),
):
    """Compare a resume with pasted job text or an uploaded job-description file."""
    if not resume_text.strip():
        raise HTTPException(status_code=400, detail="Resume text cannot be empty. Analyze your resume first.")

    description_text = job_description.strip()
    uploaded_filename = None
    if job_file is not None and job_file.filename:
        uploaded_filename = job_file.filename
        extension = Path(job_file.filename).suffix.lower()
        allowed = {".pdf", ".docx", ".txt", ".rtf", ".odt"}
        if extension not in allowed:
            raise HTTPException(status_code=400, detail="Upload a PDF, DOCX, TXT, RTF or ODT job description.")
        content = await job_file.read()
        if len(content) > 10 * 1024 * 1024:
            raise HTTPException(status_code=413, detail="Job description file must be 10 MB or smaller.")
        try:
            extracted = extract_text(job_file.filename, content)
        except Exception as exc:
            raise HTTPException(status_code=400, detail=f"Unable to read job description: {exc}")
        if not extracted.strip():
            raise HTTPException(status_code=400, detail="No readable text was extracted from this file. If it is a scanned/image-only PDF, paste the job description text or upload a text-based PDF/DOCX/TXT file.")
        description_text = f"{description_text}\n{extracted}".strip()

    if not description_text:
        raise HTTPException(status_code=400, detail="Paste a job description or upload a PDF, DOCX, TXT, RTF or ODT file.")

    resume_skills = {skill.casefold() for skill in extract_skills(resume_text)}
    job_skills = extract_skills(description_text)
    matched_skills = [skill for skill in job_skills if skill_bank.skill_satisfied(skill, resume_skills)]
    missing_skills = [skill for skill in job_skills if skill not in matched_skills]
    total_required = len(job_skills)
    match_percentage = round((len(matched_skills) / total_required) * 100) if total_required else 0

    recommendations = [
        {"skill": skill, "priority": "High", "action": f"Learn {skill} fundamentals, complete a practical exercise, and add a verifiable project to your portfolio."}
        for skill in missing_skills
    ]
    if not total_required:
        resume_tip = "Paste the full job description so the matcher can find the required skills."
    elif not missing_skills:
        resume_tip = "Your resume covers every skill in this job. Put these keywords near the top of your resume and back each one with a project."
    else:
        resume_tip = (
            f"Add {', '.join(missing_skills[:3])} to your resume only if you can back it with a project or course, "
            "and mirror the job's wording for the skills you already have."
        )
    return {
        "match_percentage": match_percentage,
        "matching_keywords": matched_skills,
        "missing_keywords": missing_skills,
        "resume_tip": resume_tip,
        "required_skills": job_skills,
        "matched_skills": matched_skills,
        "missing_skills": missing_skills,
        "skill_gap_count": len(missing_skills),
        "total_required_skills": total_required,
        "recommendations": recommendations,
        "job_description_filename": uploaded_filename,
        "extraction_note": "Skills are detected from the text extracted from your job description. Review the required skills list because wording and synonyms can affect automated detection." if total_required else "No skills were detected in the job description. Add more technical requirements or paste the complete description.",
    }


# ============================================================
# CAREER RECOMMENDATIONS
# ============================================================

@app.post("/career-recommendations")
async def career_recommendations(
    resume_text: str = Form(...),
    assessment_results: str = Form("[]"),
):

    if not resume_text.strip():

        raise HTTPException(
            status_code=400,
            detail="Resume text cannot be empty.",
        )

    resume_skills = extract_skills(
        resume_text
    )

    try:
        parsed_assessments = json.loads(assessment_results or "[]")
        if not isinstance(parsed_assessments, list): parsed_assessments = []
    except json.JSONDecodeError:
        parsed_assessments = []
    recommendations = calculate_domain_matches(resume_skills, parsed_assessments)

    return {
        "resume_skill_count": len(
            resume_skills
        ),
        "recommendation_count": len(
            recommendations
        ),
        "recommendations": recommendations,
    }


# ============================================================
# GET SKILL ASSESSMENT
# ============================================================

@app.get("/skill-assessment/{skill}")
async def get_skill_assessment(
    skill: str,
):

    matched_skill, bank = get_skill_question_bank(skill)

    if not matched_skill:

        raise HTTPException(
            status_code=404,
            detail=(
                f"No assessment is currently "
                f"available for '{skill}'."
            ),
        )

    questions = [
        {"id": index + 1, "question": question["question"], "options": question["options"]}
        for index, question in enumerate(bank)
    ]
    overview = skill_bank.skill_overview(matched_skill) or {}

    return {
        "skill": matched_skill,
        "category": overview.get("category"),
        "description": overview.get("description"),
        "question_count": len(questions),
        "questions": questions,
    }


# ============================================================
# SUBMIT SKILL ASSESSMENT
# ============================================================

@app.post("/skill-assessment/{skill}/submit")
async def submit_skill_assessment(
    skill: str,
    answers: dict,
):

    matched_skill, questions = get_skill_question_bank(skill)

    if not matched_skill:

        raise HTTPException(
            status_code=404,
            detail=(
                f"No assessment is currently "
                f"available for '{skill}'."
            ),
        )

    correct_answers = 0
    question_feedback = []

    for index, question in enumerate(questions):

        question_id = str(index + 1)
        user_answer = answers.get(question_id)
        if user_answer is None:
            user_answer = answers.get(str(index))

        is_correct = user_answer == question["answer"]
        if is_correct:
            correct_answers += 1
        question_feedback.append({
            "question_id": index + 1,
            "question": question["question"],
            "your_answer": user_answer,
            "correct": is_correct,
            "correct_answer": question["answer"],
        })

    total_questions = len(questions)

    score = (
        round((correct_answers / total_questions) * 100)
        if total_questions
        else 0
    )

    if score >= 80:
        level = "Strong"
    elif score >= 50:
        level = "Intermediate"
    else:
        level = "Beginner"

    if level == "Strong":
        message = f"Great work. You answered {correct_answers} of {total_questions} {matched_skill} questions correctly."
    elif level == "Intermediate":
        message = f"Good foundation in {matched_skill}. Review the questions you missed to reach the Strong level."
    else:
        message = f"{matched_skill} needs more practice. Revisit the basics and retake the test."

    return {
        "skill": matched_skill,
        "score": score,
        "correct_answers": correct_answers,
        "total_questions": total_questions,
        "level": level,
        "message": message,
        "question_feedback": question_feedback,
    }


# =========================================================
# CAREER SKILL GAP
# =========================================================

@app.post("/career-skill-gap")
async def career_skill_gap(request: dict):
    resume_skills = request.get("resume_skills", [])
    target_role = str(request.get("target_role", "")).strip()
    assessment_results = request.get("assessment_results", [])
    if not isinstance(resume_skills, list) or not target_role:
        raise HTTPException(status_code=400, detail="resume_skills and target_role are required.")
    # Resolve roles from the full 635-role catalogue first. The legacy
    # CAREER_ROLES dictionary only contains a small starter set and caused
    # valid catalogue roles to fail with 404 in the Skill Gap screen.
    required_skills = None
    normalized_target = target_role.strip().casefold()
    role_catalogue = _load_dataset("job_roles.json", [])
    for role_item in role_catalogue if isinstance(role_catalogue, list) else []:
        if str(role_item.get("title", "")).strip().casefold() == normalized_target:
            required_skills = role_item.get("skills") or role_item.get("required_skills")
            break
    if required_skills is None:
        mapping_catalogue = _load_dataset("job_skill_mapping.json", [])
        for mapping_item in mapping_catalogue if isinstance(mapping_catalogue, list) else []:
            if str(mapping_item.get("role", "")).strip().casefold() == normalized_target:
                required_skills = mapping_item.get("required_skills") or mapping_item.get("skills")
                break
    if required_skills is None:
        required_skills = next((skills for role_name, skills in CAREER_ROLES.items() if role_name.casefold() == normalized_target), None)
    if required_skills is None:
        raise HTTPException(status_code=404, detail="Unknown career role. Select a role from the CareerPilot role catalogue.")
    have = {normalize_skill_name(x) for x in resume_skills}
    scores = {}
    for item in assessment_results if isinstance(assessment_results, list) else []:
        if isinstance(item, dict) and item.get("skill") is not None:
            try: scores[normalize_skill_name(item["skill"])] = float(item.get("score", 0))
            except (TypeError, ValueError): pass
    skills_you_have = [x for x in required_skills if skill_bank.skill_satisfied(x, have)]
    missing_skills = [x for x in required_skills if x not in skills_you_have]
    skills_to_improve = [x for x in required_skills if normalize_skill_name(x) in scores and scores[normalize_skill_name(x)] < 60]
    # A skill you have but scored below 60% on is "needs practice", not "matched".
    matched_skills = [x for x in skills_you_have if x not in skills_to_improve]
    priority_skills = [x for x in required_skills if x in missing_skills or x in skills_to_improve]
    match_percentage = round(len(matched_skills) / len(required_skills) * 100) if required_skills else 0
    return {"target_role": target_role, "match_percentage": match_percentage, "required_skills": required_skills, "skills_you_have": skills_you_have, "matched_skills": matched_skills, "skills_to_improve": skills_to_improve, "needs_practice": skills_to_improve, "missing_skills": missing_skills, "priority_skills": priority_skills, "total_required_skills": len(required_skills)}


# =========================================================
# LEARNING ROADMAP
# =========================================================

LEARNING_ROADMAP = {
    "Python": {
        "beginner": [
            "Python syntax and variables",
            "Data types and operators",
            "Conditional statements",
            "Loops",
            "Functions",
            "Lists, tuples, sets and dictionaries",
        ],
        "intermediate": [
            "Object-oriented programming",
            "Exception handling",
            "File handling",
            "Modules and packages",
            "Virtual environments",
            "APIs with Python",
        ],
        "advanced": [
            "Async programming",
            "Advanced decorators",
            "Testing with pytest",
            "Performance optimization",
            "Production Python applications",
        ],
    },

    "SQL": {
        "beginner": [
            "SELECT statements",
            "WHERE conditions",
            "ORDER BY",
            "GROUP BY",
            "Aggregate functions",
        ],
        "intermediate": [
            "JOIN operations",
            "Subqueries",
            "Common table expressions",
            "Window functions",
            "Indexes",
        ],
        "advanced": [
            "Query optimization",
            "Execution plans",
            "Database design",
            "Transactions",
            "Advanced indexing",
        ],
    },

    "AWS": {
        "beginner": [
            "AWS fundamentals",
            "IAM",
            "EC2",
            "S3",
            "VPC fundamentals",
        ],
        "intermediate": [
            "RDS",
            "Load Balancers",
            "Auto Scaling",
            "CloudWatch",
            "Lambda",
        ],
        "advanced": [
            "AWS architecture",
            "Infrastructure automation",
            "Serverless architecture",
            "High availability",
            "AWS security best practices",
        ],
    },

    "Docker": {
        "beginner": [
            "Containers fundamentals",
            "Docker images",
            "Docker containers",
            "Docker commands",
            "Dockerfiles",
        ],
        "intermediate": [
            "Docker Compose",
            "Volumes",
            "Networks",
            "Container security",
            "Multi-container applications",
        ],
        "advanced": [
            "Multi-stage builds",
            "Container optimization",
            "Production containerization",
            "Container orchestration",
            "Docker security",
        ],
    },

    "Git": {
        "beginner": [
            "Git fundamentals",
            "git init",
            "git clone",
            "git add",
            "git commit",
            "git status",
        ],
        "intermediate": [
            "Branches",
            "Merge",
            "Rebase",
            "Conflict resolution",
            "Remote repositories",
        ],
        "advanced": [
            "Git workflows",
            "Advanced branching strategies",
            "Git hooks",
            "Release management",
            "Repository best practices",
        ],
    },

    "Linux": {
        "beginner": [
            "Linux filesystem",
            "Basic Linux commands",
            "File permissions",
            "Users and groups",
            "Process management",
        ],
        "intermediate": [
            "Shell scripting",
            "Networking commands",
            "Package management",
            "System services",
            "Log management",
        ],
        "advanced": [
            "Linux troubleshooting",
            "System performance",
            "Security hardening",
            "Advanced networking",
            "Production Linux administration",
        ],
    },

    "Kubernetes": {
        "beginner": [
            "Kubernetes fundamentals",
            "Pods",
            "Deployments",
            "Services",
            "Namespaces",
        ],
        "intermediate": [
            "ConfigMaps",
            "Secrets",
            "Ingress",
            "Persistent Volumes",
            "Helm",
        ],
        "advanced": [
            "Cluster administration",
            "Security",
            "Scaling",
            "High availability",
            "Production Kubernetes",
        ],
    },

    "Terraform": {
        "beginner": [
            "Infrastructure as Code",
            "Terraform installation",
            "Providers",
            "Resources",
            "Variables",
        ],
        "intermediate": [
            "Modules",
            "State management",
            "Remote state",
            "Terraform workspaces",
            "Dependency management",
        ],
        "advanced": [
            "Production Terraform",
            "State architecture",
            "CI/CD integration",
            "Terraform security",
            "Infrastructure automation",
        ],
    },

    "Jenkins": {
        "beginner": [
            "Jenkins fundamentals",
            "Jenkins installation",
            "Jobs",
            "Builds",
            "Plugins",
        ],
        "intermediate": [
            "Jenkins pipelines",
            "Jenkinsfile",
            "Pipeline stages",
            "Credentials",
            "Build automation",
        ],
        "advanced": [
            "Distributed builds",
            "Pipeline optimization",
            "Security",
            "CI/CD architecture",
            "Production Jenkins administration",
        ],
    },
}


def _skill_topics(skill: str):
    """Beginner / intermediate / advanced topics for any skill in the catalogue."""
    canonical = skill_bank.resolve_skill(skill) or skill
    for name, levels in LEARNING_ROADMAP.items():
        if name.casefold() == canonical.casefold():
            return levels.get("beginner", []), levels.get("intermediate", []), levels.get("advanced", [])
    overview = skill_bank.skill_overview(canonical)
    description = overview["description"] if overview else f"a skill used in {canonical}-related roles"
    beginner = [
        f"What {canonical} is and where it is used: {description[0].lower() + description[1:]}",
        f"Set up the tools or environment needed to practise {canonical}",
        f"Core terms, concepts and basic commands or syntax of {canonical}",
        f"Finish a small guided exercise in {canonical}",
    ]
    intermediate = [
        f"Build a mini project that uses {canonical}",
        f"Read the official {canonical} documentation and follow best practices",
        f"Learn to debug and troubleshoot common {canonical} problems",
    ]
    advanced = [
        f"Combine {canonical} with the other skills your target role needs",
        "Add testing, security and performance checks to your work",
        "Publish the finished project on GitHub with a clear README",
    ]
    return beginner, intermediate, advanced


@app.post("/learning-roadmap")
async def learning_roadmap(request: dict):
    """
    Generate a personalized learning roadmap tied to the skill gap.

    Expected request:
    {
        "skills": [...],                # resume skills
        "target_role": "DevOps Engineer",
        "missing_skills": [...],        # optional, from /career-skill-gap
        "skills_to_improve": [...]      # optional, from /career-skill-gap
    }
    """

    skills = request.get("skills", [])
    target_role = str(request.get("target_role", "") or "").strip()
    requested_missing = request.get("missing_skills", [])
    requested_improve = request.get("skills_to_improve", [])

    if not isinstance(skills, list):
        raise HTTPException(
            status_code=400,
            detail="skills must be a list.",
        )

    clean = lambda values: [str(x).strip() for x in (values if isinstance(values, list) else []) if str(x).strip()]
    target_gap = clean(requested_missing)
    target_improve = clean(requested_improve)

    # If the gap was not supplied, work it out from the role catalogue.
    if not target_gap and not target_improve and target_role:
        have = {str(skill).strip().casefold() for skill in skills}
        for role_item in _load_dataset("job_roles.json", []):
            if str(role_item.get("title", "")).strip().casefold() == target_role.casefold():
                target_gap = [skill for skill in role_item.get("skills", []) if not skill_bank.skill_satisfied(skill, have)]
                break

    roadmap = []
    for skill_name in target_gap:
        beginner, intermediate, advanced = _skill_topics(skill_name)
        roadmap.append({"skill": skill_name, "level": "Beginner", "reason": "Missing from your resume",
                        "topics": beginner, "next_topics": intermediate})
    for skill_name in target_improve:
        if skill_name in target_gap:
            continue
        beginner, intermediate, advanced = _skill_topics(skill_name)
        roadmap.append({"skill": skill_name, "level": "Intermediate", "reason": "Skill test score below 60%",
                        "topics": intermediate + beginner[:2], "next_topics": advanced})

    focus = [item["skill"] for item in roadmap][:6]
    phases = []
    if focus:
        phases = [
            {
                "phase": "Week 1–2", "title": "Core concepts",
                "tasks": [f"Learn the fundamentals of {item['skill']}: {'; '.join(item['topics'][:2])}" for item in roadmap[:6]],
            },
            {
                "phase": "Week 3–4", "title": "Build one project",
                "tasks": [
                    f"Build one small project for {target_role or 'your target role'} that uses {', '.join(focus[:3])}",
                    "Write a README that explains the problem, your approach and the result",
                    "Publish the project on GitHub and add it to your resume",
                ],
            },
            {
                "phase": "Week 5", "title": "Practice and mock questions",
                "tasks": [f"Take the {name} skill test and aim for 80% or higher" for name in focus[:4]]
                         + [f"Practise interview questions for {target_role}" if target_role else "Practise interview questions",
                            "Compare your updated resume with a real job description in the Job Matcher"],
            },
        ]

    return {
        "target_role": target_role,
        "current_skills": skills,
        "missing_skills": target_gap,
        "skills_to_improve": target_improve,
        "roadmap": roadmap,
        "phases": phases,
        "roadmap_count": len(roadmap),
        "message": "" if roadmap else "No skill gap found for this role, so there is nothing new to learn right now.",
    }

# =========================================================
# JOB RECOMMENDATIONS
# =========================================================

JOB_DATABASE = [
    {
        "title": "Junior DevOps Engineer",
        "company": "CareerPilot Demo",
        "location": "Remote",
        "job_type": "Full-time",
        "skills": [
            "Linux",
            "Git",
            "Docker",
            "AWS",
            "Jenkins",
        ],
        "description": (
            "Work with CI/CD pipelines, cloud infrastructure, "
            "Docker containers and DevOps automation."
        ),
    },
    {
        "title": "Cloud Engineer",
        "company": "CareerPilot Demo",
        "location": "Remote",
        "job_type": "Full-time",
        "skills": [
            "AWS",
            "Linux",
            "Terraform",
            "Docker",
            "Git",
        ],
        "description": (
            "Build and maintain cloud infrastructure using "
            "AWS and Infrastructure as Code."
        ),
    },
    {
        "title": "Python Developer",
        "company": "CareerPilot Demo",
        "location": "Remote",
        "job_type": "Full-time",
        "skills": [
            "Python",
            "Git",
            "SQL",
            "REST API",
            "FastAPI",
        ],
        "description": (
            "Develop backend applications and REST APIs "
            "using Python."
        ),
    },
    {
        "title": "Data Analyst",
        "company": "CareerPilot Demo",
        "location": "Remote",
        "job_type": "Full-time",
        "skills": [
            "Python",
            "SQL",
            "Excel",
            "Pandas",
            "Data Analysis",
        ],
        "description": (
            "Analyze business data and create meaningful "
            "reports and insights."
        ),
    },
    {
        "title": "Machine Learning Engineer",
        "company": "CareerPilot Demo",
        "location": "Remote",
        "job_type": "Full-time",
        "skills": [
            "Python",
            "Machine Learning",
            "Deep Learning",
            "TensorFlow",
            "PyTorch",
        ],
        "description": (
            "Develop and deploy machine learning models "
            "and AI applications."
        ),
    },
    {
        "title": "Cybersecurity Engineer",
        "company": "CareerPilot Demo",
        "location": "Remote",
        "job_type": "Full-time",
        "skills": [
            "Linux",
            "Python",
            "Networking",
            "Cybersecurity",
            "Git",
        ],
        "description": (
            "Monitor systems, identify security issues and "
            "support cybersecurity operations."
        ),
    },
]


@app.post("/job-recommendations")
async def job_recommendations(request: dict):
    """
    Generate job recommendations based on resume skills.

    Expected request:

    {
        "skills": [
            "Python",
            "Docker",
            "AWS"
        ]
    }
    """

    skills = request.get("skills", [])

    if not isinstance(skills, list):
        raise HTTPException(
            status_code=400,
            detail="skills must be a list.",
        )

    normalized_user_skills = {
        str(skill).strip().lower()
        for skill in skills
        if str(skill).strip()
    }

    recommendations = []

    for job in JOB_DATABASE:

        job_skills = {
            skill.lower()
            for skill in job["skills"]
        }

        matched_skills = sorted(
            [
                skill
                for skill in job["skills"]
                if skill.lower()
                in normalized_user_skills
            ]
        )

        missing_skills = sorted(
            [
                skill
                for skill in job["skills"]
                if skill.lower()
                not in normalized_user_skills
            ]
        )

        total_required = len(job_skills)

        if total_required > 0:
            match_percentage = round(
                (
                    len(matched_skills)
                    / total_required
                )
                * 100
            )
        else:
            match_percentage = 0

        recommendations.append(
            {
                "title": job["title"],
                "company": job["company"],
                "location": job["location"],
                "job_type": job["job_type"],
                "description": job["description"],
                "matched_skills": matched_skills,
                "missing_skills": missing_skills,
                "match_percentage": match_percentage,
            }
        )

    recommendations.sort(
        key=lambda job: job["match_percentage"],
        reverse=True,
    )

    return {
        "total_jobs": len(recommendations),
        "recommendations": recommendations,
    } 
# =========================================================
# INTERVIEW PREPARATION
# =========================================================

INTERVIEW_QUESTIONS = {
    "DevOps Engineer": [
        {
            "question": "What is CI/CD?",
            "type": "Technical",
            "difficulty": "Beginner",
            "answer": (
                "CI/CD is a software development practice that "
                "automates building, testing and deploying applications."
            ),
        },
        {
            "question": "What is Docker?",
            "type": "Technical",
            "difficulty": "Beginner",
            "answer": (
                "Docker is a containerization platform used to "
                "package applications and their dependencies into containers."
            ),
        },
        {
            "question": "What is Kubernetes?",
            "type": "Technical",
            "difficulty": "Intermediate",
            "answer": (
                "Kubernetes is a container orchestration platform "
                "used to deploy, manage and scale containerized applications."
            ),
        },
        {
            "question": "What is Infrastructure as Code?",
            "type": "Technical",
            "difficulty": "Intermediate",
            "answer": (
                "Infrastructure as Code is the practice of defining "
                "and managing infrastructure using configuration files "
                "instead of manually configuring resources."
            ),
        },
        {
            "question": "How would you troubleshoot a failed deployment?",
            "type": "Scenario",
            "difficulty": "Intermediate",
            "answer": (
                "Check pipeline logs, application logs, infrastructure "
                "status, configuration changes, dependencies and recent "
                "deployments before identifying and fixing the root cause."
            ),
        },
    ],

    "Cloud Engineer": [
        {
            "question": "What is AWS EC2?",
            "type": "Technical",
            "difficulty": "Beginner",
            "answer": (
                "EC2 provides resizable compute capacity in the AWS cloud."
            ),
        },
        {
            "question": "What is an AWS VPC?",
            "type": "Technical",
            "difficulty": "Beginner",
            "answer": (
                "A VPC is a logically isolated virtual network "
                "in AWS where cloud resources can be deployed."
            ),
        },
        {
            "question": "What is IAM?",
            "type": "Technical",
            "difficulty": "Beginner",
            "answer": (
                "IAM manages identities, authentication and authorization "
                "for AWS resources."
            ),
        },
        {
            "question": "What is Infrastructure as Code?",
            "type": "Technical",
            "difficulty": "Intermediate",
            "answer": (
                "Infrastructure as Code manages infrastructure through "
                "machine-readable configuration instead of manual setup."
            ),
        },
        {
            "question": "How would you secure an AWS environment?",
            "type": "Scenario",
            "difficulty": "Intermediate",
            "answer": (
                "Use least-privilege IAM, network controls, encryption, "
                "logging, monitoring, security groups and regular auditing."
            ),
        },
    ],

    "Python Developer": [
        {
            "question": "What is a Python list?",
            "type": "Technical",
            "difficulty": "Beginner",
            "answer": (
                "A list is an ordered, mutable collection of Python objects."
            ),
        },
        {
            "question": "What is a Python dictionary?",
            "type": "Technical",
            "difficulty": "Beginner",
            "answer": (
                "A dictionary stores data as key-value pairs."
            ),
        },
        {
            "question": "What is object-oriented programming?",
            "type": "Technical",
            "difficulty": "Intermediate",
            "answer": (
                "Object-oriented programming organizes software using "
                "objects and classes containing data and behavior."
            ),
        },
        {
            "question": "What is an API?",
            "type": "Technical",
            "difficulty": "Beginner",
            "answer": (
                "An API is an interface that allows different software "
                "systems to communicate with each other."
            ),
        },
        {
            "question": "How would you debug a Python application?",
            "type": "Scenario",
            "difficulty": "Intermediate",
            "answer": (
                "Reproduce the problem, inspect the traceback and logs, "
                "isolate the failing component, identify the root cause "
                "and verify the fix with tests."
            ),
        },
    ],

    "Data Analyst": [
        {
            "question": "What is SQL?",
            "type": "Technical",
            "difficulty": "Beginner",
            "answer": (
                "SQL is a language used to query and manage relational databases."
            ),
        },
        {
            "question": "What is data cleaning?",
            "type": "Technical",
            "difficulty": "Beginner",
            "answer": (
                "Data cleaning identifies and corrects inaccurate, "
                "incomplete, duplicate or inconsistent data."
            ),
        },
        {
            "question": "What is an SQL JOIN?",
            "type": "Technical",
            "difficulty": "Beginner",
            "answer": (
                "A JOIN combines rows from multiple tables using a related column."
            ),
        },
        {
            "question": "What is an outlier?",
            "type": "Technical",
            "difficulty": "Intermediate",
            "answer": (
                "An outlier is a data point that differs significantly "
                "from the rest of the observations."
            ),
        },
        {
            "question": "How would you explain a complex analysis to a non-technical manager?",
            "type": "Scenario",
            "difficulty": "Intermediate",
            "answer": (
                "Focus on the business problem, summarize the key findings "
                "using simple language and explain the practical impact."
            ),
        },
    ],

    "Machine Learning Engineer": [
        {
            "question": "What is supervised learning?",
            "type": "Technical",
            "difficulty": "Beginner",
            "answer": (
                "Supervised learning trains a model using labeled data."
            ),
        },
        {
            "question": "What is overfitting?",
            "type": "Technical",
            "difficulty": "Beginner",
            "answer": (
                "Overfitting occurs when a model learns the training data "
                "too closely and performs poorly on unseen data."
            ),
        },
        {
            "question": "What is feature engineering?",
            "type": "Technical",
            "difficulty": "Intermediate",
            "answer": (
                "Feature engineering creates or transforms input variables "
                "to improve machine learning model performance."
            ),
        },
        {
            "question": "What is cross-validation?",
            "type": "Technical",
            "difficulty": "Intermediate",
            "answer": (
                "Cross-validation evaluates a model using multiple "
                "train-validation splits of the available data."
            ),
        },
        {
            "question": "How would you handle an imbalanced dataset?",
            "type": "Scenario",
            "difficulty": "Advanced",
            "answer": (
                "Consider class weighting, oversampling, undersampling, "
                "appropriate evaluation metrics and threshold adjustment."
            ),
        },
    ],

    "Cybersecurity Engineer": [
        {
            "question": "What is the CIA triad?",
            "type": "Technical",
            "difficulty": "Beginner",
            "answer": (
                "The CIA triad consists of confidentiality, integrity and availability."
            ),
        },
        {
            "question": "What is phishing?",
            "type": "Security",
            "difficulty": "Beginner",
            "answer": (
                "Phishing is a social engineering attack that attempts "
                "to trick users into revealing information or performing "
                "a harmful action."
            ),
        },
        {
            "question": "What is a firewall?",
            "type": "Security",
            "difficulty": "Beginner",
            "answer": (
                "A firewall controls network traffic according to "
                "defined security rules."
            ),
        },
        {
            "question": "What is vulnerability management?",
            "type": "Security",
            "difficulty": "Intermediate",
            "answer": (
                "Vulnerability management identifies, evaluates, prioritizes "
                "and helps remediate security vulnerabilities."
            ),
        },
        {
            "question": "How would you respond to a suspected security incident?",
            "type": "Scenario",
            "difficulty": "Advanced",
            "answer": (
                "Validate the alert, preserve evidence, contain the incident, "
                "investigate the root cause, remediate the issue and document "
                "the incident."
            ),
        },
    ],
}


_STOPWORDS = {
    "that", "this", "with", "from", "your", "have", "which", "their", "about", "into", "used", "using",
    "when", "what", "will", "than", "then", "also", "such", "each", "other", "they", "them", "were",
    "been", "being", "does", "more", "most", "some", "only", "very", "make", "makes", "while", "where",
}


def _keywords(text: str, limit: int = 12) -> list[str]:
    words = re.findall(r"[A-Za-z][A-Za-z0-9+#./-]{3,}", text or "")
    result = []
    for word in words:
        key = word.lower().strip(".-/")
        if key and key not in _STOPWORDS and key not in result:
            result.append(key)
    return result[:limit]


BEHAVIOURAL_QUESTIONS = [
    ("Tell me about yourself and why this role interests you.", "Beginner",
     "Summarise your education or experience, your key skills, one project you are proud of, and why this role fits your goals.",
     ["education", "skills", "project", "role", "goals"]),
    ("Describe a challenging problem you solved. How did you approach it?", "Intermediate",
     "Use the STAR method: explain the situation, your task, the action you took and the measurable result, and what you learned.",
     ["situation", "task", "action", "result", "learned"]),
    ("Tell me about a time you disagreed with a teammate. How did you handle it?", "Intermediate",
     "Describe the disagreement calmly, how you listened and communicated, how the team reached a decision and what the outcome was.",
     ["listened", "communicated", "team", "decision", "outcome"]),
    ("How do you keep your technical skills up to date?", "Beginner",
     "Mention courses, documentation, practice projects, community learning and how you apply new knowledge in real work.",
     ["courses", "documentation", "projects", "practice", "learning"]),
    ("Tell me about a time you missed a deadline or made a mistake. What did you do?", "Intermediate",
     "Take responsibility, explain how you fixed the problem, communicate early, and describe the process you changed to prevent a repeat.",
     ["responsibility", "fixed", "communicated", "process", "prevent"]),
]


def _generated_interview_questions(role: dict) -> list[dict]:
    title = role.get("title", "this role")
    required = role.get("skills", [])
    questions = []
    for index, skill in enumerate(required[:6]):
        canonical = skill_bank.resolve_skill(skill) or skill
        overview = skill_bank.skill_overview(canonical)
        description = overview["description"] if overview else f"a skill used in {title} work"
        answer = (
            f"{canonical} is {description[0].lower() + description[1:]}. As a {title}, explain a concrete example where you "
            f"used {canonical}, the tools involved, the problem it solved and the result."
        )
        questions.append({
            "question": f"Explain {canonical} and describe how you would use it as a {title}.",
            "type": "Technical", "difficulty": "Beginner" if index < 2 else "Intermediate",
            "answer": answer,
            "keywords": list(dict.fromkeys([canonical.lower()] + _keywords(description, 6) + ["example", "project", "result", "tool"])),
        })
    if len(required) >= 2:
        pair = f"{required[0]} and {required[1]}"
        answer = (f"Describe a project where {pair} work together: the goal, how you used each skill, "
                  "the difficulties you met and how you tested the final result.")
        questions.append({
            "question": f"Describe a project or scenario where you would combine {pair}.",
            "type": "Technical", "difficulty": "Advanced", "answer": answer,
            "keywords": [required[0].lower(), required[1].lower(), "project", "tested", "result", "goal"],
        })
    for question, difficulty, answer, keywords in BEHAVIOURAL_QUESTIONS:
        questions.append({"question": question, "type": "Behavioral", "difficulty": difficulty, "answer": answer, "keywords": keywords})
    return questions


def get_interview_questions(target_role: str):
    """Stable question pool for a role (ids are positions in this list)."""
    wanted = str(target_role or "").strip().casefold()
    pool = []
    for name, questions in INTERVIEW_QUESTIONS.items():
        if name.casefold() == wanted:
            pool = [{**item, "keywords": item.get("keywords") or _keywords(item["answer"])} for item in questions]
    role = next((r for r in _load_dataset("job_roles.json", []) if str(r.get("title", "")).strip().casefold() == wanted), None)
    if role is None:
        return pool or None
    pool += _generated_interview_questions(role)
    templates = [
        ("How would you debug a problem in a project that uses {s}?", "Intermediate",
         "Reproduce the problem, read errors and logs, isolate the cause, fix it and test the {s} change.", ["reproduce", "log", "cause", "fix", "test"]),
        ("What best practices do you follow when working with {s}?", "Intermediate",
         "Mention readable structure, testing, security, performance and documentation for {s}, with an example.", ["testing", "security", "performance", "documentation", "example"]),
        ("What are the limitations of {s}, and when would you pick something else?", "Advanced",
         "Explain the strengths and limits of {s}, name an alternative and the requirement that decides.", ["limit", "alternative", "requirement", "performance", "cost"]),
        ("Walk through something you built or practised with {s}.", "Beginner",
         "Describe the goal, your part, how you used {s}, one difficulty and the result.", ["goal", "used", "difficulty", "result", "project"]),
    ]
    for skill in role.get("skills", []):
        for text, level, answer, keywords in templates:
            pool.append({"question": text.format(s=skill), "type": "Technical", "difficulty": level,
                         "answer": answer.format(s=skill), "keywords": [skill.lower()] + keywords})
    return pool


@app.post("/interview-preparation")
async def interview_preparation(request: dict):
    """
    Generate interview questions for any career role in the catalogue.

    Expected request:  {"target_role": "DevOps Engineer", "type": "Technical" (optional)}
    """

    target_role = request.get("target_role", "")
    question_type = str(request.get("type") or "").strip().casefold()

    if not target_role:
        raise HTTPException(
            status_code=400,
            detail="target_role is required.",
        )

    questions = get_interview_questions(target_role)

    if questions is None:
        raise HTTPException(
            status_code=404,
            detail="Unknown career role. Select a role from the CareerPilot role catalogue.",
        )

    # Do not send answers initially.
    safe_questions = []

    for index, item in enumerate(questions):
        if question_type and item["type"].casefold() != question_type:
            continue
        safe_questions.append(
            {
                "id": index,
                "question": item["question"],
                "type": item["type"],
                "difficulty": item["difficulty"],
            }
        )

    seen = set(request.get("seen") or [])
    random.shuffle(safe_questions)
    safe_questions.sort(key=lambda q: q["id"] in seen)
    technical = [q for q in safe_questions if q["type"] != "Behavioral"][:5]
    behavioral = [q for q in safe_questions if q["type"] == "Behavioral"][:2]
    safe_questions = technical + behavioral

    return {
        "target_role": target_role,
        "total_questions": len(safe_questions),
        "questions": safe_questions,
    }


@app.post("/interview-answer")
async def interview_answer(request: dict):
    """
    Evaluate an interview answer, or (with "reveal": true) return the sample answer.

    Expected request:
    {"target_role": "DevOps Engineer", "question_id": 0, "answer": "Candidate answer..."}
    """

    target_role = request.get("target_role", "")
    question_id = request.get("question_id")
    answer = str(request.get("answer", "") or "")
    reveal = bool(request.get("reveal"))

    if not target_role:
        raise HTTPException(
            status_code=400,
            detail="target_role is required.",
        )

    if question_id is None:
        raise HTTPException(
            status_code=400,
            detail="question_id is required.",
        )

    if not reveal and not answer.strip():
        raise HTTPException(
            status_code=400,
            detail="answer is required.",
        )

    questions = get_interview_questions(target_role)

    if questions is None:
        raise HTTPException(
            status_code=404,
            detail="Unknown career role. Select a role from the CareerPilot role catalogue.",
        )

    if (
        not isinstance(question_id, int)
        or question_id < 0
        or question_id >= len(questions)
    ):
        raise HTTPException(
            status_code=400,
            detail="Invalid question_id.",
        )

    question = questions[question_id]

    if reveal:
        return {
            "target_role": target_role,
            "question_id": question_id,
            "question": question["question"],
            "reference_answer": question["answer"],
            "key_points": question["keywords"][:8],
        }

    # Keyword-based evaluation. Matching about 40% of the key points earns full marks;
    # very short answers are capped because they cannot explain a concept properly.
    keywords = [str(k).lower() for k in question["keywords"]]
    answer_lower = answer.lower()
    matched = [k for k in keywords if k in answer_lower]
    missing = [k for k in keywords if k not in matched]
    needed = max(3, round(len(keywords) * 0.4))
    score = min(100, round(len(matched) / needed * 100)) if keywords else 0
    if len(answer.split()) < 15:
        score = min(score, 50)

    if score >= 70:
        level = "Strong"
    elif score >= 40:
        level = "Moderate"
    else:
        level = "Needs Improvement"

    return {
        "target_role": target_role,
        "question_id": question_id,
        "question": question["question"],
        "score": score,
        "level": level,
        "matched_points": matched,
        "missing_points": missing[:6],
        "feedback": (
            "Good answer. Your response covers several important points."
            if score >= 70
            else
            "Your answer contains some relevant points. Add more detail on the missing key points and a real example."
            if score >= 40
            else
            "Your answer needs more detail. Review the key points below and try again with a concrete example."
        ),
        "reference_answer": question["answer"],
    }

# ============================================================
# USER ACCOUNTS AND SESSIONS
# ============================================================

# Passwords are protected with the Python standard-library scrypt function.
# Sessions use random bearer tokens whose hashes are stored in SQLite.

SESSION_DAYS = 7


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    derived_key = hashlib.scrypt(
        password.encode("utf-8"),
        salt=salt,
        n=16384,
        r=8,
        p=1,
        dklen=32,
    )
    return "scrypt$16384$8$1$" + base64.urlsafe_b64encode(salt).decode() + "$" + base64.urlsafe_b64encode(derived_key).decode()


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        algorithm, n, r, p, salt_text, key_text = stored_hash.split("$", 5)
        if algorithm != "scrypt":
            return False
        salt = base64.urlsafe_b64decode(salt_text.encode())
        expected_key = base64.urlsafe_b64decode(key_text.encode())
        actual_key = hashlib.scrypt(
            password.encode("utf-8"),
            salt=salt,
            n=int(n),
            r=int(r),
            p=int(p),
            dklen=len(expected_key),
        )
        return secrets.compare_digest(actual_key, expected_key)
    except (ValueError, TypeError):
        return False


def create_session_token() -> str:
    return secrets.token_urlsafe(32)


def hash_session_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def get_current_user_from_request(request: Request):
    authorization = request.headers.get("Authorization", "")

    if not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Authentication required.")

    token = authorization[7:].strip()
    if not token:
        raise HTTPException(status_code=401, detail="Authentication required.")

    token_hash = hash_session_token(token)
    connection = get_database_connection()

    row = connection.execute(
        """
        SELECT users.id, users.name, users.email, users.created_at
        FROM sessions
        JOIN users ON users.id = sessions.user_id
        WHERE sessions.token_hash = ?
          AND sessions.expires_at > ?
        """,
        (token_hash, datetime.now(timezone.utc).isoformat()),
    ).fetchone()

    connection.close()

    if row is None:
        raise HTTPException(status_code=401, detail="Invalid or expired session.")

    return dict(row)


# The database connection helpers are defined in the Career History section below.
# User account tables are created by initialize_database().


@app.post("/register")
async def register_user(request: dict):
    name = str(request.get("name", "")).strip()
    email = str(request.get("email", "")).strip().lower()
    password = str(request.get("password", ""))

    if not name:
        raise HTTPException(status_code=400, detail="Name is required.")
    if not email or "@" not in email:
        raise HTTPException(status_code=400, detail="A valid email is required.")
    if len(password) < 8:
        raise HTTPException(status_code=400, detail="Password must be at least 8 characters.")

    connection = get_database_connection()
    try:
        cursor = connection.execute(
            """
            INSERT INTO users (name, email, password_hash, created_at)
            VALUES (?, ?, ?, ?)
            """,
            (
                name,
                email,
                hash_password(password),
                datetime.now(timezone.utc).isoformat(),
            ),
        )
        connection.commit()
        user_id = cursor.lastrowid
    except sqlite3.IntegrityError:
        connection.close()
        raise HTTPException(status_code=409, detail="An account with this email already exists.")

    connection.close()

    return {
        "message": "Account created successfully.",
        "user": {"id": user_id, "name": name, "email": email},
    }


@app.post("/login")
async def login_user(request: dict):
    email = str(request.get("email", "")).strip().lower()
    password = str(request.get("password", ""))

    if not email or not password:
        raise HTTPException(status_code=400, detail="Email and password are required.")

    connection = get_database_connection()
    user = connection.execute(
        "SELECT id, name, email, password_hash, created_at FROM users WHERE email = ?",
        (email,),
    ).fetchone()

    if user is None or not verify_password(password, user["password_hash"]):
        connection.close()
        raise HTTPException(status_code=401, detail="Invalid email or password.")

    token = create_session_token()
    expires_at = datetime.now(timezone.utc) + timedelta(days=SESSION_DAYS)

    connection.execute(
        """
        INSERT INTO sessions (user_id, token_hash, expires_at, created_at)
        VALUES (?, ?, ?, ?)
        """,
        (
            user["id"],
            hash_session_token(token),
            expires_at.isoformat(),
            datetime.now(timezone.utc).isoformat(),
        ),
    )
    connection.commit()
    connection.close()

    return {
        "message": "Login successful.",
        "token": token,
        "expires_at": expires_at.isoformat(),
        "user": {
            "id": user["id"],
            "name": user["name"],
            "email": user["email"],
            "created_at": user["created_at"],
        },
    }


@app.get("/me")
async def get_current_user(request: Request):
    return get_current_user_from_request(request)


@app.post("/logout")
async def logout_user(request: Request):
    authorization = request.headers.get("Authorization", "")
    if authorization.startswith("Bearer "):
        token = authorization[7:].strip()
        if token:
            connection = get_database_connection()
            connection.execute(
                "DELETE FROM sessions WHERE token_hash = ?",
                (hash_session_token(token),),
            )
            connection.commit()
            connection.close()

    return {"message": "Logged out successfully."}


# ============================================================
# CAREER HISTORY DATABASE
# ============================================================

DATABASE_FILE = str(Path(__file__).resolve().parent / "careerpilot.db")


def get_database_connection():
    connection = sqlite3.connect(DATABASE_FILE)
    connection.row_factory = sqlite3.Row
    return connection


def initialize_database():
    connection = get_database_connection()

    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
        """
    )

    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS sessions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            token_hash TEXT NOT NULL UNIQUE,
            expires_at TEXT NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        )
        """
    )

    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS career_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            resume_name TEXT,
            skills TEXT,
            career_recommendations TEXT,
            target_role TEXT,
            assessment_results TEXT,
            roadmap TEXT,
            job_recommendations TEXT,
            interview_results TEXT
        )
        """
    )

    existing_columns = {
        row["name"]
        for row in connection.execute(
            "PRAGMA table_info(career_history)"
        ).fetchall()
    }

    migration_columns = {
        "user_id": "INTEGER",
        "resume_name": "TEXT",
        "skills": "TEXT",
        "career_recommendations": "TEXT",
        "target_role": "TEXT",
        "assessment_results": "TEXT",
        "roadmap": "TEXT",
        "job_recommendations": "TEXT",
        "interview_results": "TEXT",
        "created_at": "TEXT",
    }

    for column_name, column_type in migration_columns.items():
        if column_name not in existing_columns:
            connection.execute(
                f"ALTER TABLE career_history ADD COLUMN {column_name} {column_type}"
            )

    connection.commit()
    connection.close()


initialize_database()


def get_demo_user():
    connection = get_database_connection()
    row = connection.execute("SELECT id, name, email, created_at FROM users WHERE email = ?", ("demo@careerpilot.local",)).fetchone()
    if row is None:
        now = datetime.now(timezone.utc).isoformat()
        cursor = connection.execute("INSERT INTO users (name, email, password_hash, created_at) VALUES (?, ?, ?, ?)", ("CareerPilot Demo", "demo@careerpilot.local", "demo", now))
        connection.commit()
        row = connection.execute("SELECT id, name, email, created_at FROM users WHERE id = ?", (cursor.lastrowid,)).fetchone()
    connection.close()
    return dict(row)

def get_history_user(request: Request):
    authorization = request.headers.get("Authorization", "")
    if authorization.startswith("Bearer "):
        try: return get_current_user_from_request(request)
        except HTTPException: pass
    return get_demo_user()


def _history_row(row) -> dict:
    assessments = json.loads(row["assessment_results"] or "[]")
    scores = [float(item.get("score", 0)) for item in assessments if isinstance(item, dict)]
    recommendations = json.loads(row["career_recommendations"] or "[]")
    return {
        "id": row["id"],
        "created_at": row["created_at"],
        "resume_name": row["resume_name"],
        "skills": json.loads(row["skills"] or "[]"),
        "career_recommendations": recommendations,
        "top_career_fit": recommendations[0] if recommendations else None,
        "target_role": row["target_role"],
        "assessment_results": assessments,
        "average_assessment_score": round(sum(scores) / len(scores)) if scores else None,
        "roadmap": json.loads(row["roadmap"] or "[]"),
        "job_recommendations": json.loads(row["job_recommendations"] or "[]"),
        "interview_results": json.loads(row["interview_results"] or "[]"),
    }


@app.post("/career-history")
async def save_career_history(request: Request):
    """
    Save career history permanently for the signed-in user.
    """

    current_user = get_history_user(request)
    payload = await request.json()

    resume_name = payload.get("resume_name", "")
    skills = payload.get("skills", [])
    career_recommendations = payload.get(
        "career_recommendations", []
    )
    target_role = payload.get("target_role", "")
    assessment_results = payload.get(
        "assessment_results", []
    )
    roadmap = payload.get("roadmap", [])
    job_recommendations = payload.get(
        "job_recommendations", []
    )
    interview_results = payload.get(
        "interview_results", []
    )

    connection = get_database_connection()

    cursor = connection.execute(
        """
        INSERT INTO career_history (
            user_id,
            resume_name,
            skills,
            career_recommendations,
            target_role,
            assessment_results,
            roadmap,
            job_recommendations,
            interview_results,
            created_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            current_user["id"],
            resume_name,
            json.dumps(skills),
            json.dumps(career_recommendations),
            target_role,
            json.dumps(assessment_results),
            json.dumps(roadmap),
            json.dumps(job_recommendations),
            json.dumps(interview_results),
            datetime.now(timezone.utc).isoformat(timespec="seconds"),
        ),
    )

    connection.commit()
    history_id = cursor.lastrowid
    connection.close()

    return {
        "message": "Career history saved successfully",
        "history_id": history_id,
    }


@app.get("/career-history")
async def get_career_history(request: Request):
    """
    Get all career history records.
    """

    current_user = get_history_user(request)
    connection = get_database_connection()

    rows = connection.execute(
        """
        SELECT *
        FROM career_history
        WHERE user_id = ?
        ORDER BY id DESC
        """,
        (current_user["id"],)
    ).fetchall()

    connection.close()

    history = [_history_row(row) for row in rows]

    return {
        "total_records": len(history),
        "history": history,
    }


@app.get("/career-history/{history_id}")
async def get_career_history_item(history_id: int, request: Request):
    current_user = get_history_user(request)
    connection = get_database_connection()
    row = connection.execute(
        "SELECT * FROM career_history WHERE id = ? AND user_id = ?",
        (history_id, current_user["id"]),
    ).fetchone()
    connection.close()

    if row is None:
        raise HTTPException(status_code=404, detail="Career history record not found.")

    return _history_row(row)


@app.delete("/career-history/{history_id}")
async def delete_career_history(history_id: int, request: Request):
    current_user = get_history_user(request)
    connection = get_database_connection()
    cursor = connection.execute(
        "DELETE FROM career_history WHERE id = ? AND user_id = ?",
        (history_id, current_user["id"]),
    )
    connection.commit()
    connection.close()

    if cursor.rowcount == 0:
        raise HTTPException(status_code=404, detail="Career history record not found.")

    return {"message": "Career history deleted successfully", "history_id": history_id}


# ============================================================
# CAREER TAXONOMY / CATEGORY-BASED JOB BROWSING
# ============================================================

def _load_dataset(filename: str, default):
    try:
        return json.loads((DATASET_DIR / filename).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return default


@app.get("/assessment-skills")
def assessment_skills():
    """Return every skill that has an assessment (all detectable resume skills)."""
    details = []
    for name in skill_bank.all_skills():
        canonical, bank = get_skill_question_bank(name)
        if canonical:
            overview = skill_bank.skill_overview(canonical)
            details.append({"skill": canonical, "category": overview["category"], "question_count": len(bank)})
    return {"skills": [item["skill"] for item in details], "details": details}


@app.get("/career-categories")
def career_categories():
    categories = _load_dataset("job_categories.json", [])
    return {"total_categories": len(categories), "categories": categories}


@app.get("/career-roles")
def career_roles(category: str | None = None, search: str | None = None):
    roles = _load_dataset("job_roles.json", [])
    if category:
        roles = [role for role in roles if role.get("category", "").casefold() == category.casefold()]
    if search:
        needle = search.strip().casefold()
        roles = [role for role in roles if needle in role.get("title", "").casefold() or needle in role.get("category", "").casefold()]
    return {"total_roles": len(roles), "roles": roles}


@app.get("/career-role/{role_title:path}")
def career_role_detail(role_title: str):
    roles = _load_dataset("job_roles.json", [])
    for role in roles:
        if role.get("title", "").casefold() == role_title.strip().casefold():
            return role
    raise HTTPException(status_code=404, detail="Career role was not found in the dataset.")


@app.post("/browse-jobs")
def browse_jobs(request: dict):
    """Browse role profiles and skill-matched sample previews; no fake live vacancies are claimed."""
    roles = _load_dataset("job_roles.json", [])
    category = str(request.get("category") or "").strip()
    target_role = str(request.get("target_role") or "").strip()
    experience = str(request.get("experience") or "Any experience").strip()
    user_skills = {str(skill).strip().casefold() for skill in request.get("skills", []) if str(skill).strip()}

    if category:
        roles = [role for role in roles if role.get("category", "").casefold() == category.casefold()]
    if target_role:
        roles = [role for role in roles if role.get("title", "").casefold() == target_role.casefold()]
    if experience and experience != "Any experience":
        # Role taxonomy supports these experience labels. Keep fresher-friendly roles available;
        # the filter expresses the candidate's preference, not a claim about a live vacancy.
        if experience == "Fresher":
            roles = [role for role in roles if "Fresher" in role.get("levels", [])]
        elif experience == "0–2 years":
            roles = [role for role in roles if "0–2 years" in role.get("levels", [])]
        elif experience == "3–5 years":
            roles = [role for role in roles if "3–5 years" in role.get("levels", [])]
        elif experience == "5+ years":
            roles = [role for role in roles if "5+ years" in role.get("levels", [])]

    results = []
    for role in roles:
        required = role.get("skills", [])
        matched = [skill for skill in required if skill_bank.skill_satisfied(skill, user_skills)]
        missing = [skill for skill in required if skill not in matched]
        score = round(len(matched) / len(required) * 100) if required else 0
        results.append({**role, "matched_skills": matched, "missing_skills": missing, "match_percentage": score})
    results.sort(key=lambda item: (item["match_percentage"], item["title"]), reverse=True)

    if target_role:
        return {
            "mode": "role_detail",
            "notice": "Career role preview only. Live job listings are not connected yet; this is not a verified vacancy.",
            "total_roles": len(results),
            "roles": results,
            "experience_filter": experience,
        }
    return {
        "mode": "role_browse",
        "notice": "These are career role matches from the CareerPilot dataset, not live job vacancies.",
        "total_roles": len(results),
        "roles": results[:1000],
        "experience_filter": experience,
    }
