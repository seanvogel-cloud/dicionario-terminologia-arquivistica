import json, re, unicodedata

import os
# dados.json é gerado por extract.py a partir das planilhas
D = os.path.dirname(os.path.abspath(__file__)) + '/'
OUT = os.path.dirname(os.path.abspath(__file__)) + '/'
d = json.load(open(D+'dados.json'))

def clean(t):
    if t is None: return ''
    t = str(t).replace('\xa0',' ')
    t = re.sub(r'\n{3,}', '\n\n', t).strip()
    return t

# ---- ramos canônicos (nomes dos nós-raiz da árvore v0.2)
ramo_label = {}
for a in d['arvore']:
    if '.' not in a['codigo']:
        n = a['codigo']
        ramo_label[n] = a['termo'].title().replace(' E ',' e ').replace(' Da ',' da ')
RAMOS = [{'n': k, 'nome': v} for k, v in sorted(ramo_label.items())]

def ramo_n(s):
    m = re.match(r'(\d)', s or '')
    return m.group(1) if m else ''

# ---- o que é de trabalho interno e não é publicado
# As planilhas guardam anotações da equipe: quem analisou cada verbete, comentários na coluna
# "Nota de escopo", observações de classificação, conferências e leia-me. Nada disso vai para o app.
# As colunas correspondentes saem vazias (as posições não mudam, para o app continuar lendo as demais).
# Os nomes da equipe ficam em fonte/equipe.txt (um por linha), que não vai para o repositório.
if not os.path.exists(D + 'equipe.txt'):
    raise SystemExit('Falta o arquivo fonte/equipe.txt, com os nomes de quem assina anotações na planilha (um por linha).\n'
                     'Ele é usado para tirar as assinaturas das definições e conferir que nenhuma foi publicada.')
EQUIPE = [l.strip() for l in open(D + 'equipe.txt', encoding='utf-8') if l.strip() and not l.startswith('#')]
EQUIPE.sort(key=len, reverse=True)   # nomes compostos antes dos simples
MARCAS = ['[Acrescentado]', 'planilha de origem']
_nome = '(?:' + '|'.join(re.escape(n) for n in EQUIPE) + ')'
_grupo = _nome + r'(?:\s*(?:,|e)\s*' + _nome + ')*'
_assinaturas = [
    (re.compile(r'[ \t]*\(\s*' + _grupo + r'\s*\)', re.I), ''),            # "(Nome)"
    (re.compile(r'[ \t]*[-–—][ \t]*' + _grupo + r'[ \t]*\.?[ \t]*(?=\n|$)', re.I), ''),  # " - Nome" no fim do trecho
    (re.compile(r'(?m)^[ \t]*' + _grupo + r'[ \t]*:[ \t]*', re.I), ''),     # "Nome e Nome: ..." no começo
    (re.compile(r'\[Acrescentado\][ \t]*', re.I), ''),
]
alteracoes = []
def sem_assinatura(termo, t):
    """Tira das definições as assinaturas da equipe e a marca [Acrescentado]; o texto da definição fica."""
    novo = t
    for rx, sub in _assinaturas:
        novo = rx.sub(sub, novo)
    novo = clean(novo)
    if novo != t:
        alteracoes.append(termo)
    return novo

def sem_marca(t):
    """Na Fonte só sai a marca [Acrescentado]; os nomes ficam, porque ali são autores de obras citadas."""
    return clean(_assinaturas[-1][0].sub('', t))

# Nota de escopo: é contexto da definição e é publicada; os comentários de trabalho da mesma coluna, não.
# Entra no app (1) o texto registrado em notas_de_escopo.json e (2) todo parágrafo da planilha que
# começa por "Nota de escopo:" ou "Nota:". O resto da célula é comentário e fica de fora.
NOTAS = {k: v for k, v in json.load(open(D + 'notas_de_escopo.json', encoding='utf-8')).items() if not k.startswith('_')}
_rot_nota = re.compile(r'^\s*nota(?:\s+de\s+escopo)?\s*:\s*', re.I)   # "Nota de escopo:" ou só "Nota:"
notas_usadas = []
def nota_de_escopo(termo, celula):
    if termo in NOTAS:
        notas_usadas.append(termo)
        return clean(NOTAS[termo])
    pars = [p.strip() for p in re.split(r'\n\s*\n', celula or '')]
    pub = [_rot_nota.sub('', p).strip() for p in pars if _rot_nota.match(p)]
    pub = [p if p[-1:] in '.!?)”"' else p + '.' for p in pub if p]
    if pub: notas_usadas.append(termo)
    return clean('\n\n'.join(pub))

