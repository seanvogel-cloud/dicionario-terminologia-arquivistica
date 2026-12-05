"""Exporta a árvore de domínio que está no app para uma planilha (.xlsx).

uso: python3 fonte/exportar_arvore.py <versão da árvore> [arquivo de saída]
ex.: python3 fonte/exportar_arvore.py 0.4

Lê os dados já gerados (fonte/core.js) e os ajustes (fonte/ajustes.json). Os códigos saem como texto,
para o Excel não os converter em datas. Não leva observações de trabalho.
"""
import json, os, re, sys, unicodedata, collections
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side

F = os.path.dirname(os.path.abspath(__file__))
if len(sys.argv) < 2:
    sys.exit('uso: python3 fonte/exportar_arvore.py <versão da árvore> [arquivo de saída]')
VERSAO = sys.argv[1]
SAIDA = sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(F), 'arvore', 'Arvore_de_dominio_versao_%s.xlsx' % VERSAO)

core = json.loads(open(os.path.join(F, 'core.js'), encoding='utf-8').read()[len('window.CORE='):-1])
aj = json.load(open(os.path.join(F, 'ajustes.json'), encoding='utf-8'))['arvore']

def nz(t):
    t = unicodedata.normalize('NFD', str(t).lower())
    return re.sub(r'\s+', ' ', ''.join(c for c in t if unicodedata.category(c) != 'Mn')).strip()

RAMO = {r['n']: '%s %s' % (r['n'], r['nome']) for r in core['ramos']}
ANTES = {novo: antigo for antigo, novo in core.get('renumeracao', {}).items()}   # código atual -> código na planilha
RENOMEADO = {nz(r['para']): r['de'] for r in aj.get('renomear', [])}
INCLUIDO = {nz(r['termo']) for r in aj.get('incluir', [])}
VERBETE = {nz(v[0]) for v in core['verbetes']}
REMISSIVAS = collections.defaultdict(list)
for nome, cods in core.get('remete', {}).items():
    for c in cods: REMISSIVAS[c].append(nome)
NO = {a[0]: a for a in core['arvore']}

fino = Side(style='thin', color='C9D3E8')
MARINHO, CLARO = '0A1B4D', 'E2EBFB'
wb = Workbook()
ws = wb.active
ws.title = 'Árvore de domínio - ver %s' % VERSAO
ws['A1'] = 'Domínio: Arquivologia. Árvore de domínio, versão %s (tabela de conteúdo com notação decimal)' % VERSAO
ws['A1'].font = Font(bold=True, size=12)
ws['A2'] = ('Regras: cada termo figura em uma única ramificação; os termos estão em ordem alfabética sob cada ramo e sub-ramo '
            '(os quatro sub-ramos do ramo 6 mantêm a ordem própria); a notação é decimal. Todo verbete do dicionário tem posição: '
            'como nó ou como remissiva, que fica junto do termo para o qual remete. A coluna Observação registra o que mudou em '
            'relação à numeração usada no diagnóstico das resoluções (árvore 0.2). A coluna Código está formatada como texto, para o Excel não converter os códigos em datas.')
ws['A2'].alignment = Alignment(wrap_text=True, vertical='top')
ws.merge_cells('A1:G1'); ws.merge_cells('A2:G2'); ws.row_dimensions[2].height = 64
CAB = ['Código', 'Termo (indentado conforme o nível)', 'Ramo', 'Classificação', 'Observação', 'Remissivas (verbetes que remetem a este termo)', 'Relação com o termo superior']
for j, x in enumerate(CAB, 1):
    c = ws.cell(4, j, x); c.font = Font(bold=True, color='FFFFFF'); c.fill = PatternFill('solid', fgColor=MARINHO)
    c.alignment = Alignment(wrap_text=True, vertical='center')
