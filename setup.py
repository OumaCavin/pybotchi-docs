# =============================================================================
# PyBotchi Client SDK - Setup
# Author: Cavin Otieno
# =============================================================================

from setuptools import setup, find_packages

with open("pybotchi_client/README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

setup(
    name="pybotchi-client",
    version="1.0.0",
    author="Cavin Otieno",
    author_email="cavin.otieno012@gmail.com",
    description="Python client SDK for PyBotchi API",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/OumaCavin/pybotchi-state-routing-docs",
    packages=find_packages(),
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Developers",
        "License :: OSI Approved :: Apache Software License",
        "Operating System :: OS Independent",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
    ],
    python_requires=">=3.9",
    install_requires=[
        "requests>=2.31.0",
        "urllib3>=2.0.0",
    ],
    extras_require={
        "dev": [
            "pytest>=8.0.0",
            "pytest-cov>=4.1.0",
            "black>=24.0.0",
            "ruff>=0.1.0",
        ]
    },
    entry_points={
        "console_scripts": [
            "pybotchi=cli.pybotchi_cli:main",
        ],
    },
    include_package_data=True,
)
