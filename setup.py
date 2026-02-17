from setuptools import setup, find_packages

setup(
    name="researchface",
    version="0.1.0",
    description="Python SDK for the ResearchFace multi-agent research platform",
    author="ResearchFace",
    author_email="tushar@researchface.co.in",
    url="https://github.com/researchface/python-sdk",
    packages=find_packages(),
    install_requires=["requests>=2.28.0"],
    python_requires=">=3.9",
    classifiers=[
        "Development Status :: 3 - Alpha",
        "Intended Audience :: Science/Research",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Topic :: Scientific/Engineering :: Artificial Intelligence",
    ],
)
