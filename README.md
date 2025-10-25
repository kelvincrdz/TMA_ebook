# The Magnus Archives - Gerador de eBook

Este projeto faz scraping das transcrições dos episódios de **The Magnus Archives** e gera um arquivo EPUB traduzido para português com múltiplos episódios compilados.

## Sobre o Projeto

O script realiza as seguintes operações:
1. **Web Scraping**: Extrai transcrições de episódios do site de transcrições do Magnus Archives
2. **Substituição de Marcadores**: Substitui termos específicos usando um arquivo Excel de variáveis
3. **Tradução**: Traduz o conteúdo do inglês para português usando a biblioteca `translate`
4. **Geração de EPUB**: Compila todos os episódios em um único arquivo EPUB formatado

## Funcionalidades

- Extração automatizada de episódios sequenciais
- Substituição inteligente de termos técnicos/específicos
- Tradução automática com sistema de retry
- Geração de EPUB com estrutura de capítulos
- Formatação HTML adequada para leitura em e-readers
- Sistema de progresso e logs detalhados

## Pré-requisitos

- Python 3.8 ou superior
- Conexão com a internet (para scraping e tradução)

## Instalação

1. Clone este repositório ou baixe os arquivos:
```bash
git clone 
cd TMA_ebook
```

2. Instale as dependências:
```bash
pip install -r requirements.txt
```

## Estrutura de Arquivos

```
TMA_ebook/
│
├── script.py              # Script principal
├── variaveis.xlsx         # Arquivo Excel com marcadores para substituição
├── requirements.txt       # Dependências do projeto
└── README.md             # Este arquivo
```

## Arquivo variaveis.xlsx

O arquivo `variaveis.xlsx` deve conter pelo menos duas colunas:
- **Original**: Termo ou marcador no texto original
- **Variacao** (ou variante): Termo de substituição em português

Exemplo:
| Original | Variacao |
|----------|----------|
| ARCHIVIST | Arquivista |
| STATEMENT | Depoimento |

## Configuração

Edite as seguintes variáveis no início do arquivo `script.py`:

```python
EPISODIO_INICIO = 71      # Episódio inicial
EPISODIO_FIM = 80         # Episódio final
```

Você pode ajustar também:
- `TITULO_SERIE`: Título do EPUB gerado
- `AUTOR_SERIE`: Autor do EPUB
- `NOME_ARQUIVO_SAIDA`: Nome do arquivo EPUB de saída

## Uso

Execute o script:

```bash
python script.py
```

O script irá:
1. Extrair os episódios do intervalo definido
2. Salvar o conteúdo bruto em um arquivo TXT
3. Processar cada capítulo (substituir marcadores + traduzir)
4. Gerar o arquivo EPUB final

## Arquivos de Saída

- `magnus_episodios_XXX_YYY.txt`: Texto bruto extraído dos episódios
- `Magnus_Arquivos_Compilado_XXX_YYY.epub`: eBook final em formato EPUB

## Observações Importantes

- A tradução pode levar algum tempo dependendo do tamanho dos episódios
- O script implementa delays entre requisições para evitar sobrecarga nos servidores
- Em caso de falha na tradução, o texto original em inglês é mantido
- A biblioteca de tradução pode ter limitações de taxa; ajuste os delays se necessário

## Tecnologias Utilizadas

- **requests**: Para web scraping
- **BeautifulSoup4**: Para parsing de HTML
- **pandas**: Para manipulação do arquivo de variáveis
- **ebooklib**: Para geração de arquivos EPUB
- **translate**: Para tradução automática
- **lxml**: Parser HTML adicional

## Solução de Problemas

### Erro: "Biblioteca 'translate' não instalada"
```bash
pip install translate
```

### Erro: "Arquivo 'variaveis.xlsx' não encontrado"
Certifique-se de ter o arquivo Excel com as variáveis na mesma pasta do script.

### Tradução muito lenta
Ajuste os valores de `time.sleep()` no código para intervalos menores (com cuidado para não exceder limites de taxa).

### Episódio não encontrado (404)
O episódio pode não estar disponível no site de transcrições. Verifique a URL ou ajuste o intervalo de episódios.

## Licença

Este projeto é fornecido "como está", para fins educacionais. Respeite os direitos autorais do conteúdo original de The Magnus Archives.


**Nota**: Este projeto é não-oficial e não é afiliado com Rusty Quill ou The Magnus Archives.
