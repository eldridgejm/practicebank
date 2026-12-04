from setuptools import setup, find_packages

setup(
    name="practicebank",
    version="0.2.0",
    packages=find_packages(),
    python_requires=">=3.13",
    install_requires=["panprob", "smartconfig>=0.8.1", "rich"],
    entry_points={
        "console_scripts": [
            "practicebank = practicebank.__main__:main",
        ]
    }
)
