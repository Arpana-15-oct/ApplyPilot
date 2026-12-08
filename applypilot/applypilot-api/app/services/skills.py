"""Skill vocabulary and matching.

A skill has one display name and a few spellings. `find_skills(text)` returns the display names
found in a text. IMPLIES says "if you have X you also have Y" (PostgreSQL means you know SQL).
FAMILIES groups similar tools, so a missing tool can be flagged as "similar to what you list".
"""
import re

# display name -> spellings (lowercase). Matching ignores case and respects word edges.
SKILLS: dict[str, list[str]] = {
    # languages
    "Python": ["python", "python3"],
    "Java": ["java"],
    "JavaScript": ["javascript", "js", "ecmascript", "es6"],
    "TypeScript": ["typescript", "ts"],
    "C++": ["c++", "cpp"],
    "C#": ["c#", "csharp"],
    "C": ["c programming", "c language"],
    "Go": ["golang", "go language"],
    "Rust": ["rust"],
    "Kotlin": ["kotlin"],
    "Swift": ["swift"],
    "PHP": ["php"],
    "Ruby": ["ruby"],
    "Scala": ["scala"],
    "R": ["r programming", "r language"],
    "MATLAB": ["matlab"],
    "Bash": ["bash", "shell scripting", "shell script"],
    "HTML": ["html", "html5"],
    "CSS": ["css", "css3"],
    "SQL": ["sql", "t-sql", "pl/sql"],
    # frontend
    "React": ["react", "reactjs", "react.js"],
    "Next.js": ["next.js", "nextjs"],
    "Vue": ["vue", "vuejs", "vue.js"],
    "Angular": ["angular", "angularjs"],
    "Svelte": ["svelte"],
    "Redux": ["redux"],
    "Tailwind CSS": ["tailwind", "tailwindcss", "tailwind css"],
    "Bootstrap": ["bootstrap"],
    "Responsive Design": ["responsive design", "responsive web", "responsive layouts"],
    # backend
    "Node.js": ["node.js", "nodejs", "node js"],
    "Express": ["express", "express.js", "expressjs"],
    "Django": ["django"],
    "Flask": ["flask"],
    "FastAPI": ["fastapi"],
    "Spring Boot": ["spring boot", "springboot", "spring framework"],
    ".NET": [".net", "dotnet", "asp.net"],
    "Laravel": ["laravel"],
    "Ruby on Rails": ["ruby on rails", "rails"],
    "GraphQL": ["graphql"],
    "REST APIs": ["rest api", "rest apis", "restful", "rest", "restful api", "restful apis"],
    "gRPC": ["grpc"],
    "Microservices": ["microservices", "microservice"],
    # data stores
    "PostgreSQL": ["postgresql", "postgres"],
    "MySQL": ["mysql", "mariadb"],
    "SQLite": ["sqlite"],
    "SQL Server": ["sql server", "mssql"],
    "Oracle": ["oracle db", "oracle database"],
    "MongoDB": ["mongodb", "mongo"],
    "Redis": ["redis"],
    "DynamoDB": ["dynamodb"],
    "Elasticsearch": ["elasticsearch", "opensearch"],
    "Cassandra": ["cassandra"],
    "Firebase": ["firebase", "firestore"],
    "Kafka": ["kafka"],
    "RabbitMQ": ["rabbitmq"],
    # cloud / devops
    "AWS": ["aws", "amazon web services", "ec2", "s3", "lambda"],
    "GCP": ["gcp", "google cloud"],
    "Azure": ["azure"],
    "Docker": ["docker", "containerization", "containers"],
    "Kubernetes": ["kubernetes", "k8s"],
    "Terraform": ["terraform"],
    "Ansible": ["ansible"],
    "Linux": ["linux", "unix"],
    "CI/CD": ["ci/cd", "ci cd", "cicd", "continuous integration", "continuous delivery", "continuous deployment"],
    "GitHub Actions": ["github actions"],
    "Jenkins": ["jenkins"],
    "GitLab CI": ["gitlab ci", "gitlab-ci"],
    "Nginx": ["nginx"],
    "Git": ["git", "github", "gitlab", "bitbucket"],
    "Version Control": ["version control"],
    "Monitoring": ["monitoring", "observability", "prometheus", "grafana"],
    # data / ml
    "Machine Learning": ["machine learning", "ml"],
    "Deep Learning": ["deep learning", "neural networks", "neural network"],
    "NLP": ["nlp", "natural language processing"],
    "Computer Vision": ["computer vision", "opencv"],
    "PyTorch": ["pytorch"],
    "TensorFlow": ["tensorflow", "keras"],
    "scikit-learn": ["scikit-learn", "sklearn", "scikit learn"],
    "Pandas": ["pandas"],
    "NumPy": ["numpy"],
    "Data Analysis": ["data analysis", "data analytics", "analyzing data", "analysing data"],
    "Data Visualization": ["data visualization", "data visualisation", "tableau", "power bi", "powerbi"],
    "Excel": ["excel", "microsoft excel", "google sheets", "spreadsheets"],
    "Spark": ["spark", "pyspark"],
    "Hadoop": ["hadoop"],
    "Airflow": ["airflow"],
    "ETL": ["etl", "data pipelines", "data pipeline"],
    "Statistics": ["statistics", "statistical"],
    "LLMs": ["llm", "llms", "large language models", "generative ai", "genai"],
    # mobile
    "Android": ["android"],
    "iOS": ["ios"],
    "React Native": ["react native"],
    "Flutter": ["flutter"],
    # practice
    "Unit Testing": ["unit testing", "unit tests", "pytest", "jest", "junit", "unittest", "test-driven", "tdd"],
    "Test Automation": ["test automation", "selenium", "cypress", "playwright"],
    "Agile": ["agile", "scrum", "kanban"],
    "Data Structures": ["data structures", "algorithms", "dsa"],
    "Object-Oriented Programming": ["oop", "object-oriented", "object oriented"],
    "System Design": ["system design", "distributed systems", "scalable systems"],
    "Debugging": ["debugging", "troubleshooting"],
    "Code Review": ["code review", "code reviews", "pull requests"],
    "API Design": ["api design"],
    "Security": ["application security", "cybersecurity", "owasp", "authentication", "oauth", "jwt"],
    "Cloud": ["cloud computing", "cloud"],
    "Figma": ["figma"],
    "UI/UX": ["ui/ux", "ux design", "ui design", "user experience"],
    "Jira": ["jira"],
    # work skills
    "Communication": ["communication skills", "communication", "written communication", "verbal communication"],
    "Teamwork": ["teamwork", "team player", "collaboration", "collaborate", "cross-functional"],
    "Leadership": ["leadership", "led a team", "team lead", "mentoring", "mentored"],
    "Problem Solving": ["problem solving", "problem-solving"],
    "Project Management": ["project management", "stakeholder management"],
    "Technical Writing": ["technical writing", "documentation"],
}

