import re
import os
import time
import requests
import pandas as pd
from typing import Dict, List, Tuple
from ebooklib import epub
from bs4 import BeautifulSoup
from requests.exceptions import RequestException

# --- Configurações de Arquivo e Metadados Globais ---
EPISODIO_INICIO = 71
EPISODIO_FIM = 80
ARQUIVO_TXT = f'magnus_episodios_{EPISODIO_INICIO:03d}_{EPISODIO_FIM:03d}.txt'
ARQUIVO_XLSX = 'variaveis.xlsx'

TITULO_SERIE = f"The Magnus Archives: Compilado de Episódios {EPISODIO_INICIO}-{EPISODIO_FIM}"
AUTOR_SERIE = "Jonathan Sims" 
NOME_ARQUIVO_SAIDA = f'Magnus_Arquivos_Compilado_{EPISODIO_INICIO}_{EPISODIO_FIM}.epub'

# ==============================================================================
# Módulo: Sistema de Tradução com translate
# ==============================================================================

class SistemaTradução:
    """Sistema de tradução usando a biblioteca translate."""
    
    def __init__(self):
        self.tradutor = None
        self.inicializar_tradutor()
    
    def inicializar_tradutor(self):
        """Inicializa o tradutor da biblioteca translate."""
        try:
            from translate import Translator
            self.tradutor = Translator(from_lang="en", to_lang="pt")
            print("✓ Tradutor inicializado com sucesso (translate library)")
        except ImportError:
            print("❌ ERRO: Biblioteca 'translate' não instalada!")
            print("\nPara instalar, execute:")
            print("  pip install translate")
            self.tradutor = None
        except Exception as e:
            print(f"❌ Erro ao inicializar tradutor: {e}")
            self.tradutor = None
    
    def traduzir_texto(self, texto: str, tentativas: int = 3) -> str:
        """Traduz texto com retry automático."""
        
        if not self.tradutor:
            print("⚠ Tradução desabilitada. Retornando texto original.")
            return texto
        
        if not texto or len(texto.strip()) == 0:
            return texto
        
        print(f"Traduzindo... ({len(texto)} caracteres)")
        
        # A biblioteca translate funciona melhor com textos divididos
        # Vamos dividir por parágrafos para manter a formatação
        paragrafos = texto.split('\n\n')
        traducoes = []
        
        for idx, paragrafo in enumerate(paragrafos, 1):
            if not paragrafo.strip():
                traducoes.append('')
                continue
            
            # Tenta traduzir cada parágrafo com retry
            for tentativa in range(1, tentativas + 1):
                try:
                    # A biblioteca translate pode ter problemas com textos muito longos
                    # Vamos dividir parágrafos grandes em frases
                    if len(paragrafo) > 1000:
                        frases = self._dividir_em_frases(paragrafo)
                        traducao_completa = []
                        
                        for frase in frases:
                            if frase.strip():
                                traducao_frase = self.tradutor.translate(frase)
                                traducao_completa.append(traducao_frase)
                                time.sleep(0.1)  # Pequeno delay entre frases
                        
                        traducao = ' '.join(traducao_completa)
                    else:
                        traducao = self.tradutor.translate(paragrafo)
                    
                    traducoes.append(traducao)
                    
                    # Feedback de progresso
                    if idx % 5 == 0:
                        print(f"  Progresso: {idx}/{len(paragrafos)} parágrafos")

                    break  # Sucesso, saí do loop de retry

                except Exception as e:
                    print(f"⚠ Tentativa {tentativa}/{tentativas} falhou no parágrafo {idx}: {e}")
                    if tentativa < tentativas:
                        time.sleep(2 * tentativa)  # Backoff exponencial
                    else:
                        print(f"❌ Falha ao traduzir parágrafo {idx}. Mantendo original.")
                        traducoes.append(paragrafo)
            
            # Delay entre parágrafos para evitar rate limiting
            time.sleep(0.2)
        
        resultado = '\n\n'.join(traducoes)
        print("✓ Tradução concluída")
        return resultado
    
    def _dividir_em_frases(self, texto: str) -> List[str]:
        """Divide um texto longo em frases menores."""
        # Divide por ponto final, mas mantém o ponto
        frases = re.split(r'(?<=[.!?])\s+', texto)
        
        # Agrupa frases pequenas para evitar muitas requisições
        frases_agrupadas = []
        grupo_atual = ""
        
        for frase in frases:
            if len(grupo_atual) + len(frase) < 500:
                grupo_atual += " " + frase if grupo_atual else frase
            else:
                if grupo_atual:
                    frases_agrupadas.append(grupo_atual)
                grupo_atual = frase
        
        if grupo_atual:
            frases_agrupadas.append(grupo_atual)
        
        return frases_agrupadas


