from setuptools import setup, find_packages

setup(
    name="fpl-manager-assistant",
    version="0.1.0",
    packages=find_packages(),
    install_requires=[
        "streamlit>=1.28.0",
        "pandas>=2.1.0",
        "numpy>=1.24.0",
        "requests>=2.31.0",
        "python-dotenv>=1.0.0",
        "plotly>=5.18.0",
        "scikit-learn>=1.3.0",
        "pulp>=2.7.0",
        "joblib>=1.3.0",
        "pytest>=7.4.0",
        "black>=23.9.0",
        "flake8>=6.1.0",
        "python-dateutil>=2.8.2",
        "aiohttp>=3.8.5",
        "cachetools>=5.3.1"
    ],
)
