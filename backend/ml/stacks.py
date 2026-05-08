from typing import TypedDict


class StackProfile(TypedDict):
    id: str
    name: str
    icon: str
    keywords: list[str]
    news_keywords: list[str]
    languages: list[str]
    seed_survival: float
    description: str
    color: str


STACK_PROFILES: dict[str, StackProfile] = {
    "android": {
        "id": "android",
        "name": "Android Developer",
        "icon": "📱",
        "keywords": ["Kotlin", "Android", "Jetpack Compose", "Android SDK", "Android Studio"],
        "news_keywords": [
            "Android developer India", "Kotlin jobs India", "Android development layoffs",
            "mobile developer India", "Android hiring India"
        ],
        "languages": ["Kotlin", "Java"],
        "seed_survival": 65.0,
        "description": "Native Android with Kotlin/Jetpack Compose",
        "color": "#3DDC84",
    },
    "ios": {
        "id": "ios",
        "name": "iOS Developer",
        "icon": "🍎",
        "keywords": ["Swift", "SwiftUI", "Xcode", "iOS", "UIKit"],
        "news_keywords": [
            "iOS developer India", "Swift developer jobs India", "iOS development India",
            "Apple developer India", "iOS hiring"
        ],
        "languages": ["Swift", "Objective-C"],
        "seed_survival": 68.0,
        "description": "Native iOS with Swift/SwiftUI",
        "color": "#007AFF",
    },
    "java-spring": {
        "id": "java-spring",
        "name": "Backend — Java/Spring",
        "icon": "☕",
        "keywords": ["Java", "Spring Boot", "Spring", "Microservices", "Hibernate", "Maven"],
        "news_keywords": [
            "Java developer India", "Spring Boot jobs India", "Java backend India",
            "Java layoffs India", "Spring developer hiring India"
        ],
        "languages": ["Java"],
        "seed_survival": 75.0,
        "description": "Enterprise backend with Java Spring Boot",
        "color": "#F89820",
    },
    "dotnet": {
        "id": "dotnet",
        "name": "Backend — C#/.NET",
        "icon": "🔷",
        "keywords": ["C#", ".NET", "ASP.NET Core", "dotnet", "Entity Framework", "Azure"],
        "news_keywords": [
            "C# developer India", ".NET developer India", "ASP.NET jobs India",
            "dotnet layoffs India", ".NET hiring India"
        ],
        "languages": ["C#"],
        "seed_survival": 70.0,
        "description": "Microsoft stack with C# and ASP.NET Core",
        "color": "#512BD4",
    },
    "react-frontend": {
        "id": "react-frontend",
        "name": "Frontend — React",
        "icon": "⚛️",
        "keywords": ["React", "Next.js", "TypeScript", "JavaScript", "Redux", "Tailwind"],
        "news_keywords": [
            "React developer India", "Next.js jobs India", "frontend developer India",
            "JavaScript developer layoffs India", "React hiring India"
        ],
        "languages": ["TypeScript", "JavaScript"],
        "seed_survival": 80.0,
        "description": "Modern frontend with React/Next.js/TypeScript",
        "color": "#61DAFB",
    },
    "ml-engineer": {
        "id": "ml-engineer",
        "name": "ML/AI Engineer",
        "icon": "🤖",
        "keywords": ["Python", "PyTorch", "TensorFlow", "Machine Learning", "LLM", "GenAI", "Deep Learning"],
        "news_keywords": [
            "AI engineer India", "ML engineer jobs India", "machine learning India",
            "GenAI developer India", "LLM engineer hiring India"
        ],
        "languages": ["Python", "Jupyter Notebook"],
        "seed_survival": 92.0,
        "description": "AI/ML with Python, PyTorch, LLMs",
        "color": "#FF6B6B",
    },
}


def get_stack(stack_id: str) -> StackProfile | None:
    return STACK_PROFILES.get(stack_id)


def all_stacks() -> list[StackProfile]:
    return list(STACK_PROFILES.values())