# Inicializa o sistema de tradução
TRADUTOR = SistemaTradução()


# ==============================================================================
# Módulo: Funções de Processamento de Texto
# ==============================================================================

def traduzir_texto(texto: str) -> str:
    """Wrapper para o sistema de tradução."""
    return TRADUTOR.traduzir_texto(texto)


def substituir_marcadores(texto_ingles: str, dataframe_variaveis: pd.DataFrame) -> str:
    """Substitui os marcadores de transcrição no texto em inglês."""
    print("Iniciando substituição de marcadores...")
    texto_processado = texto_ingles
    
    COLUNA_ORIGINAL = 'Original'
    COLUNA_VARIACAO = None
    
    candidatos = ['Variacao', 'Variação', 'Variações Sugeridas (Escolha a mais apropriada para a cena)']
    for col in candidatos:
        if col in dataframe_variaveis.columns:
            COLUNA_VARIACAO = col
            break
    
    if not COLUNA_VARIACAO or COLUNA_ORIGINAL not in dataframe_variaveis.columns:
        raise KeyError(
            f"Colunas requeridas ('{COLUNA_ORIGINAL}' e uma coluna de variação válida) não encontradas "
            f"no arquivo '{ARQUIVO_XLSX}'. Verifique o nome das colunas."
        )
    
    substituicoes = dict(zip(
        dataframe_variaveis[COLUNA_ORIGINAL].astype(str).str.strip(), 
        dataframe_variaveis[COLUNA_VARIACAO].astype(str).str.strip()
    ))
    
    contador = 0
    for marcador, variacao in substituicoes.items():
        if not marcador or not variacao or marcador == 'nan' or variacao == 'nan':
            continue
        marcador_escapado = re.escape(marcador)
        texto_anterior = texto_processado
        texto_processado = re.sub(marcador_escapado, variacao, texto_processado, flags=re.IGNORECASE)
        
        # Conta quantas substituições foram feitas
        if texto_anterior != texto_processado:
            contador += texto_anterior.count(marcador)
    
    print(f"Substituição de marcadores concluída. {contador} substituições realizadas.")
    return texto_processado


def dividir_capitulos(texto: str) -> Dict[str, str]:
    """Divide o texto em capítulos com base no padrão 'EPISÓDIO: MAG...'."""
    print("Dividindo texto em capítulos...")
    
    partes = re.split(r'(EPISÓDIO: MAG\d+ - #\d+.*)', texto, flags=re.IGNORECASE)
    
    if partes and partes[0].strip() == '':
        partes.pop(0)
    
    capitulos: Dict[str, str] = {}
    
    for i in range(0, len(partes), 2):
        if i + 1 < len(partes):
            nome_episodio = partes[i].strip()
            conteudo = partes[i+1].strip()
            
            if conteudo:
                capitulos[nome_episodio] = conteudo
                print(f"-> Encontrado: {nome_episodio}")

    return capitulos


# ==============================================================================
# Módulo: Funções de Geração de EPUB
# ==============================================================================

