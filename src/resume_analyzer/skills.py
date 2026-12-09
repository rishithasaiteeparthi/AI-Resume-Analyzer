"""Skill taxonomy and keyword helpers.

Each canonical skill maps to the aliases that should count as a match.
Extend ``SKILLS`` to cover your own domain.
"""

from __future__ import annotations

import re
from functools import lru_cache

SKILLS: dict[str, tuple[str, ...]] = {
    "python": ("python", "python3"),
    "java": ("java",),
    "javascript": ("javascript", "js", "ecmascript"),
    "typescript": ("typescript", "ts"),
    "c++": ("c++",),
    "c#": ("c#", "csharp"),
    "go": ("golang",),
    "rust": ("rust",),
    "sql": ("sql", "postgresql", "postgres", "mysql", "sqlite"),
    "nosql": ("nosql", "mongodb", "dynamodb", "cassandra"),
    "react": ("react", "react.js", "reactjs"),
    "angular": ("angular", "angularjs"),
    "vue": ("vue", "vue.js", "vuejs"),
    "node.js": ("node.js", "nodejs", "node"),
    "django": ("django",),
    "flask": ("flask",),
    "fastapi": ("fastapi",),
    "spring": ("spring", "spring boot"),
    "html": ("html", "html5"),
    "css": ("css", "css3", "sass", "scss"),
    "rest api": ("rest", "restful", "rest api", "rest apis"),
    "graphql": ("graphql",),
    "docker": ("docker",),
    "kubernetes": ("kubernetes", "k8s"),
    "aws": ("aws", "amazon web services", "ec2", "s3", "lambda"),
    "azure": ("azure",),
    "gcp": ("gcp", "google cloud"),
    "terraform": ("terraform",),
    "ci/cd": ("ci/cd", "cicd", "jenkins", "github actions", "gitlab ci"),
    "git": ("git", "github", "gitlab", "bitbucket"),
    "linux": ("linux", "unix", "bash", "shell scripting"),
    "machine learning": ("machine learning", "ml", "scikit-learn", "sklearn"),
    "deep learning": ("deep learning", "pytorch", "tensorflow", "keras"),
    "nlp": ("nlp", "natural language processing"),
    "data analysis": ("data analysis", "pandas", "numpy", "data analytics"),
    "data visualization": ("tableau", "power bi", "matplotlib", "data visualization"),
    "spark": ("spark", "pyspark"),
    "kafka": ("kafka",),
    "agile": ("agile", "scrum", "kanban"),
    "testing": ("unit testing", "pytest", "junit", "tdd", "test automation", "testing"),
    "microservices": ("microservices", "microservice"),
    "leadership": ("leadership", "mentoring", "team lead", "led a team"),
    "communication": ("communication", "stakeholder management", "presentation skills"),
}

STOPWORDS = frozenset(
    """a an and are as at be by for from has have in is it its of on or that the this to was
    were will with you your we our they their i me my not but if than then so such can may
    must should would could about across after all also any been being both do does each
    experience years year work working ability strong including etc using use new role team
    looking join responsibilities requirements preferred required plus""".split()
)


@lru_cache(maxsize=None)
def _alias_pattern(alias: str) -> re.Pattern[str]:
    # Lookarounds (not \b) so aliases like "c++", "c#" and "node.js" match correctly.
    return re.compile(rf"(?<![\w+#.]){re.escape(alias)}(?![\w+#]|\.\w)", re.IGNORECASE)


def extract_skills(text: str) -> list[str]:
    """Return the sorted canonical skills mentioned in ``text``."""
    return sorted(
        skill
        for skill, aliases in SKILLS.items()
        if any(_alias_pattern(a).search(text) for a in aliases)
    )


def extract_keywords(text: str) -> set[str]:
    """Return meaningful lowercase tokens (length >= 3, no stopwords)."""
    tokens = re.findall(r"[a-zA-Z][a-zA-Z+#.\-]{2,}", text.lower())
    return {t.strip(".-") for t in tokens if t.strip(".-") not in STOPWORDS and len(t) >= 3}
