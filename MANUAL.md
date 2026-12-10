# Radar das Gêmeas do Iguaçu — manual

Site independente que mostra, com dados oficiais, o que os vereadores de **Porto União (SC)** e **União da Vitória (PR)** pediram para cada rua e bairro, quanto do trabalho é homenagem e quanto é proposta, e um cartão de cada vereador. Uma aba para cada cidade.

Este projeto segue o roteiro do manual "Como criar o Radar da sua cidade" (radarptlandia.org), adaptado às duas Câmaras.

## O que tem nesta pasta

| Arquivo | Para que serve |
|---|---|
| `index.html` | O site inteiro, com os dados embutidos (abre até direto do celular) |
| `data.json` | Os dados das duas cidades |
| `coletor/coletar.py` | Roda os dois robôs, confere o resultado e atualiza o site |
| `coletor/porto_uniao.py` | Robô de Porto União |
| `coletor/uniao_vitoria.py` | Robô de União da Vitória |
| `coletor/comum.py` | Regras iguais para as duas cidades (ruas, bairros, homenagem × trabalho) |
| `.github/workflows/atualizar.yml` | Faz a coleta duas vezes por dia, às 6h e às 18h |

## Passo 1 do manual original: de onde vêm os dados (testado em 10/12/2026)

**Porto União (SC)** — a Câmara não tem sistema de consulta por proposição. Ela publica a pauta de cada sessão (Ordem do Dia) em PDF no site cmpu.sc.gov.br. O robô:
- acha todos os PDFs pela API pública do site (`cmpu.sc.gov.br/wp-json/wp/v2/media?search=ordem do dia`): 120 pautas desde 01/01/2025;
- lê cada pauta e extrai indicações, projetos de lei e moções, com autor, sessão e data.

Limite: só entra o que foi lido em plenário. A primeira coleta achou 372 indicações, enquanto a numeração oficial chega a cerca de 400 (213 em 2025 e 188 em 2026). Isso porque algumas pautas não estão no site ou têm formato diferente. O site diz isso na seção de fontes.

**União da Vitória (PR)** — a Câmara usa o sistema Legislador (legislador.com.br, ID 12), que tem uma página para cada proposição, com autor e texto completo. O robô:
- percorre as indicações e moções por número e ano (`WCI=ProposicaoTexto`);
- percorre os projetos de lei, de resolução e de decreto e guarda só os de autoria de vereador (`WCI=ProjetoTexto`);
- espera meio segundo entre pedidos, para não pesar no servidor.

## Passo a passo para publicar (cerca de 30 minutos, sem custo)

1. Crie uma conta no GitHub e um repositório público, por exemplo `radar-gemeas-iguacu`.
2. Envie todos os arquivos desta pasta, mantendo `coletor/` e `.github/workflows/`. Se o navegador ignorar a pasta `.github`, crie o arquivo pelo botão "Add file → Create new file" com o nome `.github/workflows/atualizar.yml` e cole o conteúdo.
3. Em Settings → Pages, escolha "Deploy from a branch", branch `main`, pasta raiz.
4. Na aba Actions, abra "Atualizar dados das Câmaras" e clique em "Run workflow". A primeira coleta de União da Vitória leva cerca de 15 minutos, por causa da pausa entre pedidos.
5. Domínio próprio (opcional): Settings → Pages → Custom domain.

## Proteções que já estão no robô

- Se uma cidade vier com menos de 80% dos pedidos da coleta anterior, o robô mantém os dados antigos dela e avisa. O site nunca publica uma coleta quebrada.
- Se a Câmara bloquear ou mudar o sistema, a execução fica vermelha em Actions e o site continua com a última versão boa.
- O robô se identifica como projeto cidadão e coleta devagar.

## Mesma régua para todos

- **Homenagem** é nome de rua ou prédio, título de cidadão, utilidade pública, data comemorativa, patrimônio imaterial e moção de aplauso ou pesar. O resto é **trabalho**. A regra está em `coletor/comum.py` e vale para os 24 vereadores.
- **Rua que volta à pauta** é uma rua citada em dois ou mais pedidos. O site avisa que isso não prova omissão.
- Não dá para comparar vereadores de cidades diferentes: as Câmaras têm tamanhos, ritmos e sistemas diferentes. O site diz isso.

## Próximas etapas

1. **Presença e votos.** Porto União publica as atas no legislacaomunicipal.com e União da Vitória no Legislador ("Reunião → Ata"). Ler as atas permite contar faltas e votos "não". Pelo cuidado do manual original, ausência de registro não pode virar falta.
2. **Subsídio dos vereadores.** O valor está nas resoluções que fixaram o subsídio da legislatura 2025–2028, nos portais da transparência. Só deve entrar no site com o valor oficial confirmado.
3. **Partidos em Porto União.** Preencha a lista `VEREADORES` em `coletor/porto_uniao.py`. O filtro por partido aparece sozinho.
4. **Conferência (passo 5 do manual original).** Antes de divulgar, abra a página oficial de dois ou três vereadores de cada cidade e compare com o site.
