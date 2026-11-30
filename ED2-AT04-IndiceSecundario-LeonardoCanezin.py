import sys
import os
import unicodedata


class Musica:
    #Classe para representar um registro de música do arquivo de dados.

    def __init__(self, ano: str, duracao: str, titulo: str, artista: str, genero: str, idioma: str, linha_original: str):
        self._ano = ano.strip()
        self._duracao = duracao.strip()
        self._titulo = titulo.strip()
        self._artista = artista.strip()
        self._genero = genero.strip()
        self._idioma = idioma.strip()
        self._linha_original = linha_original.rstrip('\r\n')

    def obter_campo(self, nome_campo: str) -> str:
        #Retorna o valor do atributo correspondente ao campo solicitado.
        mapa_campos = {
            'ano': self._ano,
            'titulo': self._titulo,
            'artista': self._artista,
            'genero': self._genero,
            'idioma': self._idioma
        }
        return mapa_campos.get(nome_campo, "")

    def __str__(self) -> str:
        return self._linha_original


def normalizar_texto(texto: str) -> str:
    #Remove acentos e converte para minúsculas para padronizar
    #chaves de índice e termos de busca (ex: 'Pop' == 'pop', 'inglês' == 'ingles').
  
    texto_sem_acento = ''.join(
        c for c in unicodedata.normalize('NFD', texto)
        if unicodedata.category(c) != 'Mn'
    )
    return texto_sem_acento.strip().lower()


def ler_arquivo_dados(caminho_dados: str) -> list[Musica]:
    #Lê o arquivo de dados, valida o cabeçalho e carrega os registros
    #em uma lista (simulando o acesso por RRN - Relative Record Number).

    if not os.path.exists(caminho_dados):
        raise FileNotFoundError(f"Arquivo de dados '{caminho_dados}' não encontrado.")

    with open(caminho_dados, 'r', encoding='utf-8') as arquivo:
        linhas = arquivo.readlines()

    if not linhas:
        raise ValueError("O arquivo de dados está vazio.")

    # Processamento do cabeçalho: SIZE=91 TOP=-1 QTDE=46 STATUS=0
    cabecalho = linhas[0].strip()
    parametros = {}
    for item in cabecalho.split():
        if '=' in item:
            chave, valor = item.split('=', 1)
            parametros[chave.upper()] = valor

    if 'QTDE' not in parametros:
        raise ValueError("Cabeçalho inválido no arquivo de dados (parâmetro QTDE ausente).")

    qtde_esperada = int(parametros['QTDE'])
    registros = []

    # Lê cada registro subsequente e instancia objetos Musica
    for indice_linha in range(1, len(linhas)):
        linha = linhas[indice_linha].rstrip('\r\n')
        if not linha:
            continue

        campos = linha.split('|')
        if len(campos) != 6:
            raise ValueError(f"Registro malformado na linha {indice_linha + 1}: esperado 6 campos, encontrado {len(campos)}.")

        musica = Musica(
            ano=campos[0],
            duracao=campos[1],
            titulo=campos[2],
            artista=campos[3],
            genero=campos[4],
            idioma=campos[5],
            linha_original=linha
        )
        registros.append(musica)

    if len(registros) != qtde_esperada:
        raise ValueError(
            f"Inconsistência no cabeçalho: QTDE indica {qtde_esperada} registros, "
            f"mas foram lidos {len(registros)}."
        )

    return registros


def ler_arquivo_consulta(caminho_consulta: str) -> tuple[str, str]:
    #Lê o arquivo de consulta contendo o campo do índice na 1ª linha
    #e o termo de busca na 2ª linha.
    
    if not os.path.exists(caminho_consulta):
        raise FileNotFoundError(f"Arquivo de consulta '{caminho_consulta}' não encontrado.")

    with open(caminho_consulta, 'r', encoding='utf-8') as arquivo:
        linhas = [linha.strip() for linha in arquivo.readlines() if linha.strip()]

    if len(linhas) < 2:
        raise ValueError("Arquivo de consulta inválido: deve conter o campo na 1ª linha e o valor de busca na 2ª linha.")

    campo_raw = normalizar_texto(linhas[0])
    termo_busca = linhas[1].strip()

    campos_validos = {'ano', 'titulo', 'artista', 'genero', 'idioma'}
    if campo_raw not in campos_validos:
        raise ValueError(
            f"Erro: Campo de índice '{linhas[0]}' inválido. "
            f"Opções válidas: ano, título, artista, gênero, idioma."
        )

    return campo_raw, termo_busca


