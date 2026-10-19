$ErrorActionPreference = "Stop"
Set-Location -LiteralPath $PSScriptRoot
& uv run --locked python -m streamlit run streamlit_app.py
exit $LASTEXITCODE
