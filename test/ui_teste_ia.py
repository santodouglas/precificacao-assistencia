import json, re, sys
from playwright.sync_api import sync_playwright
ok=bad=0
def check(n,c,x=""):
    global ok,bad
    if c: ok+=1; print("  ok  ",n)
    else: bad+=1; print("  FALHOU",n,x)
with sync_playwright() as p:
    b=p.chromium.launch(); pg=b.new_page(viewport={"width":1000,"height":900})
    erros=[]; pg.on("pageerror",lambda e:erros.append(str(e)))
    chamadas=[]
    modo={"v":"fixo"}
    def api(route):
        req=route.request; h=req.headers; body=json.loads(req.post_data or "{}")
        chamadas.append((h.get("x-acesso"),body))
        if h.get("x-acesso")!="segredo123":
            return route.fulfill(status=401,content_type="application/json",body=json.dumps({"erro":"acesso negado"}))
        if modo["v"]=="limite" and len(chamadas)>3:
            return route.fulfill(status=429,content_type="application/json",body=json.dumps({"erro":"limite grátis do Gemini atingido"}))
        route.fulfill(status=200,content_type="application/json",body=json.dumps({"custo_min":100,"custo_max":200,"confianca":"media","obs":"","modelo_ia":"x"}))
    pg.route("**/api/estimar",api)
    pg.goto("http://127.0.0.1:8765/teste-ia.html"); pg.wait_for_timeout(500)
    msg=pg.inner_text("#msgDados"); print("  ",msg)
    check("dados.json real lido",bool(re.search(r"\d+ modelos",msg)),msg)
    # precisão da regra de vizinhos com custos REAIS (todos os pares)
    r=pg.evaluate("""()=>{var t=pares('ambos'),out=[];t.forEach(function(x){var v=vizinhos(x.k,x.g);out.push({iph:x.iph,label:x.label,g:x.g,real:x.real,v:v?{c:v.centro,lo:v.lo,hi:v.hi}:null})});return out}""")
    def resumo(l,nome):
        com=[x for x in l if x["v"]]; 
        if not com: print(f"   {nome}: {len(l)} pares, 0 estimados"); return
        err=[abs(x["v"]["c"]-x["real"])/x["real"]*100 for x in com]
        dentro=sum(1 for x in com if x["v"]["lo"]<=x["real"]<=x["v"]["hi"])
        print(f"   {nome}: {len(l)} pares com custo real; estimou {len(com)}; erro medio {sum(err)/len(err):.0f}%; max {max(err):.0f}%; real dentro da faixa {dentro}/{len(com)}")
    resumo(r,"TODOS"); resumo([x for x in r if x["iph"]],"iPhone"); resumo([x for x in r if not x["iph"]],"Android")
    json.dump(r,open("/tmp/vizinhos_real.json","w"))
    # senha errada
    pg.fill("#senha","errada"); pg.fill("#tQtd","4"); pg.fill("#tPausa","1"); pg.click("#btnRodar"); pg.wait_for_timeout(1500)
    check("senha errada: teste para com mensagem de acesso negado","acesso negado" in pg.inner_text("#msgTeste"),pg.inner_text("#msgTeste"))
    # teste normal
    chamadas.clear(); pg.fill("#senha","segredo123"); pg.fill("#tQtd","6"); pg.fill("#tPausa","1"); pg.select_option("#tEsc","ambos"); pg.click("#btnRodar")
    pg.wait_for_function("document.getElementById('btnRodar').disabled===false",timeout=30000)
    linhas=pg.locator("#corpo tr").count()
    check("rodou 6 casos",linhas==6 and len(chamadas)==6,(linhas,len(chamadas)))
    check("só modelo e qualidade são enviados",all(set(c[1].keys())=={"modelo","qualidade"} for c in chamadas),chamadas)
    check("senha vai no cabeçalho x-acesso",all(c[0]=="segredo123" for c in chamadas))
    check("nenhum custo real é enviado ao servidor",not any(re.search(r"\d{3}",json.dumps(c[1])) for c in chamadas),chamadas)
    tab=pg.inner_text("#tab"); check("tabela mostra faixa do Gemini R$ 100 – R$ 200","R$ 100 – R$ 200" in tab,tab[:200])
    check("resumo aparece",pg.inner_text("#resumo").strip()!="")
    check("botão copiar habilitado",pg.is_enabled("#btnCopiar"))
    # erro de limite no meio
    chamadas.clear(); modo["v"]="limite"; pg.fill("#tQtd","8"); pg.click("#btnRodar")
    pg.wait_for_function("document.getElementById('btnRodar').disabled===false",timeout=30000)
    m=pg.inner_text("#msgTeste"); check("limite 429: para e mantém resultado parcial","Parou" in m and "limite" in m and pg.locator("#corpo tr").count()>=3,m)
    # avulsa
    modo["v"]="fixo"; pg.fill("#aModelo","iPhone 12"); pg.click("#btnAvulsa"); pg.wait_for_timeout(500)
    m=pg.inner_text("#msgAvulsa"); check("consulta avulsa mostra faixa e vizinhos","Gemini: R$ 100 a R$ 200" in m and "vizinhos" in m,m)
    # injeção de HTML no nome
    pg.fill("#aModelo","<img src=x onerror=window.__x=1>"); pg.click("#btnAvulsa"); pg.wait_for_timeout(300)
    check("HTML digitado não vira elemento",pg.evaluate("!window.__x && document.querySelectorAll('#msgAvulsa img').length===0"))
    check("sem erros de JavaScript",not erros,erros)
    pg.screenshot(path="/tmp/teste_ia.png",full_page=True)
    b.close()
print(f"\n{ok} ok, {bad} falhas"); sys.exit(1 if bad else 0)