def formatar_para_html_capitulo(nome_episodio: str, texto_traduzido: str, index: int) -> Tuple[epub.EpubHtml, str]:
    """Formata o texto traduzido para HTML estruturado de um capítulo EPUB."""
    
    texto_formatado = texto_traduzido
    
    # Substitui marcadores de diálogo/narração
    texto_formatado = re.sub(
        r'ARCHIVIST\s+\((?:STATEMENT|DEPOIMENTO)\)', 
        '<h2>Depoimento</h2>', 
        texto_formatado, 
        flags=re.IGNORECASE
    )
    texto_formatado = re.sub(
        r'ARCHIVIST', 
        '<h2>Arquivista</h2>', 
        texto_formatado, 
        flags=re.IGNORECASE
    )
    
    # Converte quebras de linha duplas em parágrafos HTML
    paragrafos = [f'<p>{p.strip()}</p>' for p in texto_formatado.split('\n\n') if p.strip()]
    paragrafos.insert(0, f'<h1>{nome_episodio}</h1>')
    
    file_name = f'cap_{index:03d}.xhtml'
    
    html_content = f"""
    <html>
    <head>
        <title>{nome_episodio}</title>
        <meta charset="UTF-8"/>
    </head>
    <body>
        {''.join(paragrafos)}
    </body>
    </html>
    """
    
    soup = BeautifulSoup(html_content, 'lxml')
    
    c = epub.EpubHtml(title=nome_episodio, file_name=file_name, lang='pt')
    c.content = str(soup)
    
    return c, file_name


def gerar_epub_compilado(capitulos_processados: List[Tuple[epub.EpubHtml, str]]):
    """Cria e salva o arquivo EPUB com múltiplos capítulos."""
    
    if not capitulos_processados:
        print("Aviso: Não há capítulos processados para gerar o EPUB.")
        return

    print("\n" + "="*50)
    print(f"COMPILANDO TODOS OS CAPÍTULOS EM: {NOME_ARQUIVO_SAIDA}...")
    
    book = epub.EpubBook()
    book.set_identifier(f'MAG_COMP_{pd.Timestamp.now().strftime("%Y%m%d%H%M%S")}')
    book.set_title(TITULO_SERIE)
    book.add_author(AUTOR_SERIE)
    book.set_language('pt')
    
    epub_chapters: List[epub.EpubHtml] = []
    epub_toc: List[epub.Link] = []
    
    for i, (cap_obj, file_name) in enumerate(capitulos_processados):
        book.add_item(cap_obj)
        epub_chapters.append(cap_obj)
        epub_toc.append(epub.Link(file_name, cap_obj.title, f'sec_{i}'))

    book.toc = tuple(epub_toc)
    book.spine = ['nav'] + epub_chapters
    
    book.add_item(epub.EpubNcx())
    book.add_item(epub.EpubNav())
    
    epub.write_epub(NOME_ARQUIVO_SAIDA, book, {})
    
    print("\n" + "="*50)
    print(f"✅ COMPILAÇÃO CONCLUÍDA! Arquivo salvo em: {os.path.abspath(NOME_ARQUIVO_SAIDA)}")


# ==============================================================================
# Módulo: Funções de Web Scraping
# ==============================================================================

def extrair_episodio(num: int) -> str | None:
    """Extrai o texto da transcrição de um único episódio da web."""
    url = f"https://snarp.github.io/magnus_archives_transcripts/episode/{num:03d}.html"
    
    try:
        resp = requests.get(url, timeout=10) 
        resp.raise_for_status() 

        soup = BeautifulSoup(resp.text, "html.parser")

        div_ep = soup.find("div", class_="post-episode-number")
        div_div = soup.find("div", class_="divider")
        div_case = soup.find("div", class_="post-case-number")
        div_case_name = soup.find("h1", class_="post-title")
        content = soup.find("div", class_="entry-content", itemprop="articleBody")

        if not (div_ep and div_case and content and div_case_name):
            print(f"[AVISO] Estrutura incompleta ou alterada no episódio {num:03d}. Pulando.")
            return None

        ep_num = div_ep.get_text(strip=True)
        divisor = div_div.get_text(strip=True) if div_div else "-"
        case_num = div_case.get_text(strip=True)
        case_name = div_case_name.get_text(strip=True)
        texto = content.get_text("\n", strip=True)

        bloco = (
            f"EPISÓDIO: {ep_num} {divisor} {case_num} {case_name}\n"
            f"{texto}\n\n"
        )
        return bloco
        
    except requests.exceptions.HTTPError as e:
        if e.response.status_code == 404:
            print(f"[AVISO] Episódio {num:03d} não encontrado (404).")
        else:
            print(f"[ERRO] Falha HTTP ao extrair episódio {num:03d}: {e}")
        return None 
    except RequestException as e:
        print(f"[ERRO] Falha de conexão ao extrair episódio {num:03d}: {e}")
        return None


