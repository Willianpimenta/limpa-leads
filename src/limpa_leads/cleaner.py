"""Pipeline de limpeza: mapeia colunas, normaliza, valida e deduplica."""

from __future__ import annotations

from dataclasses import dataclass, field

from .normalize import normalize_email, normalize_header, normalize_name, normalize_phone

# Nomes de coluna aceitos para cada campo padrão (já normalizados por normalize_header).
COLUMN_ALIASES: dict[str, set[str]] = {
    "nome": {"nome", "name", "nomecompleto", "cliente", "lead", "contato"},
    "email": {"email", "mail", "emailaddress", "correioeletronico"},
    "telefone": {
        "telefone", "fone", "celular", "whatsapp", "whats", "phone", "tel", "contatotelefone",
        "telefonewhatsapp", "telefonecelular", "mobile",
    },
    "cidade": {"cidade", "city", "municipio", "localidade"},
    "origem": {"origem", "source", "canal", "fonte", "midia", "campanha"},
}

OUTPUT_FIELDS = ["nome", "email", "telefone", "cidade", "origem"]


def map_columns(headers: list[str]) -> dict[str, str]:
    """Retorna {campo_padrao: nome_original_da_coluna}."""
    mapping: dict[str, str] = {}
    for header in headers:
        key = normalize_header(header)
        for target, aliases in COLUMN_ALIASES.items():
            if target not in mapping and key in aliases:
                mapping[target] = header
                break
    return mapping


@dataclass
class CleanResult:
    leads: list[dict[str, str]] = field(default_factory=list)
    rejected: list[dict[str, str]] = field(default_factory=list)
    total_input: int = 0
    duplicates_merged: int = 0
    emails_fixed: int = 0
    phones_fixed: int = 0
    warnings: list[str] = field(default_factory=list)

    def summary(self) -> str:
        return "\n".join(
            [
                f"Linhas lidas ........... {self.total_input}",
                f"Leads limpos ........... {len(self.leads)}",
                f"Duplicados mesclados ... {self.duplicates_merged}",
                f"Rejeitados ............. {len(self.rejected)}",
                f"E-mails corrigidos ..... {self.emails_fixed}",
                f"Telefones padronizados . {self.phones_fixed}",
            ]
        )


class _UnionFind:
    def __init__(self, n: int) -> None:
        self.parent = list(range(n))

    def find(self, i: int) -> int:
        while self.parent[i] != i:
            self.parent[i] = self.parent[self.parent[i]]
            i = self.parent[i]
        return i

    def union(self, a: int, b: int) -> None:
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.parent[max(ra, rb)] = min(ra, rb)  # o primeiro registro vira o "principal"


def clean_leads(rows: list[dict[str, object]], default_ddd: int | None = None) -> CleanResult:
    result = CleanResult(total_input=len(rows))
    if not rows:
        return result

    mapping = map_columns(list(rows[0].keys()))
    if "email" not in mapping and "telefone" not in mapping:
        raise ValueError(
            "Não encontrei coluna de e-mail nem de telefone. "
            f"Colunas da planilha: {', '.join(map(str, rows[0].keys()))}"
        )
    for missing in [f for f in OUTPUT_FIELDS if f not in mapping]:
        result.warnings.append(f"Coluna '{missing}' não encontrada; ficará vazia.")

    def get(row: dict[str, object], target: str) -> str:
        col = mapping.get(target)
        value = row.get(col) if col else None
        return "" if value is None else str(value).strip()

    valid: list[dict[str, str]] = []
    for line_number, row in enumerate(rows, start=2):  # linha 1 = cabeçalho
        raw_email, raw_phone = get(row, "email"), get(row, "telefone")
        email, email_err = normalize_email(raw_email) if raw_email else ("", None)
        phone, phone_err = normalize_phone(raw_phone, default_ddd) if raw_phone else ("", None)

        lead = {
            "nome": normalize_name(get(row, "nome")),
            "email": "" if email_err else email,
            "telefone": "" if phone_err else phone,
            "cidade": normalize_name(get(row, "cidade")),
            "origem": get(row, "origem"),
        }

        if not lead["email"] and not lead["telefone"]:
            reasons = [r for r in (email_err, phone_err) if r] or ["sem e-mail e sem telefone"]
            result.rejected.append(
                {"linha": str(line_number), "motivo": "; ".join(reasons), **{k: get(row, k) for k in OUTPUT_FIELDS}}
            )
            continue

        if lead["email"] and lead["email"] != raw_email:
            result.emails_fixed += 1
        if lead["telefone"] and lead["telefone"] != raw_phone:
            result.phones_fixed += 1
        valid.append(lead)

    # Deduplicação: dois leads são o mesmo se compartilham e-mail OU telefone
    # (transitivo: A=B pelo e-mail e B=C pelo telefone => A, B e C viram um só).
    uf = _UnionFind(len(valid))
    seen: dict[tuple[str, str], int] = {}
    for i, lead in enumerate(valid):
        for key in ("email", "telefone"):
            if lead[key]:
                ident = (key, lead[key])
                if ident in seen:
                    uf.union(seen[ident], i)
                else:
                    seen[ident] = i

    groups: dict[int, list[int]] = {}
    for i in range(len(valid)):
        groups.setdefault(uf.find(i), []).append(i)

    for root in sorted(groups):
        members = [valid[i] for i in groups[root]]
        merged = dict(members[0])
        for other in members[1:]:
            for k in OUTPUT_FIELDS:
                # Preenche campos vazios; para nome, fica com o mais completo.
                if not merged[k] or (k == "nome" and len(other[k]) > len(merged[k])):
                    merged[k] = other[k] or merged[k]
        result.duplicates_merged += len(members) - 1
        result.leads.append(merged)

    return result