# ---- árvore (a observação é anotação de trabalho: não é publicada)
arvore = [[a['codigo'], clean(a['termo']), ramo_n(a['ramo']) or (a['codigo'][0] if '.' not in a['codigo'] else ''),
           clean(a['classificacao']), ''] for a in d['arvore']]

# ---- verbetes do dicionário (a coluna Análise, com os nomes de quem analisou, não é publicada)
verbetes = [[clean(v['termo']), sem_assinatura(clean(v['termo']), clean(v['proposta'])),
             sem_assinatura(clean(v['termo']), clean(v['definicoes'])), sem_marca(clean(v['fonte'])),
             clean(v['classificacao']), clean(v['outras']), nota_de_escopo(clean(v['termo']), clean(v['escopo'])),
             clean(v['gramatica']), clean(v['linguas']), ''] for v in d['verbetes']]
_faltam = sorted(set(NOTAS) - set(v[0] for v in verbetes))
if _faltam:
    raise SystemExit('notas_de_escopo.json cita termos que não estão na planilha: ' + ', '.join(_faltam))

# ---- resoluções
def dt(t):
    m = re.search(r'de (\d{1,2}) de (\w+) de (\d{4})', t or '')
    return f"{m.group(1)} de {m.group(2)} de {m.group(3)}" if m else ''
resolucoes = [[r['n'], dt(r['titulo']), clean(r['ementa']), r['status'], r['anexo'],
               '', r['term_verif'], r['ocorrencias'], clean(r['onde']), '']
              for r in d['resolucoes']]

# ---- termos (diagnóstico)
termos = [[clean(t['termo']), ramo_n(t['ramo']) if t['ramo'] != 'Fora da árvore' else 'X', t['anel'],
           t['ocorrencias'], t['n_res'], t['resolucoes'], t['convergencia'], t['redacoes'],
           t['dbta'], t['selecao'], t['codigo_arvore'], t['ind_formal'],
           t['encaminhamento'], ''] for t in d['diagnostico']]

# ---- verbetes que mudaram de nome (a árvore e as resoluções ainda trazem o nome antigo)
def nz(t):
    t = unicodedata.normalize('NFD', str(t).lower())
    return re.sub(r'\s+', ' ', ''.join(c for c in t if unicodedata.category(c) != 'Mn')).strip()
EQUIV = {k: v for k, v in json.load(open(D + 'equivalencias.json', encoding='utf-8')).items() if not k.startswith('_')}
_verb = {nz(v[0]) for v in verbetes}
_arv = {nz(a[1]) for a in arvore}
_faltam = sorted(k for k in EQUIV if nz(k) not in _verb)
if _faltam:
    raise SystemExit('equivalencias.json cita verbetes que não estão na planilha: ' + ', '.join(_faltam))
_com_posicao = _arv | {nz(k) for k, v in EQUIV.items() if nz(v) in _arv}

# ---- situação no dicionário: a planilha de diagnóstico foi feita com uma versão anterior do dicionário.
# Termo das resoluções que hoje é verbete deixa de aparecer como "Não consta".
atualizados = []
for t in termos:
    k = nz(t[0])
    if t[9] == 'Não consta' and k in _verb:
        t[9] = 'Verbete' if k in _com_posicao else 'Sem posição na árvore'
        atualizados.append(t[0])

# ---- prévia da definição de cada termo (para as listas)
def curta(t, n=170):
    t = re.sub(r'\s+', ' ', t).strip()
    if len(t) <= n: return t
    return t[:n].rsplit(' ', 1)[0].rstrip(',;:') + '…'
grupos = {}
for c in d['compilacao']:
    grupos.setdefault(clean(c['termo']), []).append(c)
def melhor(oc):
    boas = [c for c in oc if c['tipo'] != 'Remissiva' and not clean(c['definicao']).lower().startswith('ver ')]
    if not boas: return curta(clean(oc[0]['definicao'])) if oc else ''
    boas.sort(key=lambda c: (c['res'] != '23', c['tipo'] != 'Glossário', int(c['res'] or 999)))
    return curta(clean(boas[0]['definicao']))
for t in termos:
    t.append(melhor(grupos.get(t[0], [])))

# ---- cruzamento dicionário x conarq
cruz = [[c['codigo'], clean(c['termo']), c['situacao'], c['definido'], c['ocorrencias'],
         c['resolucoes'], c['convergencia']] for c in d['cruzamento']]

# As abas "Linhas retiradas", "Equilíbrio dos ramos" e os dois "Leia-me" são de trabalho: não são publicadas.

# ---- indicadores e séries dos gráficos (recalculados dos dados)
S = d['sintese_raw']
def tabela(i0, i1):
    out = []
    for r in S[i0:i1]:
        cells = [c for c in r if c]
        if len(cells) >= 2: out.append([cells[0], int(float(cells[-1]))])
    return out

