# Prompt pack

- `v1.txt`: baseline direct extraction prompt, JSON schema, unknown-as-null rule.
- `v2.txt`: more specific service aliases, authority evidence, currency/time constraints, multilingual cues, injection boundaries.
- `qualification.schema.json`: generated from the strict Pydantic model; the runtime also generates the same schema dynamically.

At runtime the system prompt embeds the schema, and lead content is JSON-encoded in a separate user message. The model may return only extraction fields; no action, score or tool is exposed. On invalid JSON, missing/extra keys, invalid types or timeout the same version receives one repair attempt. A second failure uses offline extraction and forces human review. Audit records include version, model, masked output and validation outcome. Offline stub versions are not actual prompt runs. Evaluate v1 and v2 with `python -m eval.run --mode openai` before claiming a prompt comparison.
