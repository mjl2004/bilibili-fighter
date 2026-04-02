from setuptools import find_packages, setup

setup(
    name="bilifighter",
    version="0.2.1",
    description="CLI-first framework for reviewed AI-assisted bilibili interactions",
    package_dir={"": "src"},
    packages=find_packages(where="src"),
    python_requires=">=3.9",
)