kpis = [
    ['Resoluções examinadas', 60], ['Com terminologia', 31], ['Ocorrências compiladas', 2085],
    ['Termos distintos', 1491], ['Anel nuclear', 747], ['Verbetes a harmonizar', 74],
    ['Candidatos prioritários', 101],
]
por_ramo = []
for r in S[7:15]:
    c = [x for x in r if x]
    por_ramo.append([ramo_n(c[0]), int(c[1]), int(c[2]), int(c[3])])
graficos = {
    'ramo_anel': por_ramo,
    'encaminhamento': tabela(18, 23),
    'convergencia': tabela(26, 30),
    'tipo': tabela(32, 37),
    'formais': tabela(39, 44),
    'por_res': [[c[0].replace('Res. nº ',''), int(float(c[1]))] for c in
                ([x for x in r if x] for r in S[46:76]) if len(c) >= 2 and c[0].startswith('Res')],
    'notaRes': S[76][1] if len(S[76]) > 1 and S[76][1] else [x for x in S[76] if x][0],
}

core = {'ramos': RAMOS, 'arvore': arvore, 'verbetes': verbetes, 'resolucoes': resolucoes,
        'termos': termos, 'cruz': cruz, 'kpis': kpis, 'graficos': graficos,
        'equiv': {nz(k): v for k, v in EQUIV.items()}}

# ---- ocorrências (arquivo separado, carregado sob demanda; conferência e observação não são publicadas)
oc = [[clean(c['termo']), clean(c['como_consta']), clean(c['definicao']), c['res'],
       clean(c['fonte_doc']), clean(c['local']), c['tipo'], c['anel'], clean(c['superordenado']),
       c['i_repete'], c['i_artigo'], c['i_periodos'], c['i_exemplos'], c['i_negativa'],
       c['extensao'], '', clean(c['outras']), clean(c['fonte_citada']),
       clean(c['relacao']), ''] for c in d['compilacao']]

# ---- trava: nada de trabalho interno pode ir para os arquivos publicados
# Procura os nomes da equipe e as marcas em tudo o que será gravado. A coluna Fonte dos verbetes fica de
# fora, porque ali os nomes são de autores de obras citadas (referência bibliográfica).
_proc = re.compile('|'.join(re.escape(x) for x in EQUIPE + MARCAS), re.I)
sobras = []
def confere(onde, valor):
    for m in _proc.finditer(str(valor)):
        t = str(valor)
        sobras.append('%s: …%s…' % (onde, t[max(0, m.start()-50):m.end()+50].replace('\n', ' ')))
for v in verbetes:
    for i, x in enumerate(v):
        if i != 3: confere('verbete %s, coluna %d' % (v[0], i), x)
        elif any(m.lower() in x.lower() for m in MARCAS): sobras.append('verbete %s, fonte: %s' % (v[0], x[:120]))
for nome, linhas in [('árvore', arvore), ('resoluções', resolucoes), ('termos', termos), ('cruzamento', cruz), ('ocorrências', oc)]:
    for l in linhas:
        for i, x in enumerate(l): confere('%s %s, coluna %d' % (nome, l[0], i), x)
confere('indicadores', json.dumps([kpis, graficos], ensure_ascii=False))
if sobras:
    print('\nATENÇÃO: sobrou anotação de trabalho nos dados. Nada foi gravado.')
    for s in sobras[:40]: print('  -', s)
    raise SystemExit(1)

with open(OUT+'core.js','w') as f:
    f.write('window.CORE=' + json.dumps(core, ensure_ascii=False, separators=(',',':')) + ';')
with open(OUT+'../data/ocorrencias.json','w') as f:
    json.dump({'rows': oc}, f, ensure_ascii=False, separators=(',',':'))

import os
print('core.js', os.path.getsize(OUT+'core.js')//1024, 'KB')
print('ocorrencias.json', os.path.getsize(OUT+'../data/ocorrencias.json')//1024, 'KB')
print('ramos:', RAMOS)
print('por_res count:', len(graficos['por_res']), graficos['por_res'][:3])
print('kpis ok, graficos keys:', {k: len(v) for k,v in graficos.items()})
print('assinaturas retiradas em %d verbetes: %s' % (len(set(alteracoes)), ', '.join(sorted(set(alteracoes)))))
print('situação no dicionário atualizada em %d termos das resoluções: %s' % (len(atualizados), ', '.join(atualizados)))
print('notas de escopo publicadas: %d de %d células preenchidas' % (len(notas_usadas), sum(1 for v in d['verbetes'] if clean(v['escopo']))))
