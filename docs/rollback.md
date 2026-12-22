# Rollback Note

1. Run `docker compose down`.
2. Checkout or restore the previous release tag.
3. Restore the previous `data/` and remove test outbox entries if needed.
4. Run `docker compose up --build`.
5. Verify `/health`, `/docs`, MCP health, and one approved claim flow.
