"""Database seed helpers including skill aliases."""

from sqlalchemy.orm import Session
from backend.app.models.skill_alias import SkillAlias
from backend.app.core.logging import logger

SEED_SKILL_ALIASES = {
    # AI / ML / Data Science
    "ml": "machine learning",
    "machine learning": "machine learning",
    "ai": "artificial intelligence",
    "artificial intelligence": "artificial intelligence",
    "dl": "deep learning",
    "deep learning": "deep learning",
    "nlp": "natural language processing",
    "natural language processing": "natural language processing",
    "cv": "computer vision",
    "computer vision": "computer vision",
    "ds": "data science",
    "data science": "data science",
    "tf": "tensorflow",
    "tensorflow": "tensorflow",
    "torch": "pytorch",
    "pytorch": "pytorch",
    "sklearn": "scikit-learn",
    "scikit-learn": "scikit-learn",
    "scikit learn": "scikit-learn",
    "pandas": "pandas",
    "numpy": "numpy",
    "scipy": "scipy",
    "pyspark": "pyspark",
    "spark": "apache spark",
    "apache spark": "apache spark",
    "hadoop": "apache hadoop",
    "airflow": "apache airflow",
    "apache airflow": "apache airflow",
    "bigquery": "google bigquery",
    "tableau": "tableau",
    "power bi": "powerbi",
    "powerbi": "powerbi",
    "power-bi": "powerbi",
    "dbt": "dbt",
    "llm": "large language models",
    "llms": "large language models",
    "genai": "generative ai",
    "generative ai": "generative ai",

    # Programming Languages
    "python": "python",
    "py": "python",
    "python3": "python",
    "js": "javascript",
    "javascript": "javascript",
    "ts": "typescript",
    "typescript": "typescript",
    "golang": "go",
    "go": "go",
    "c#": "c#",
    "c sharp": "c#",
    "c++": "c++",
    "cpp": "c++",
    "rust": "rust",
    "ruby": "ruby",
    "php": "php",
    "java": "java",
    "kotlin": "kotlin",
    "swift": "swift",
    "scala": "scala",
    "r": "r",

    # Web & Frontend
    "react": "react",
    "reactjs": "react",
    "react.js": "react",
    "angular": "angular",
    "angularjs": "angular",
    "vue": "vue",
    "vuejs": "vue",
    "vue.js": "vue",
    "next": "next.js",
    "nextjs": "next.js",
    "next.js": "next.js",
    "nuxt": "nuxt.js",
    "nuxtjs": "nuxt.js",
    "svelte": "svelte",
    "html": "html5",
    "html5": "html5",
    "css": "css3",
    "css3": "css3",
    "tailwind": "tailwindcss",
    "tailwindcss": "tailwindcss",
    "sass": "sass",
    "bootstrap": "bootstrap",

    # Backend & Frameworks
    "node": "node.js",
    "nodejs": "node.js",
    "node.js": "node.js",
    "express": "express.js",
    "expressjs": "express.js",
    "django": "django",
    "drf": "django rest framework",
    "flask": "flask",
    "fastapi": "fastapi",
    "fast-api": "fastapi",
    "spring": "spring framework",
    "spring boot": "spring boot",
    "springboot": "spring boot",
    "dotnet": ".net",
    ".net": ".net",
    "asp.net": "asp.net",
    "graphql": "graphql",
    "rest": "restful api",
    "rest api": "restful api",
    "restful": "restful api",
    "grpc": "grpc",

    # Databases
    "sql": "sql",
    "mysql": "mysql",
    "postgres": "postgresql",
    "postgresql": "postgresql",
    "psql": "postgresql",
    "sqlite": "sqlite",
    "mongodb": "mongodb",
    "mongo": "mongodb",
    "redis": "redis",
    "elasticsearch": "elasticsearch",
    "cassandra": "apache cassandra",

    # DevOps, Cloud & Tools
    "docker": "docker",
    "k8s": "kubernetes",
    "kubernetes": "kubernetes",
    "terraform": "terraform",
    "ansible": "ansible",
    "ci/cd": "ci/cd",
    "cicd": "ci/cd",
    "git": "git",
    "github": "github",
    "gitlab": "gitlab",
    "aws": "amazon web services",
    "amazon web services": "amazon web services",
    "gcp": "google cloud platform",
    "google cloud platform": "google cloud platform",
    "azure": "microsoft azure",
    "microsoft azure": "microsoft azure",
    "linux": "linux",
    "bash": "bash scripting",
    "shell": "shell scripting",

    # Testing & QA
    "qa": "quality assurance",
    "quality assurance": "quality assurance",
    "pytest": "pytest",
    "unittest": "unittest",
    "jest": "jest",
    "cypress": "cypress",
    "selenium": "selenium",
    "playwright": "playwright",

    # Business, Agile & Product
    "agile": "agile",
    "scrum": "scrum",
    "kanban": "kanban",
    "jira": "jira",
    "confluence": "confluence",
    "figma": "figma",
}


def seed_skill_aliases(db: Session) -> int:
    """Seeds skill aliases into the database if not already present."""
    count = 0
    for alias, canonical in SEED_SKILL_ALIASES.items():
        existing = db.query(SkillAlias).filter(SkillAlias.alias == alias).first()
        if not existing:
            db.add(SkillAlias(alias=alias, canonical=canonical))
            count += 1
    if count > 0:
        db.commit()
        logger.info(f"Seeded {count} skill aliases.")
    return count