def construir_indice_secundario(registros: list[Musica], campo: str) -> list[tuple[str, list[int]]]:

    #Constrói o índice secundário para o campo especificado.
    #Estrutura: lista ordenada de tuplas -> (chave_normalizada, [lista_de_RRNs]).

    tabela_indice: dict[str, list[int]] = {}

    for rrn, musica in enumerate(registros):
        valor_campo = musica.obter_campo(campo)
        chave = normalizar_texto(valor_campo)

        if chave not in tabela_indice:
            tabela_indice[chave] = []
        tabela_indice[chave].append(rrn)

    #Ordena o índice secundário alfabeticamente pelas chaves (permite a busca binária)
    indice_ordenado = sorted(tabela_indice.items(), key=lambda item: item[0])
    return indice_ordenado

def corresponde(termo: str, chave: str) -> bool:
    # casa o termo como palavra/expressão inteira dentro da chave
    return f" {termo} " in f" {chave} "

def buscar_no_indice(
    indice_secundario: list[tuple[str, list[int]]],
    registros: list[Musica],
    termo_busca: str
) -> list[Musica]:

    #Pesquisa no índice secundário ordenado e recupera os registros correspondentes via RRN.

    termo_norm = normalizar_texto(termo_busca)
    rrns_encontrados = []

    #Percorre as chaves ordenadas do índice secundário
    for chave, lista_rrns in indice_secundario:
        # Verifica correspondência
        if corresponde(termo_norm, chave):
            rrns_encontrados.extend(lista_rrns)

    #Ordena os RRNs para manter a ordem original de armazenamento ao recuperar do arquivo de dados
    rrns_ordenados = sorted(set(rrns_encontrados))
    return [registros[rrn] for rrn in rrns_ordenados]


def gravar_saida(caminho_saida: str, conteudo_linhas: list[str]) -> None:
    #Escreve o resultado da busca ou mensagem de erro no arquivo de saída.
    with open(caminho_saida, 'w', encoding='utf-8') as arquivo:
        for linha in conteudo_linhas:
            arquivo.write(linha + '\n')


def main():
    # Validação dos argumentos de linha de comando: [programa] [dados] [entrada] [saida]
    if len(sys.argv) != 4:
        print("Uso correto: python3 ED2-AT04-IndiceSecundario-<NOME>.py <arquivo_dados> <arquivo_consulta> <arquivo_saida>")
        sys.exit(1)

    caminho_dados = sys.argv[1]
    caminho_consulta = sys.argv[2]
    caminho_saida = sys.argv[3]

    try:
        #Carrega os registros do arquivo de dados
        registros = ler_arquivo_dados(caminho_dados)

        #Lê e valida os parâmetros do arquivo de consulta
        campo_indice, termo_busca = ler_arquivo_consulta(caminho_consulta)

        #Cria o índice secundário ordenado em memória
        indice_secundario = construir_indice_secundario(registros, campo_indice)

        #Realiza a busca utilizando o índice secundário
        resultados = buscar_no_indice(indice_secundario, registros, termo_busca)

        #Gera o arquivo de saída
        if resultados:
            linhas_saida = [str(musica) for musica in resultados]
        else:
            linhas_saida = [f"Nenhum registro encontrado para '{termo_busca}' no campo '{campo_indice}'."]

        gravar_saida(caminho_saida, linhas_saida)
        print(f"Consulta concluída: {len(resultados)} registro(s) gravado(s) em '{caminho_saida}'.")

    except (FileNotFoundError, ValueError) as erro:
        # Em caso de erro de consulta ou arquivo inválido, registra no arquivo de saída (se possível) e exibe no terminal
        mensagem_erro = str(erro)
        print(mensagem_erro)
        try:
            gravar_saida(caminho_saida, [mensagem_erro])
        except Exception:
            pass
        sys.exit(1)
    except Exception as erro_inesperado:
        mensagem = f"Erro inesperado durante a execução: {erro_inesperado}"
        print(mensagem)
        sys.exit(1)


if __name__ == "__main__":
    main()