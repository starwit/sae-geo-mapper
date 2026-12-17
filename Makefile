.PHONY: install check-settings test

install: check-settings
	poetry install

check-settings:
	./check_settings.sh

test: install
	poetry run pytest
