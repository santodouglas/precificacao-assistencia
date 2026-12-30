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
    penduradas=[]
    def L(q,a,b,conf="media",eq="eq "):
        return {"qualidade":q,"existe":True,"custo_min":a,"custo_max":b,"confianca":conf,"equivalente":eq+q,"obs":""}
    def N(q): return {"qualidade":q,"existe":False}
    TAB={"v":None}
    def tabela_para(modelo):
        if TAB["v"]: return TAB["v"]
        if modelo.lower().startswith("iphone"):
            return {"aparelho_tipo":"iphone","linhas":[L("OLED",200,260),N("Premium"),L("Diamond",120,150),L("Vivid",100,130),N("Incell")]}
        return {"aparelho_tipo":"android","linhas":[L("OLED",150,200),L("Premium",60,90),L("Diamond",90,110),L("Vivid",100,120,"alta"),L("Incell",40,60,"baixa")]}
    def api(route):
        req=route.request; h=req.headers; body=json.loads(req.post_data or "{}")
        chamadas.append((h.get("x-acesso"),body))
        if h.get("x-acesso")!="segredo123":
            return route.fulfill(status=401,content_type="application/json",body=json.dumps({"erro":"acesso negado"}))
        if modo["v"]=="pendurado":
            penduradas.append(route); return
        if modo["v"]=="503":
            return route.fulfill(status=503,content_type="application/json",body=json.dumps({"erro":"A IA está sobrecarregada agora. Tente de novo em instantes.","detalhe":"503 do Google.","historico":["gemini-3.6-flash: 503 sobrecarregado (1 s)","gemini-3.5-flash-lite: 503 sobrecarregado (1 s)"]}))
        if modo["v"]=="404":
            return route.fulfill(status=502,content_type="application/json",body=json.dumps({"erro":"A IA não está disponível no momento. Avise o gerente.","detalhe":"nenhum modelo da lista respondeu (404). Defina GEMINI_MODEL na Vercel.","historico":["gemini-3.6-flash: 404 modelo não encontrado (0 s)"]}))
        if "qualidade" not in body:
            return route.fulfill(status=200,content_type="application/json",body=json.dumps(dict(tabela_para(body["modelo"]),modelo_ia="gemini-teste",uso={"pensou":7,"saida":300},historico=["gemini-teste: ok (3 s)"])))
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
    # ---------- consulta avulsa (tabela) ----------
    modo["v"]="fixo"; chamadas.clear()
    check("tela: só campo de modelo (sem seleção de qualidade) e botão 'Perguntar à IA'",pg.locator("#aQual").count()==0 and pg.inner_text("#btnAvulsa").strip()=="Perguntar à IA")
    check("Cancelar e Ocultar custo começam escondidos",not pg.is_visible("#btnCancelar") and not pg.is_visible("#btnOcultar"))
    pg.fill("#aModelo","iPhone 12"); pg.click("#btnAvulsa"); pg.wait_for_selector("#resAvulsa table.tabq",timeout=5000)
    check("avulsa envia só o modelo (sem qualidade)",chamadas and chamadas[-1][1]=={"modelo":"iPhone 12"},chamadas)
    linhas=pg.locator("#resAvulsa table.tabq tbody tr")
    check("tabela tem 5 linhas na ordem OLED, Premium, Diamond, Vivid, Incell",linhas.count()==5 and [x.strip() for x in pg.locator("#resAvulsa table.tabq tbody tr td:first-child").all_inner_texts()]==["OLED","Premium","Diamond","Vivid","Incell"])
    tabela=pg.inner_text("#resAvulsa")
    check("iPhone: Premium e Incell aparecem como 'não existe'",tabela.count("não existe para este aparelho")==2,tabela)
    # preço pela regra do app: iPhone OLED custo 200-260 => 200*2,5=500 .. 260*3=780
    check("iPhone OLED: custo R$ 200 a R$ 260 -> preço R$ 500 a R$ 780","R$ 200 a R$ 260" in tabela and "R$ 500 a R$ 780" in tabela,tabela)
    check("iPhone: todas as linhas com ⚠ e aviso de 'sem validação'",pg.locator("#resAvulsa td.av .alerta").count()==3 and "iPhone: IA ainda sem validação" in tabela)
    check("frase 'Custo é interno' aparece","Custo é interno: não informe este valor ao cliente" in tabela)
    check("mostra tempo, modelo usado e raciocínio","IA: gemini-teste" in pg.inner_text("#msgAvulsa") and "raciocínio 7 tokens" in pg.inner_text("#msgAvulsa"),pg.inner_text("#msgAvulsa"))
    check("sucesso: tentativas ficam no detalhe técnico recolhido","gemini-teste: ok" in pg.text_content("#detAvulsa") and pg.locator("#detAvulsa details").count()==1)
    check("Cancelar some ao terminar e Ocultar custo aparece",not pg.is_visible("#btnCancelar") and pg.is_visible("#btnOcultar"))
    # referências: anterior e seguinte com custos reais
    ref=pg.evaluate("(function(){var r=referencias('iphone 12');return {a:r.ant&&IDX[r.ant.k].label,s:r.seg&&IDX[r.seg.k].label}})()")
    check("referências do iPhone 12 acham o 11 e o 13",ref["a"] and ref["s"] and "11" in ref["a"] and "13" in ref["s"],ref)
    rt=pg.inner_text("#resAvulsa .refs")
    check("referências mostram Anterior, Este modelo e Seguinte com custo real","Anterior" in rt and "Seguinte" in rt and "Este modelo" in rt and "R$" in rt,rt)
    # ocultar custo
    pg.click("#btnOcultar"); 
    check("Ocultar custo esconde custo, referências, 'o que a IA encontrou' e o motivo do ⚠",not pg.is_visible("#resAvulsa th.interno") and not pg.is_visible("#resAvulsa .refs") and not pg.is_visible("#resAvulsa td.eq") and not pg.is_visible("#resAvulsa .motivo"))
    ocu=pg.inner_text("#resAvulsa")
    check("com custo oculto: sobra qualidade, preço e ⚠","R$ 500 a R$ 780" in ocu and "R$ 200 a R$ 260" not in ocu and pg.inner_text("#btnOcultar")=="Mostrar custo",ocu)
    pg.click("#btnOcultar"); check("Mostrar custo traz tudo de volta",pg.is_visible("#resAvulsa .refs") and "R$ 200 a R$ 260" in pg.inner_text("#resAvulsa"))
    # Android: regras de preço e ⚠
    pg.fill("#aModelo","zzz 9"); pg.press("#aModelo","Enter"); pg.wait_for_function("document.querySelector('#resAvulsa').innerText.indexOf('Premium')>=0 && document.querySelector('#resAvulsa').innerText.indexOf('iPhone')<0",timeout=5000)
    linhas={}
    for tr in pg.locator("#resAvulsa table.tabq tbody tr").all():
        c=[x.strip() for x in tr.locator("td").all_inner_texts()]; linhas[c[0]]=c
    check("Enter no campo também pergunta",True)
    check("Android OLED 150-200 -> R$ 420 a R$ 520 (regra OLED: ×2 + 120)",linhas["OLED"][2]=="R$ 420 a R$ 520",linhas["OLED"])
    check("Premium usa a regra do Incell: custo abaixo de 100 = R$ 260 fixo",linhas["Premium"][2]=="R$ 260",linhas["Premium"])
    check("Diamond 90-110 usa a regra do Vivid e a faixa sai em ordem (R$ 300 a R$ 320)",linhas["Diamond"][2]=="R$ 300 a R$ 320",linhas["Diamond"])
    check("confiança alta + faixa estreita + sem custos vizinhos = 'ok' sem ⚠","ok" in linhas["Vivid"][3] and "⚠" not in linhas["Vivid"][3],linhas["Vivid"])
    check("confiança baixa -> ⚠ e motivo","⚠" in linhas["Incell"][3] and "confiança baixa" in linhas["Incell"][3],linhas["Incell"])
    TAB["v"]={"aparelho_tipo":"android","linhas":[L("OLED",150,400,"alta"),N("Premium"),N("Diamond"),N("Vivid"),N("Incell")]}
    pg.fill("#aModelo","zzz 8"); pg.click("#btnAvulsa"); pg.wait_for_function("document.querySelector('#resAvulsa').innerText.indexOf('R$ 150 a R$ 400')>=0",timeout=5000)
    check("faixa larga (>1,5x) -> ⚠ e motivo","faixa de custo larga" in pg.inner_text("#resAvulsa td.av"),pg.inner_text("#resAvulsa td.av"))
    TAB["v"]=None
    # linha sem estimativa
    TAB["v"]={"aparelho_tipo":"android","linhas":[{"qualidade":"OLED","existe":True,"sem_estimativa":True,"equivalente":""},L("Premium",100,120,"alta"),N("Diamond"),N("Vivid"),N("Incell")]}
    pg.fill("#aModelo","zzz 10"); pg.click("#btnAvulsa"); pg.wait_for_function("document.querySelector('#resAvulsa').innerText.indexOf('sem estimativa')>=0",timeout=5000)
    check("sem_estimativa mostra 'sem estimativa' e pede o gerente","pergunte ao gerente" in pg.inner_text("#resAvulsa"))
    # divergência dos custos vizinhos -> ⚠ (modelo que tem anterior e seguinte nos seus custos reais)
    alvo=pg.evaluate("(function(){var ks=Object.keys(IDX);for(var i=0;i<ks.length;i++){if(ks[i].indexOf('iphone')>=0)continue;var gs=['oled','vivid','incell'];for(var j=0;j<gs.length;j++){var v=vizinhos(ks[i],gs[j]);if(v)return {label:IDX[ks[i]].label,g:gs[j],c:v.centro}}}return null})()")
    nomeq={"oled":"OLED","vivid":"Vivid","incell":"Incell"}[alvo["g"]]
    longe=round(alvo["c"]*2); perto=round(alvo["c"])
    TAB["v"]={"aparelho_tipo":"android","linhas":[dict(L("OLED",1,1),qualidade=nomeq,custo_min=longe-5,custo_max=longe+5,confianca="alta"),N("Premium") if nomeq!="Premium" else N("OLED"),N("Diamond"),N("Vivid") if nomeq!="Vivid" else N("Incell"),N("Incell") if nomeq!="Incell" else N("Vivid")]}
    pg.fill("#aModelo",alvo["label"]); pg.click("#btnAvulsa"); pg.wait_for_function("document.querySelector('#resAvulsa').innerText.indexOf('R$')>=0",timeout=5000)
    check("custo da IA muito diferente dos seus custos vizinhos -> ⚠ 'difere dos seus custos vizinhos'","difere dos seus custos vizinhos" in pg.inner_text("#resAvulsa table.tabq"),pg.inner_text("#resAvulsa table.tabq"))
    TAB["v"]={"aparelho_tipo":"android","linhas":[dict(L("OLED",1,1),qualidade=nomeq,custo_min=perto-5,custo_max=perto+5,confianca="alta"),N("Premium") if nomeq!="Premium" else N("OLED"),N("Diamond"),N("Vivid") if nomeq!="Vivid" else N("Incell"),N("Incell") if nomeq!="Incell" else N("Vivid")]}
    pg.click("#btnAvulsa"); pg.wait_for_function("document.querySelector('#resAvulsa').innerText.indexOf('R$ %d a R$ %d')>=0"%(perto-5,perto+5),timeout=5000)
    check("custo da IA perto dos vizinhos -> sem esse motivo","difere dos seus custos vizinhos" not in pg.inner_text("#resAvulsa table.tabq"),pg.inner_text("#resAvulsa table.tabq"))
    TAB["v"]=None
    # HTML do 'equivalente' não vira elemento
    TAB["v"]={"aparelho_tipo":"android","linhas":[dict(L("OLED",150,200,"alta"),equivalente="<img src=x onerror=window.__x=1>"),N("Premium"),N("Diamond"),N("Vivid"),N("Incell")]}
    pg.fill("#aModelo","zzz 11"); pg.click("#btnAvulsa"); pg.wait_for_selector("#resAvulsa table.tabq",timeout=5000); pg.wait_for_timeout(200)
    check("HTML vindo da IA não vira elemento",pg.evaluate("!window.__x && document.querySelectorAll('#resAvulsa img').length===0"))
    TAB["v"]=None
    pg.fill("#aModelo","<img src=x onerror=window.__y=1>"); pg.click("#btnAvulsa"); pg.wait_for_timeout(400)
    check("HTML digitado não vira elemento",pg.evaluate("!window.__y && document.querySelectorAll('#msgAvulsa img, #resAvulsa img').length===0"))
    # erro do servidor aparece em vermelho
    modo["v"]="503"; pg.fill("#aModelo","iPhone 12"); pg.click("#btnAvulsa"); pg.wait_for_function("document.getElementById('msgAvulsa').innerText.indexOf('sobrecarregada')>=0",timeout=5000)
    check("erro 503 mostra a mensagem em vermelho e libera o botão","erro" in pg.get_attribute("#msgAvulsa","class") and pg.is_enabled("#btnAvulsa") and not pg.is_visible("#btnCancelar"))
    check("detalhe técnico fica recolhido (não aparece para quem atende)",pg.locator("#detAvulsa details").count()==1 and not pg.locator("#detAvulsa details").evaluate("d=>d.open") and "GEMINI" not in pg.inner_text("#msgAvulsa") and "gemini-3.6-flash: 503" not in pg.inner_text("#msgAvulsa"))
    pg.click("#detAvulsa summary"); check("abrindo o detalhe aparecem as tentativas","gemini-3.5-flash-lite: 503" in pg.inner_text("#detAvulsa"))
    modo["v"]="404"; pg.click("#btnAvulsa"); pg.wait_for_function("document.getElementById('msgAvulsa').innerText.indexOf('Avise o gerente')>=0",timeout=5000)
    check("modelo não encontrado: a tela mostra só 'Avise o gerente', sem falar de Vercel ou GEMINI_MODEL","Vercel" not in pg.inner_text("#msgAvulsa") and "GEMINI_MODEL" not in pg.inner_text("#msgAvulsa") and "GEMINI_MODEL" not in pg.inner_text("#resAvulsa"))
    # ---------- cancelar ----------
    modo["v"]="pendurado"; chamadas.clear(); pg.fill("#aModelo","iPhone 12"); pg.click("#btnAvulsa"); pg.wait_for_timeout(400)
    check("durante a busca: 'Perguntando', botão travado e Cancelar visível",pg.inner_text("#msgAvulsa").startswith("Perguntando") and pg.is_disabled("#btnAvulsa") and pg.is_visible("#btnCancelar"))
    pg.click("#btnCancelar"); pg.wait_for_timeout(300)
    check("Cancelar: mensagem, botão liberado, Cancelar some, sem tabela",pg.inner_text("#msgAvulsa")=="Consulta cancelada." and pg.is_enabled("#btnAvulsa") and not pg.is_visible("#btnCancelar") and pg.locator("#resAvulsa table").count()==0,pg.inner_text("#msgAvulsa"))
    # a requisição cancelada não 'volta' depois: pergunta de novo normalmente
    modo["v"]="fixo"; pg.fill("#aModelo","iPhone 12"); pg.click("#btnAvulsa"); pg.wait_for_selector("#resAvulsa table.tabq",timeout=5000)
    check("depois de cancelar dá para perguntar de novo",pg.locator("#resAvulsa table.tabq tbody tr").count()==5)
    # Parar também cancela a chamada em andamento do teste automático
    modo["v"]="pendurado"; pg.fill("#tQtd","4"); pg.click("#btnRodar"); pg.wait_for_timeout(500)
    pg.click("#btnParar"); pg.wait_for_function("document.getElementById('btnRodar').disabled===false",timeout=5000)
    check("Parar interrompe a consulta em andamento do teste automático","Parado pelo usuário" in pg.inner_text("#msgTeste"),pg.inner_text("#msgTeste"))
    modo["v"]="fixo"
    for rt in penduradas:
        try: rt.abort()
        except Exception: pass
    check("sem erros de JavaScript",not erros,erros)
    pg.screenshot(path="/tmp/teste_ia.png",full_page=True)
    b.close()
print(f"\n{ok} ok, {bad} falhas"); sys.exit(1 if bad else 0)