mudancas = []
for i, a in enumerate(core['arvore'], 5):
    cod, termo, ramo, classe = a[0], a[1], a[2], a[3]
    raiz, k, obs = '.' not in cod, nz(termo), []
    if not raiz:
        antes = ANTES.get(cod)
        if k in INCLUIDO:
            obs.append('Termo incluído.'); mudancas.append(['Incluído', termo, '', cod, ''])
        if k in RENOMEADO:
            obs.append('Nó renomeado; antes: %s.' % RENOMEADO[k]); mudancas.append(['Renomeado', termo, antes or cod, cod, 'Antes: ' + RENOMEADO[k]])
        if antes:
            obs.append('Código anterior: %s.' % antes)
            if k not in RENOMEADO: mudancas.append(['Código alterado', termo, antes, cod, ''])
        if k not in VERBETE: obs.append('Nó sem verbete no dicionário.')
    linha = [cod, termo, '' if raiz else RAMO.get(ramo, ''), classe, ' '.join(obs), '; '.join(REMISSIVAS.get(cod, [])), a[4] if len(a) > 4 else '']
    for j, x in enumerate(linha, 1):
        c = ws.cell(i, j, x or None)
        c.alignment = Alignment(wrap_text=True, vertical='top', indent=2 * max(cod.count('.') - 1, 0) if j == 2 else 0)
        c.border = Border(bottom=fino)
        if raiz: c.font = Font(bold=True); c.fill = PatternFill('solid', fgColor=CLARO)
    ws.cell(i, 1).number_format = '@'
for col, w in zip('ABCDEFG', [12, 52, 40, 20, 54, 44, 26]): ws.column_dimensions[col].width = w
ws.freeze_panes = 'C5'
ws.auto_filter.ref = 'A4:G%d' % (4 + len(core['arvore']))

def aba(nome, cab, linhas, larguras, nota):
    w = wb.create_sheet(nome)
    w['A1'] = nota; w['A1'].font = Font(italic=True, color='36415F'); w['A1'].alignment = Alignment(wrap_text=True, vertical='top')
    w.merge_cells(start_row=1, start_column=1, end_row=1, end_column=len(cab)); w.row_dimensions[1].height = 32
    for j, x in enumerate(cab, 1):
        c = w.cell(2, j, x); c.font = Font(bold=True, color='FFFFFF'); c.fill = PatternFill('solid', fgColor=MARINHO)
    for r, l in enumerate(linhas, 3):
        for j, x in enumerate(l, 1):
            c = w.cell(r, j, x or None); c.alignment = Alignment(wrap_text=True, vertical='top'); c.border = Border(bottom=fino)
            c.number_format = '@'
    for j, wd in enumerate(larguras): w.column_dimensions['ABCDEFG'[j]].width = wd
    w.freeze_panes = 'A3'

rem = [[nome, ' e '.join(NO[c][1] for c in cods), ' e '.join(cods), 'Remissiva' if '.' in cods[0] else 'Designa o próprio ramo']
       for nome, cods in sorted(core.get('remete', {}).items(), key=lambda x: nz(x[0]))]
aba('Remissivas', ['Verbete', 'Fica junto de', 'Código', 'Tipo'], rem, [40, 52, 16, 24],
    'Verbetes que não têm nó próprio: ficam na árvore junto do termo para o qual remetem.')
ordem = {'Incluído': 0, 'Renomeado': 1, 'Código alterado': 2}
mudancas.sort(key=lambda r: (ordem[r[0]], [int(x) for x in r[3].split('.')]))
aba('Mudanças', ['Mudança', 'Termo', 'Código anterior', 'Código atual', 'Detalhe'], mudancas, [18, 50, 16, 14, 40],
    'O que mudou em relação à numeração usada no diagnóstico das resoluções (árvore 0.2).')
os.makedirs(os.path.dirname(SAIDA), exist_ok=True)
wb.save(SAIDA)
print('%s: %d nós, %d remissivas, %d mudanças' % (os.path.relpath(SAIDA), len(core['arvore']), len(rem), len(mudancas)))
