from pathlib import Path

import pytest

from limpa_leads.cleaner import clean_leads, map_columns
from limpa_leads.cli import main
from limpa_leads.io import read_rows

EXEMPLO = Path(__file__).parent.parent / "exemplos" / "leads_exemplo.csv"


def test_map_columns_detects_aliases():
    mapping = map_columns(["Nome Completo", "E-mail", "Telefone/WhatsApp", "Município", "Canal"])
    assert mapping == {
        "nome": "Nome Completo",
        "email": "E-mail",
        "telefone": "Telefone/WhatsApp",
        "cidade": "Município",
        "origem": "Canal",
    }


def test_dedup_by_email_or_phone_is_transitive():
    rows = [
        {"nome": "Ana", "email": "ana@x.com", "telefone": ""},
        {"nome": "Ana Souza", "email": "ana@x.com", "telefone": "(85) 99999-0001"},
        {"nome": "A. Souza", "email": "", "telefone": "85999990001"},
        {"nome": "Bruno", "email": "bruno@x.com", "telefone": ""},
    ]
    result = clean_leads(rows)
    assert len(result.leads) == 2
    assert result.duplicates_merged == 2
    ana = result.leads[0]
    assert ana == {
        "nome": "Ana Souza",  # nome mais completo
        "email": "ana@x.com",
        "telefone": "+5585999990001",
        "cidade": "",
        "origem": "",
    }


def test_rejects_rows_without_valid_contact():
    rows = [
        {"nome": "Sem contato", "email": "", "telefone": ""},
        {"nome": "Inválido", "email": "nao-e-email", "telefone": "123"},
        {"nome": "Ok", "email": "ok@x.com", "telefone": ""},
    ]
    result = clean_leads(rows)
    assert [lead["nome"] for lead in result.leads] == ["Ok"]
    assert len(result.rejected) == 2
    assert result.rejected[1]["linha"] == "3"
    assert "e-mail inválido" in result.rejected[1]["motivo"]


def test_keeps_lead_if_only_one_contact_is_invalid():
    result = clean_leads([{"nome": "X", "email": "x@x.com", "telefone": "123"}])
    assert result.leads[0]["email"] == "x@x.com"
    assert result.leads[0]["telefone"] == ""


def test_requires_email_or_phone_column():
    with pytest.raises(ValueError, match="e-mail nem de telefone"):
        clean_leads([{"nome": "A", "cidade": "Fortaleza"}])


def test_example_file_end_to_end():
    rows = read_rows(EXEMPLO)
    assert len(rows) == 8  # linha totalmente vazia é ignorada
    result = clean_leads(rows, default_ddd=85)

    emails = {lead["email"] for lead in result.leads}
    assert "maria.silva@gmail.com" in emails
    assert "ana@outlook.com" in emails
    # Maria aparece 2x (mesmo telefone) e João 2x (mesmo e-mail)
    assert result.duplicates_merged == 2
    assert len(result.leads) == 4
    assert len(result.rejected) == 2  # e-mail+telefone inválidos e telefone 11111-1111


def test_cli_writes_outputs(tmp_path, capsys):
    entrada = tmp_path / "leads.csv"
    entrada.write_bytes(EXEMPLO.read_bytes())

    assert main([str(entrada), "--ddd", "85"]) == 0

    limpo = tmp_path / "leads_limpo.csv"
    rejeitados = tmp_path / "leads_rejeitados.csv"
    assert limpo.exists() and rejeitados.exists()
    content = limpo.read_text(encoding="utf-8-sig")
    assert content.splitlines()[0] == "nome;email;telefone;cidade;origem"
    assert "Maria da Silva;maria.silva@gmail.com;+5585999991234;Fortaleza;Instagram" in content
    assert "Duplicados mesclados ... 2" in capsys.readouterr().out


def test_xlsx_roundtrip(tmp_path):
    openpyxl = pytest.importorskip("openpyxl")
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.append(["Nome", "Celular", "Email"])
    ws.append(["carla mendes", 85988887777, "CARLA@X.COM"])
    path = tmp_path / "leads.xlsx"
    wb.save(path)

    result = clean_leads(read_rows(path))
    assert result.leads[0]["telefone"] == "+5585988887777"
    assert result.leads[0]["email"] == "carla@x.com"


def test_cli_missing_file(capsys):
    assert main(["nao-existe.csv"]) == 1
    assert "não encontrado" in capsys.readouterr().err
