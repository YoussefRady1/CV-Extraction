"""Job profiles.

Each role has:
  description — a sentence used for semantic similarity against the CV
  core        — skills that really define the role (weighted heavier)
  nice        — supporting skills

Adding a new role = adding a dict entry. No retraining needed.
"""

JOBS: dict[str, dict] = {
    "AI Engineer": {
        "description": (
            "Machine learning and AI engineer building, training and deploying models. "
            "Deep learning, neural networks, natural language processing, computer vision, "
            "large language models, model evaluation, data pipelines and MLOps."
        ),
        "core": ["python", "machine learning", "deep learning", "pytorch", "tensorflow",
                 "nlp", "neural network", "scikit-learn", "transformers"],
        "nice": ["pandas", "numpy", "keras", "opencv", "hugging face", "llm", "mlops",
                 "computer vision", "data science", "jupyter", "sql", "docker"],
    },
    "DevOps Engineer": {
        "description": (
            "DevOps and site reliability engineer automating build, deployment and "
            "infrastructure. Containers, orchestration, infrastructure as code, CI/CD "
            "pipelines, cloud platforms, monitoring, logging and Linux administration."
        ),
        "core": ["docker", "kubernetes", "ci/cd", "terraform", "jenkins", "linux",
                 "aws", "ansible"],
        "nice": ["azure", "gcp", "bash", "git", "prometheus", "grafana", "helm",
                 "nginx", "github actions", "gitlab", "monitoring", "python"],
    },
    "Backend Developer": {
        "description": (
            "Backend software engineer building server-side applications, REST and "
            "GraphQL APIs, databases, authentication and business logic at scale."
        ),
        "core": ["node.js", "express", "api", "sql", "mongodb", "backend", "rest"],
        "nice": ["python", "django", "flask", "java", "spring", "postgresql", "redis",
                 "microservices", "graphql", "typescript", "docker"],
    },
    "Frontend Developer": {
        "description": (
            "Frontend web developer building responsive user interfaces with modern "
            "JavaScript frameworks, component design, state management and accessibility."
        ),
        "core": ["react", "javascript", "html", "css", "frontend", "typescript"],
        "nice": ["next.js", "vue", "angular", "tailwind", "redux", "figma", "sass",
                 "responsive design", "webpack", "ui/ux"],
    },
    "Data Analyst": {
        "description": (
            "Data analyst turning raw data into business insight through SQL queries, "
            "dashboards, statistical analysis, reporting and data visualization."
        ),
        "core": ["sql", "excel", "power bi", "tableau", "data analysis", "statistics"],
        "nice": ["python", "pandas", "visualization", "dashboard", "reporting",
                 "a/b testing", "looker", "etl", "numpy"],
    },
    "Marketing": {
        "description": (
            "Marketing specialist running campaigns, brand strategy, content, social "
            "media, SEO, paid advertising, email marketing and performance analytics."
        ),
        "core": ["seo", "social media", "content marketing", "google ads", "campaign",
                 "branding"],
        "nice": ["copywriting", "email marketing", "google analytics", "sem", "crm",
                 "market research", "hubspot", "influencer", "canva", "meta ads"],
    },
    "HR Specialist": {
        "description": (
            "Human resources professional handling recruitment, onboarding, employee "
            "relations, payroll, performance reviews and talent development."
        ),
        "core": ["recruitment", "onboarding", "hr", "talent acquisition", "payroll"],
        "nice": ["employee relations", "performance management", "training",
                 "interviewing", "hris", "compensation", "labor law"],
    },
    "Graphic Designer": {
        "description": (
            "Graphic and visual designer producing brand identity, layouts, typography, "
            "illustration and marketing assets for print and digital."
        ),
        "core": ["photoshop", "illustrator", "figma", "graphic design", "typography"],
        "nice": ["indesign", "after effects", "branding", "ui/ux", "adobe xd",
                 "illustration", "motion graphics", "layout"],
    },
}


def all_skills() -> list[str]:
    """Flat vocabulary used by the keyword extractor."""
    terms: set[str] = set()
    for spec in JOBS.values():
        terms.update(spec["core"])
        terms.update(spec["nice"])
    return sorted(terms)