# If you list the key, you also have everything in the value.
IMPLIES: dict[str, list[str]] = {
    "PostgreSQL": ["SQL"], "MySQL": ["SQL"], "SQLite": ["SQL"], "SQL Server": ["SQL"], "Oracle": ["SQL"],
    "React": ["JavaScript", "HTML", "CSS"], "Next.js": ["React", "JavaScript"], "Vue": ["JavaScript"],
    "Angular": ["TypeScript", "JavaScript"], "Svelte": ["JavaScript"], "Redux": ["JavaScript"],
    "TypeScript": ["JavaScript"], "Node.js": ["JavaScript"], "Express": ["Node.js", "JavaScript"],
    "React Native": ["React", "JavaScript"],
    "Django": ["Python"], "Flask": ["Python"], "FastAPI": ["Python"],
    "Pandas": ["Python"], "NumPy": ["Python"], "scikit-learn": ["Python", "Machine Learning"],
    "PyTorch": ["Python", "Machine Learning", "Deep Learning"],
    "TensorFlow": ["Python", "Machine Learning", "Deep Learning"],
    "Deep Learning": ["Machine Learning"], "NLP": ["Machine Learning"], "Computer Vision": ["Machine Learning"],
    "LLMs": ["Machine Learning"],
    "Spring Boot": ["Java"], "Kotlin": ["Java"],
    "GitHub Actions": ["CI/CD", "Git"], "Jenkins": ["CI/CD"], "GitLab CI": ["CI/CD", "Git"],
    "AWS": ["Cloud"], "GCP": ["Cloud"], "Azure": ["Cloud"],
    "Kubernetes": ["Docker"], "Terraform": ["Cloud"],
    "Git": ["Version Control"],
    "Tailwind CSS": ["CSS"], "Bootstrap": ["CSS"],
    "Test Automation": ["Unit Testing"],
}

