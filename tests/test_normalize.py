import pytest

from limpa_leads.normalize import normalize_email, normalize_header, normalize_name, normalize_phone


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("  MARIA  DA silva ", "Maria da Silva"),
        ("joão pedro d'avila", "João Pedro D'Avila"),
        ("ana-clara souza", "Ana-Clara Souza"),
        ("roberto dos santos e silva", "Roberto dos Santos e Silva"),
        ("", ""),
        (None, ""),
    ],
)
def test_normalize_name(raw, expected):
    assert normalize_name(raw) == expected


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("Maria.Silva@GMIAL.com", "maria.silva@gmail.com"),
        (" joao@hotmial.com ", "joao@hotmail.com"),
        ("mailto:ana@outlok.com", "ana@outlook.com"),
        ("roberto@empresa.com.br", "roberto@empresa.com.br"),
    ],
)
def test_normalize_email_valid(raw, expected):
    assert normalize_email(raw) == (expected, None)


@pytest.mark.parametrize("raw", ["email-invalido", "a@b", "x@@y.com", "@dominio.com", ""])
def test_normalize_email_invalid(raw):
    _, error = normalize_email(raw)
    assert error is not None


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("(85) 99999-1234", "+5585999991234"),
        ("+55 85 99999 1234", "+5585999991234"),
        ("5585999991234", "+5585999991234"),
        ("085 99999-1234", "+5585999991234"),
        ("85 8888-7777", "+5585988887777"),  # celular antigo ganha o 9
        ("(85) 3333-4444", "+558533334444"),  # fixo continua com 8 dígitos
        ("11987654321", "+5511987654321"),
        ("85999991234.0", "+5585999991234"),  # número vindo do Excel como float
    ],
)
def test_normalize_phone_valid(raw, expected):
    assert normalize_phone(raw) == (expected, None)


def test_phone_without_ddd_uses_default():
    assert normalize_phone("3333-4444", default_ddd=85) == ("+558533334444", None)
    assert normalize_phone("3333-4444")[1] == "telefone sem DDD"


@pytest.mark.parametrize(
    ("raw", "error"),
    [
        ("123", "telefone com tamanho inválido"),
        ("(20) 99999-1234", "DDD inválido"),
        ("(85) 11111-1111", "celular deve começar com 9"),
        ("(85) 99999-9999", "telefone falso (dígitos repetidos)"),
        ("", "telefone vazio"),
    ],
)
def test_normalize_phone_invalid(raw, error):
    assert normalize_phone(raw)[1] == error


def test_normalize_header():
    assert normalize_header("E-mail ") == "email"
    assert normalize_header("Telefone/WhatsApp") == "telefonewhatsapp"
    assert normalize_header("Município") == "municipio"