def main_scraping_e_epub():
    """Função principal que orquestra o scraping e a geração do EPUB."""
    
    print(f"\n--- INICIANDO WEB SCRAPING: Episódios {EPISODIO_INICIO} a {EPISODIO_FIM} ---")
    
    episodios_extraidos = 0
    with open(ARQUIVO_TXT, "w", encoding="utf-8") as f:
        for num in range(EPISODIO_INICIO, EPISODIO_FIM + 1):
            print(f"Processando episódio {num:03d} …")
            bloco = extrair_episodio(num)
            
            if bloco is None and num > EPISODIO_INICIO:
                print("Parando o scraping, episódio não encontrado.")
                break 
            
            if bloco:
                f.write(bloco)
                f.write("\n")
                episodios_extraidos += 1
            
            time.sleep(0.7) 
            
    print("\n" + "="*50)
    if episodios_extraidos > 0:
        print(f"✅ EXTRAÇÃO CONCLUÍDA! {episodios_extraidos} episódios salvos em '{os.path.abspath(ARQUIVO_TXT)}'.")
    else:
        print("❌ FALHA NA EXTRAÇÃO. Nenhum episódio foi extraído.")
        return

    print("\n\n" + "="*50)
    print("INICIANDO GERAÇÃO DO EPUB COM O CONTEÚDO EXTRAÍDO...")
    print("="*50)
    
    try:
        with open(ARQUIVO_TXT, 'r', encoding='utf-8') as f:
            texto_completo_original = f.read()

        df_variaveis = pd.read_excel(ARQUIVO_XLSX)
        capitulos_dict = dividir_capitulos(texto_completo_original)

        if not capitulos_dict:
            print("Nenhum capítulo encontrado no TXT.")
            return

        capitulos_processados: List[Tuple[epub.EpubHtml, str]] = []
        total_capitulos = len(capitulos_dict)
        
        for i, (nome_episodio, conteudo_original) in enumerate(capitulos_dict.items()):
            print("\n" + "="*50)
            print(f"PROCESSANDO CAPÍTULO {i+1}/{total_capitulos}: {nome_episodio}")
            
            texto_com_marcadores_pt = substituir_marcadores(conteudo_original, df_variaveis)
            texto_final_traduzido = traduzir_texto(texto_com_marcadores_pt)

            cap_obj, file_name = formatar_para_html_capitulo(nome_episodio, texto_final_traduzido, i + 1)
            capitulos_processados.append((cap_obj, file_name))

        gerar_epub_compilado(capitulos_processados)

    except FileNotFoundError as e:
        print(f"\n[ERRO FATAL] Arquivo não encontrado: {e}")
        print(f"Verifique se o arquivo '{ARQUIVO_XLSX}' existe.")
    except KeyError as e:
        print(f"\n[ERRO FATAL] Erro de coluna no XLSX: {e}")
    except Exception as e:
        print(f"\n[ERRO FATAL] Erro inesperado: {e}")
        import traceback
        traceback.print_exc()


# ==============================================================================
# Execução
# ==============================================================================

if __name__ == "__main__":
    main_scraping_e_epub()