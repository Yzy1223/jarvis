"""
J.A.R.V.I.S. - Just A Rather Very Intelligent System
带终身学习机制的多智能体协作系统
"""

from setuptools import setup, find_packages
from pathlib import Path

# 读取 README.md
this_directory = Path(__file__).parent
long_description = (this_directory / "README.md").read_text(encoding="utf-8")

# 读取 requirements.txt
requirements = []
with open("requirements.txt", "r", encoding="utf-8") as f:
    for line in f:
        line = line.strip()
        if line and not line.startswith("#"):
            requirements.append(line)

setup(
    name="jarvis-agent",
    version="2.1.0",
    author="J.A.R.V.I.S. Contributors",
    author_email="your-email@example.com",
    description="带终身学习机制的多智能体协作系统",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/your-username/jarvis",
    project_urls={
        "Bug Tracker": "https://github.com/your-username/jarvis/issues",
        "Documentation": "https://github.com/your-username/jarvis#readme",
        "Source Code": "https://github.com/your-username/jarvis",
    },
    packages=find_packages(exclude=["tests", "tests.*"]),
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Developers",
        "Topic :: Software Development :: Libraries :: Python Modules",
        "Topic :: Scientific/Engineering :: Artificial Intelligence",
        "License :: OSI Approved :: Apache Software License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Operating System :: OS Independent",
    ],
    python_requires=">=3.10",
    install_requires=requirements,
    extras_require={
        "dev": [
            "pytest>=8.0.0",
            "pytest-asyncio>=0.23.0",
            "black>=24.0.0",
            "flake8>=7.0.0",
            "mypy>=1.8.0",
        ],
    },
    entry_points={
        "console_scripts": [
            "jarvis=main:main",
        ],
    },
    include_package_data=True,
    package_data={
        "": ["*.md", "*.txt"],
    },
    keywords=[
        "ai",
        "agent",
        "multi-agent",
        "langchain",
        "langgraph",
        "llm",
        "coding-assistant",
        "lifelong-learning",
    ],
    zip_safe=False,
)
