import ast,re,posixpath
from pathlib import PurePosixPath

def build(files):
    edges=[]; routes=[]; requests=[]; trees={}; symbols=[]; issues=[]
    active={k:v for k,v in files.items() if not k.endswith(('.md','.json'))}
    def add(a,b,line,kind,label,method='',route=''):
        e=dict(source=a,target=b,line=line,kind=kind,label=label,method=method,route=route)
        if a!=b and e not in edges: edges.append(e)
    def resolve(a,ref):
        ref=ref.split('?')[0].split('#')[0]; ref=ref.lstrip('/') if ref.startswith('/') else posixpath.normpath(posixpath.join(posixpath.dirname(a),ref))
        matches=[k for k in active if k==ref or k.endswith('/'+ref) or k.endswith('/'+ref.lstrip('./'))]
        if not matches:
            matches=[k for k in active if k.endswith('/'+PurePosixPath(ref).name) or k==PurePosixPath(ref).name]
        return matches[0] if len(matches)==1 else None
    for f,s in active.items():
        if f.endswith('.py'):
            try: trees[f]=ast.parse(s)
            except SyntaxError as e: issues.append(dict(file=f,line=e.lineno,message=e.msg)); continue
            for n in ast.walk(trees[f]):
                if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef,ast.ClassDef)):
                    symbols.append(dict(file=f,name=n.name,line=n.lineno,kind=type(n).__name__))
                    for d in getattr(n,'decorator_list',[]):
                        if isinstance(d,ast.Call) and isinstance(d.func,ast.Attribute) and d.func.attr in ('get','post','put','delete','patch') and d.args and isinstance(d.args[0],ast.Constant) and isinstance(d.args[0].value,str): routes.append((f,d.func.attr.upper(),d.args[0].value,n.name,n.lineno))
                if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id in ('eval','exec'): issues.append(dict(file=f,line=n.lineno,message='Review dynamic code execution'))
        for i,l in enumerate(s.splitlines(),1):
            if f.endswith(('.html','.js','.ts','.jsx','.tsx')):
                for m in re.finditer(r'''(?:src|href)\s*=\s*["']([^"']+)["']|(?:from\s*|import\s*)["'](\.[^"']+)["']''',l):
                    ref=m.group(1) or m.group(2)
                    if '://' in ref: continue
                    b=resolve(f,ref) or resolve(f,ref+'.js')
                    if b: add(f,b,i,'Asset / import','Load '+PurePosixPath(b).name)
                for m in re.finditer(r'''fetch\s*\(\s*["'](/[^"']*)["']|axios\.(get|post|put|delete|patch)\s*\(\s*["'](/[^"']*)["']''',l):
                    method=(m.group(2) or 'GET').upper(); tail=s.splitlines()[i-1:i+5]; opt=re.search(r'''method\s*:\s*["'](GET|POST|PUT|DELETE|PATCH)["']''','\n'.join(tail),re.I)
                    if m.group(1) and opt: method=opt.group(1).upper()
                    requests.append((f,i,method,m.group(1) or m.group(3)))
    for f,t in trees.items():
        imports={}
        for n in ast.walk(t):
            if isinstance(n,(ast.Import,ast.ImportFrom)):
                for a in n.names:
                    mod=(n.module or a.name) if isinstance(n,ast.ImportFrom) else a.name
                    b=resolve(f,mod.replace('.','/')+'.py') or resolve(f,mod.replace('.','/')+'/__init__.py')
                    if b and b!=f: imports[a.asname or a.name.split('.')[0]]=b; add(f,b,n.lineno,'Import','Import '+mod)
            if isinstance(n,ast.Constant) and isinstance(n.value,str) and n.value.endswith(('.html','.css','.js')):
                b=resolve(f,n.value)
                if b: add(f,b,n.lineno,'Resource','Serve / reference '+PurePosixPath(b).name)
        for n in ast.walk(t):
            if isinstance(n,ast.Call):
                fn=n.func; key=fn.id if isinstance(fn,ast.Name) else fn.value.id if isinstance(fn,ast.Attribute) and isinstance(fn.value,ast.Name) else ''
                if key in imports: add(f,imports[key],n.lineno,'Function call',ast.unparse(fn)+'()')
    for f,i,m,r in requests:
        for b,method,path,fn,line in routes:
            if m==method and r.split('?')[0]==path: add(f,b,i,'HTTP request',m+' '+r+' → '+fn+'()',m,r)
    flows=[]
    for e in edges:
        if e['kind']!='HTTP request': continue
        steps=[e]; seen={e['source'],e['target']}
        def follow(f):
            for x in edges:
                if x['source']==f and x['kind']=='Function call' and x['target'] not in seen:
                    seen.add(x['target']); steps.append(x); follow(x['target']); steps.append(dict(source=x['target'],target=f,line=x['line'],kind='Return',label='Possible function return'))
        follow(e['target']); steps.append(dict(source=e['target'],target=e['source'],line=e['line'],kind='Response',label='Possible HTTP response'))
        flows.append(dict(name=e['method']+' '+e['route'],steps=steps))
    if not flows:
        flows=[dict(name='Static connection: '+e['label'],steps=[e]) for e in edges if e['kind']!='Import'] or [dict(name='Static import: '+e['label'],steps=[e]) for e in edges]
    return dict(files=list(files),edges=edges,symbols=symbols,issues=issues,steps=[],flows=flows)

_base=build
def build(files):
    result=_base(files)
    roles={}; entries=[]; queries=[]
    for f,s in files.items():
        ext=PurePosixPath(f).suffix.lower()
        roles[f]='Frontend' if ext in ('.html','.css','.js','.jsx','.tsx','.ts') else 'Database' if ext=='.sql' else 'Documentation' if ext=='.md' else 'Configuration' if ext=='.json' else 'Backend / source'
        if ext=='.py' and re.search(r'__name__\s*==\s*[\"\']__main__[\"\']',s): entries.append(f)
        if ext=='.html': entries.append(f)
        for i,line in enumerate(s.splitlines(),1):
            if re.search(r'\b(SELECT\s+.+\s+FROM|INSERT\s+INTO|UPDATE\s+\w+\s+SET|DELETE\s+FROM|CREATE\s+TABLE)\b',line,re.I):
                queries.append(dict(file=f,line=i,text=line.strip()[:300]))
    result.update(roles=roles,entries=entries,queries=queries)
    return result
