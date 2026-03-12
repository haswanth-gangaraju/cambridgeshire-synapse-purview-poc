# Cambridgeshire Synapse Purview POC

Focused proof of concept for a Cambridgeshire Community Services NHS Trust style data-engineering workflow.

## What it demonstrates

- Feed-contract validation for governed NHS data ingestion
- Medallion-style pipeline planning across bronze, silver, and gold layers
- Purview catalogue record generation with lineage and ownership
- Release-readiness checks covering tests, documentation, catalogue registration, and peer review

## Run checks

```powershell
$env:PYTHONPATH='src'
python -m pytest -q
```