# Tools that sit close together. A gap in the same family as a listed skill gets a gentle suggestion.
FAMILIES: list[set[str]] = [
    {"React", "Vue", "Angular", "Svelte", "Next.js"},
    {"Django", "Flask", "FastAPI"},
    {"Spring Boot", "Django", "Flask", "FastAPI", "Express", ".NET", "Laravel", "Ruby on Rails"},
    {"PostgreSQL", "MySQL", "SQLite", "SQL Server", "Oracle"},
    {"MongoDB", "Redis", "DynamoDB", "Cassandra", "Firebase", "Elasticsearch"},
    {"AWS", "GCP", "Azure"},
    {"Docker", "Kubernetes"},
    {"GitHub Actions", "Jenkins", "GitLab CI"},
    {"PyTorch", "TensorFlow", "scikit-learn"},
    {"Kafka", "RabbitMQ"},
    {"JavaScript", "TypeScript"},
    {"Java", "Kotlin", "C#", "Scala"},
    {"Android", "iOS", "Flutter", "React Native"},
    {"Terraform", "Ansible"},
    {"Spark", "Hadoop", "Airflow", "ETL"},
    {"Data Visualization", "Excel", "Data Analysis"},
]

# A gap skill with no listed tool can still be backed by what a bullet already describes.
# If the words below show up in one of your bullets, the skill can be worded in truthfully.
EVIDENCE: dict[str, list[str]] = {
    "REST APIs": ["api", "apis", "endpoint", "endpoints"],
    "Unit Testing": ["tests", "testing", "coverage"],
    "CI/CD": ["pipeline", "pipelines", "deployed", "deployment", "automated builds"],
    "Agile": ["sprint", "sprints", "standup", "stand-up", "backlog"],
    "Microservices": ["services", "service-oriented"],
    "Data Structures": ["algorithm", "algorithms", "leetcode", "optimized", "optimised"],
    "Version Control": ["pull request", "pull requests", "merge", "branch", "branches"],
    "Debugging": ["fixed", "resolved", "bug", "bugs", "issues"],
    "Teamwork": ["team", "teammates", "collaborated", "pair", "pairing"],
    "Communication": ["presented", "documented", "demo", "demoed", "stakeholders"],
    "Responsive Design": ["responsive", "mobile", "css", "layout", "layouts"],
    "Data Analysis": ["analysis", "analyzed", "analysed", "insights", "dashboard", "dashboards"],
    "Machine Learning": ["model", "models", "classifier", "regression", "trained"],
    "API Design": ["api", "apis", "endpoints"],
    "Object-Oriented Programming": ["class", "classes", "inheritance"],
    "Code Review": ["reviewed", "review"],
    "Technical Writing": ["documented", "documentation", "readme", "wiki"],
    "Problem Solving": ["solved", "resolved", "optimized", "optimised", "reduced"],
    "Project Management": ["coordinated", "planned", "roadmap", "milestones"],
    "System Design": ["architecture", "architected", "scalable", "designed"],
    "Test Automation": ["automated tests", "end-to-end", "e2e"],
    "Monitoring": ["alerts", "logging", "metrics", "dashboards"],
}

