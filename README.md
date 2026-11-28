# Automação de Casos de Teste — Rotten Tomatoes

Desafio 4.0 — Qualidade e Teste de Software (UNDB)
Automação de 10 casos de teste de interface com **Selenium WebDriver + Python + unittest**.

- **Tipo de teste:** caixa-preta e exploratório
- **Nível:** sistema / interface
- **Sistema sob teste:** [rottentomatoes.com](https://www.rottentomatoes.com)

## Casos de teste

| Caso | Descrição |
|------|-----------|
| CT_001 | Adicionar filme à watchlist estando logado |
| CT_002 | Tentar adicionar à watchlist sem estar logado |
| CT_003 | Avaliar um filme com 4 estrelas |
| CT_004 | Pesquisar um filme existente |
| CT_005 | Pesquisar um filme inexistente |
| CT_006 | Abrir o formulário de crítica após avaliar |
| CT_007 | Tentar criticar sem avaliar |
| CT_008 | Remover filme da watchlist |
| CT_009 | Alterar a nota de um filme já avaliado |
| CT_010 | Reagir a uma crítica de outro usuário |

## Como executar

```bash
pip install -r requirements.txt
python test_rottentomatoes.py
```

O navegador abre visível. Na primeira execução é preciso entrar na conta **na própria
janela aberta pelo script**: ele detecta a sessão e segue sozinho pelos 10 casos.
O Rotten Tomatoes usa cookie de sessão não persistente, por isso o login é feito uma
vez por execução.

### Variáveis opcionais

| Variável | Efeito |
|----------|--------|
| `DELAY` | Segundos entre ações (padrão 1). Usar `2` ou `3` para acompanhar na tela |
| `INTERVALO` | Segundos entre carregamentos de página (padrão 1) |
| `HEADLESS=1` | Executa sem janela |
| `PERFIL_REAL` | Caminho do *User Data* do Chrome, para reaproveitar uma sessão existente |
| `PUBLICAR=0` | Desliga casos que gravam conteúdo público |

### Executar um caso isolado

```bash
python -m unittest test_rottentomatoes.RottenTomatoesTests.test_CT_004_pesquisar_filme_existente -v
```

## Arquivos

| Arquivo | Função |
|---------|--------|
| `test_rottentomatoes.py` | Suíte com os 10 casos de teste |
| `verificar_site.py` | Mede o bloqueio à automação em diferentes sites de filme |
| `inspecionar.py` | Inspeciona os elementos de uma página, incluindo Shadow DOM |
| `letterboxd/test_letterboxd.py` | Primeira versão da suíte, para o Letterboxd |

Evidências em imagem são geradas em `evidencias/` e o log da execução em
`resultado.txt` (ambos fora do controle de versão).

## Notas técnicas

O Rotten Tomatoes é construído com *web components*, o que exigiu algumas
abordagens específicas:

- **Shadow DOM** — os elementos clicáveis ficam dentro de *shadow roots*,
  inacessíveis a seletores CSS comuns, às vezes com dois níveis de aninhamento.
- **Componentes repetidos** — a página tem três botões de watchlist (desktop,
  mobile e cabeçalho fixo) e dezenas de controles de reação, a maioria oculta.
  É necessário selecionar sempre o elemento visível.
- **Eventos sintéticos** — preencher um campo não habilita o botão de envio:
  o componente só reage a `input` e `keyup` disparados com `composed: true`,
  que atravessam a fronteira do Shadow DOM.
- **Estado em atributos** — o botão de watchlist mantém o rótulo
  "Add … to your watchlist" mesmo com o filme na lista; o estado real está em
  `state="checked"`. A nota fica em `score`, não num *radio* marcado.
- **Confirmação da nota** — clicar na estrela apenas seleciona; a gravação só
  ocorre ao acionar **POST RATING**.

## Sobre a troca do sistema sob teste

Os casos foram escritos originalmente para o **Letterboxd**, e a suíte chegou a ser
implementada (`letterboxd/`). A aplicação, porém, está protegida por detecção de
automação que interrompe a navegação com verificação humana a cada carregamento.
O `verificar_site.py` foi escrito para medir esse comportamento:

| Site | Automação |
|------|-----------|
| Letterboxd | Bloqueia |
| IMDb | Bloqueia |
| Rotten Tomatoes | Permite |
| TMDB | Permite |
| Trakt | Permite |
| Filmow | Permite |
| JustWatch | Permite |

Nenhuma técnica de evasão de detecção foi utilizada. Os desafios de verificação
humana apresentados foram sempre resolvidos manualmente durante a execução.

O episódio ilustra a **testabilidade** (ISO/IEC 25010) como característica de
qualidade: automação de testes de interface é executada contra ambiente próprio e
controlado, não contra o ambiente de produção de terceiros.
