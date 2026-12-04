#!/usr/bin/env bash
# Generates python/kanon/_model.py, the types of the documentation model, from the core's JSON
# Schema (core/schema/pages.schema.json), with datamodel-code-generator. CI checks that the
# committed file is what this script generates.
set -euo pipefail
cd "$(dirname "$0")/.."
datamodel-codegen \
  --input core/schema/pages.schema.json \
  --input-file-type jsonschema \
  --output python/kanon/_model.py \
  --output-model-type typing.TypedDict \
  --target-python-version 3.11 \
  --use-standard-collections \
  --use-union-operator \
  --use-title-as-name \
  --use-schema-description \
  --use-field-description \
  --enum-field-as-literal all \
  --disable-timestamp \
  --custom-file-header '"""The types of the documentation model, generated from the JSON Schema of the core by datamodel-code-generator."""' \
  2>/dev/null
