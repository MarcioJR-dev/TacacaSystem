# Sistema Distribuidora (Desktop Offline)

Aplicacao desktop em Python com `CustomTkinter` e banco integrado `SQLite` para operacao local de distribuidora.

## Funcionalidades

- Pagina principal com destaque de:
  - Dividas
  - Encomendas (novos produtos)
  - Boletos a vencer
  - Eventos gerais
- Clientes endividados com criacao de cliente/divida e baixa por pagamento
- Receber encomendas com agenda por data/hora e fornecedor
- Boletos a vencer com anexo PDF opcional e baixa por pagamento
- Checklists diarias e semanais recorrentes com finalizacao e registro de pendencias
- Calendario interativo com eventos automaticos + eventos manuais (CRUD)
- Lista de compras por molde com geracao de TXT para impressao (somente itens marcados)

## Estrutura local de dados

Ao abrir o app, as pastas abaixo sao criadas automaticamente no mesmo diretorio do executavel (ou do projeto em desenvolvimento):

- `data/app.db` (SQLite)
- `data/attachments/` (PDFs de boletos)
- `exports/` (TXT de listas de compra)

## Rodar em desenvolvimento

```powershell
py -m pip install -r requirements.txt
py app.py
```

## Gerar executavel portatil (Windows)

```powershell
./build_exe.ps1
```

Saida final:

- `dist/TACACA_SYSTEM/TACACA_SYSTEM.exe`

Basta copiar a pasta `dist/TACACA_SYSTEM` para outro computador Windows e executar o `.exe`.

## Arquitetura

- `distribuidora/repositories`: acesso ao SQLite
- `distribuidora/services`: regras de negocio e integracoes
- `distribuidora/ui`: interface (CustomTkinter + tkcalendar)
