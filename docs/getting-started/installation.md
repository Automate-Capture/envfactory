# Installation

EnvFactory is not published to PyPI. Install it from the repository:

```bash
pip install git+https://github.com/Automate-Capture/envfactory.git
```

To work on it locally:

```bash
git clone https://github.com/Automate-Capture/envfactory.git
cd envfactory
pip install -e ".[dev]"
pytest tests/
```

## Requirements

- Python 3.10 or later.
- Runtime dependencies, installed automatically: `requests`, `pyyaml`, `networkx`, `faker`, `flask`.

The distribution and the Python package are both named `envfactory`.
