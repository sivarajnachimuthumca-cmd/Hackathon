import re
from pathlib import Path

from .contracts import ClauseHit

class Retrieval:
    def __init__(self, data_dir: Path):
        self.clauses: list[dict[str, str]] = []
        for path in sorted((data_dir / "policy_wordings").glob("*.md")):
            title = ""
            body: list[str] = []
            for line in path.read_text(encoding="utf-8").splitlines():
                if line.startswith("## "):
                    if title:
                        self._add(title, body)
                    title = line[3:].strip()
                    body = []
                elif title:
                    body.append(line)
            if title:
                self._add(title, body)

    def _add(self, title: str, body: list[str]) -> None:
        match = re.match(r"([A-Z]+-[\w.]+)", title)
        if match:
            self.clauses.append({"clause_id": match.group(1), "title": title, "text": "\n".join(body).strip()})

    def search(self, query: str, product: str | None = None, k: int = 5) -> list[ClauseHit]:
        tokens = set(re.findall(r"[a-z0-Z]+", query.lower()))
        hits: list[tuple[float, dict[str, str]]] = []
        for clause in self.clauses:
            if product and not clause["clause_id"].startswith(product + "-") and not clause["clause_id"].startswith("GEN-"):
                continue
            haystack = (clause["title"] + " " + clause["text"] + " " + clause["clause_id"]).lower()
            score = sum(1 for token in tokens if token in haystack)
            hits.append((float(score), clause))
        hits.sort(key=lambda item: item[0], reverse=True)
        return [ClauseHit(clause_id=c["clause_id"], title=c["title"], text=c["text"], score=s) for s, c in hits[:k]]
