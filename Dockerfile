FROM starwitorg/base-python-image:3.13.2-py3.13-ptr2.3.4 AS build
SHELL ["/bin/bash", "-o", "pipefail", "-c"]

# Copy only files that are necessary to install dependencies
COPY poetry.lock poetry.toml pyproject.toml /code/
COPY docker/prune_venv.py /tmp/

WORKDIR /code
RUN poetry install --only main --no-root --no-interaction --no-ansi \
    # Remove packages not needed at runtime (cameratransform pulls in its optional extras, see prune_venv.py)
    && .venv/bin/python /tmp/prune_venv.py pyproject.toml | grep -vx pip | xargs -r .venv/bin/python -m pip uninstall -y \
    && .venv/bin/python -m pip uninstall -y pip \
    # Remove bundled test suites and bytecode caches
    && find .venv -depth -type d \( -name tests -o -name __pycache__ \) -exec rm -rf {} +

### Main artifact / deliverable image
FROM python:3.13-slim

# Create a non-root user and group
RUN addgroup --system appgroup && adduser --system --ingroup appgroup appuser

WORKDIR /code
COPY --from=build /code/.venv /code/.venv
COPY main.py /code/
COPY geomapper /code/geomapper

# Switch to non-root user
USER appuser

ENV PATH="/code/.venv/bin:$PATH" \
    PYTHONDONTWRITEBYTECODE=1
CMD [ "python", "main.py" ]
