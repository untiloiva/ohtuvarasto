# ohtuvarasto

[![CI](https://github.com/untiloiva/ohtuvarasto/actions/workflows/main.yml/badge.svg)](https://github.com/untiloiva/ohtuvarasto/actions)
[![codecov](https://codecov.io/github/untiloiva/ohtuvarasto/graph/badge.svg?token=PB6LOMMK7E)](https://codecov.io/github/untiloiva/ohtuvarasto)

## Web application

Run the warehouse manager with `python src/web.py`. It stores warehouses and
their items in an SQLite database in the Flask instance directory. Warehouses
are listed by ascending capacity, and an item can only be added when its
weight fits in the remaining capacity.

Run the tests with `python -m pytest`.
