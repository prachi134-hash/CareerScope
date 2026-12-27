
from app.services.llm_client import generate_json

print(
    generate_json(
        'Return only this JSON: {"ok": true, "word": "hello"}'
    )
)