# Tools that, sitting in the same bullet, back the skill up. Counts like an evidence word.
EVIDENCE_TOOLS: dict[str, set[str]] = {
    "REST APIs": {"Flask", "FastAPI", "Django", "Express", "Spring Boot", "Node.js", "GraphQL"},
    "API Design": {"Flask", "FastAPI", "Django", "Express", "Spring Boot", "Node.js"},
    "CI/CD": {"GitHub Actions", "Jenkins", "GitLab CI", "Docker"},
    "Agile": {"Jira"},
    "Microservices": {"Kafka", "gRPC", "Docker", "Kubernetes", "RabbitMQ"},
    "Data Analysis": {"Pandas", "Excel", "Data Visualization", "SQL", "NumPy"},
    "Machine Learning": {"PyTorch", "TensorFlow", "scikit-learn"},
    "Test Automation": {"Unit Testing"},
    "Monitoring": {"AWS", "Linux"},
    "Responsive Design": {"CSS", "Tailwind CSS", "Bootstrap", "HTML"},
    "Version Control": {"Git", "GitHub Actions"},
    "System Design": {"Kafka", "Redis", "Kubernetes"},
}

# JD phrases that mean "you must already hold this" rather than "you should know this".
CERT_PATTERNS = [
    r"aws certified[\w\s-]{0,30}", r"azure (?:certified|certification)[\w\s-]{0,30}", r"google cloud certified[\w\s-]{0,30}",
    r"\bpmp\b", r"\bcissp\b", r"\bcka\b", r"\bckad\b", r"scrum master", r"\bcsm\b", r"\bcpa\b", r"\bcfa\b",
    r"security\+", r"\bceh\b", r"six sigma[\w\s-]{0,20}",
]

_ALIAS_INDEX: list[tuple[str, re.Pattern]] = []


# Names that are also everyday words. They only count when written the usual way (capitalised),
# and the one-letter languages only count with a word like "programming" next to them.
_BARE_NAME_CAPITALISED = {"Express", "Swift", "Spark", "Rust", "Ruby", "Excel", "Oracle", "Flask", "Scala"}
_NEVER_BARE = {"Go", "R", "C"}


def _compile() -> None:
    for name, aliases in SKILLS.items():
        spelled = {a for a in aliases if a != name.lower() or name not in (_BARE_NAME_CAPITALISED | _NEVER_BARE)}
        if name not in _NEVER_BARE | _BARE_NAME_CAPITALISED:
            spelled.add(name.lower())
        parts = sorted((re.escape(a) for a in spelled), key=len, reverse=True)
        alt = "(?i:" + "|".join(parts) + ")" if parts else ""
        if name in _BARE_NAME_CAPITALISED:
            alt = (alt + "|" if alt else "") + re.escape(name)
        pattern = r"(?<![A-Za-z0-9+#])(?:" + alt + r")(?![A-Za-z0-9+#])"
        _ALIAS_INDEX.append((name, re.compile(pattern)))


_compile()


def find_skills(text: str) -> set[str]:
    return {name for name, _ in find_spans(text)}


def find_spans(text: str) -> list[tuple[str, tuple[int, int]]]:
    """[(skill, (start, end))] for every occurrence, in order of position."""
    found: list[tuple[str, tuple[int, int]]] = []
    for name, rx in _ALIAS_INDEX:
        for m in rx.finditer(text):
            found.append((name, m.span()))
    found.sort(key=lambda x: (x[1][0], -(x[1][1] - x[1][0])))
    # drop overlaps, keep the longest at each spot
    result, last_end = [], -1
    for name, (a, b) in found:
        if a >= last_end:
            result.append((name, (a, b)))
            last_end = b
    return result


def expand(skills: set[str]) -> set[str]:
    """Add what each listed skill implies (PostgreSQL -> SQL), following chains."""
    out = set(skills)
    stack = list(skills)
    while stack:
        s = stack.pop()
        for implied in IMPLIES.get(s, []):
            if implied not in out:
                out.add(implied)
                stack.append(implied)
    return out


def related_in(skill: str, have: set[str]) -> str | None:
    """A skill you list that sits in the same family as `skill`."""
    for fam in FAMILIES:
        if skill in fam:
            for h in sorted(have):
                if h in fam and h != skill:
                    return h
    return None
