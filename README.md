# 🧹 limpa-leads

Ferramenta de linha de comando em Python que **limpa, padroniza e deduplica planilhas de leads** (CSV ou Excel), pronta para importar num CRM ou disparar campanhas.

![CI](https://github.com/Willianpimenta/limpa-leads/actions/workflows/ci.yml/badge.svg)

## O problema

Lead que chega de Instagram, site, portal e indicação vem bagunçado:

| Nome Completo | E-mail | Telefone/WhatsApp |
|---|---|---|
| `  MARIA  DA silva ` | `Maria.Silva@GMIAL.com` | `(85) 99999-1234` |
| `Maria da Silva` | | `+55 85 99999 1234` |
| `joão pedro d'avila` | `joao.pedro@hotmail.com` | `085 8888-7777` |
| `João Pedro` | `JOAO.PEDRO@hotmail.com ` | |

## O resultado

| nome | email | telefone |
|---|---|---|
| Maria da Silva | maria.silva@gmail.com | +5585999991234 |
| João Pedro D'Avila | joao.pedro@hotmail.com | +5585988887777 |

```
Linhas lidas ........... 8
Leads limpos ........... 4
Duplicados mesclados ... 2
Rejeitados ............. 2
E-mails corrigidos ..... 3
Telefones padronizados . 5
```

## O que ele faz

- **Detecta as colunas sozinho**: aceita `Nome`, `Nome Completo`, `E-mail`, `Celular`, `WhatsApp`, `Telefone/WhatsApp`, `Município`, `Canal`...
- **Nomes**: corrige espaços e maiúsculas, mantendo `da`, `de`, `dos` minúsculos (`Maria da Silva`).
- **E-mails**: minúsculas, remove espaços, valida e **corrige erros comuns** (`gmial.com`, `hotmial.com`, `outlok.com`...).
- **Telefones brasileiros → formato internacional E.164** (`+5585999991234`, o formato que o WhatsApp e os CRMs aceitam):
  - entende `(85) 99999-1234`, `085...`, `+55...`, `55...` e números que o Excel transformou em `85999991234.0`;
  - acrescenta o **nono dígito** em celulares antigos;
  - valida o **DDD** e rejeita números falsos (`11111-1111`, `99999-9999`);
  - completa números sem DDD com `--ddd 85`.
- **Deduplicação inteligente**: dois leads são a mesma pessoa se têm o mesmo e-mail **ou** o mesmo telefone, inclusive de forma encadeada. Os registros são **mesclados**: campos vazios são preenchidos e fica o nome mais completo.
- **Relatório de rejeitados**: as linhas sem nenhum contato válido vão para um arquivo separado, com o **número da linha e o motivo**.
- Lê CSV com `,` ou `;` e com acentuação UTF-8 ou Windows (Excel). Lê e grava `.xlsx`.
- A saída em CSV abre com os acentos corretos no Excel.

## Como usar

```bash
pip install "git+https://github.com/Willianpimenta/limpa-leads.git#egg=limpa-leads[xlsx]"

limpa-leads leads.csv --ddd 85
# -> leads_limpo.csv e leads_rejeitados.csv

limpa-leads planilha.xlsx -o resultado.xlsx
```

Também dá para usar como biblioteca:

```python
from limpa_leads import clean_leads, normalize_phone

normalize_phone("(85) 8888-7777")  # ('+5585988887777', None)

result = clean_leads(rows, default_ddd=85)
print(result.summary())
```

## Desenvolvimento

```bash
pip install -e ".[dev]"
pytest
```

Não tem dependências obrigatórias (só a biblioteca padrão do Python). O `openpyxl` é opcional, para arquivos Excel. Os testes rodam no GitHub Actions com Python 3.10, 3.12 e 3.13.

## Licença

MIT
