"""Local bilingual intent routing; suggest only relevant skills, never execute external actions."""
import argparse
import re
import unicodedata
from .common import emit, read_text_limited, skills_path
from .design_workflow import plan, validate_job
from .orchestrator import load, build_plan
from .design_evaluation import string, identifier

# Positive linguistic cues are deliberately conservative and explainable.
FEATURES = {
    "typography": r"\b(?:tipografia|fuentes?|lettering|monograma|nombre|nombres|que diga|que digan|acentos?|texto|text|font|name|kerning|letras)\b",
    "color": r"\b(?:paleta|colores?|pantone|cmyk|rgb|contraste|colorimetria|morado|morada|lila|lavanda|rojo|rosa|azul|verde|amarillo|dorado|negro|blanco|purple|red|pink|blue|green|yellow|gold|palette|colour|color|icc)\b",
    "product": r"\b(?:cosmetiqueras?|cartucheras?|camisetas?|tazas?|botellas?|vasos?|bolsos?|llaveros?|etiquetas?|tumblers?|pouches?|mugs?|shirts?|bottles?|producto|product|medidas|dimensions)\b",
    "pattern": r"\b(?:patron(?:es)?|estampado repetido|motivos repetidos|seamless|pattern|motivos pequenos|fondo de elementos|huellitas|corazoncitos|repeticion|repeating)\b",
    "packaging": r"\b(?:empaques?|embalaje|cajas?|packaging|boxes?|troquel(?:es)?|dielines?|dobleces|pestanas de pegado|glue tabs)\b",
    "catalog": r"\b(?:catalogos?|marca|branding|identidad visual|catalogue|catalog|brand|ficha de producto)\b",
    "restoration": r"\b(?:sin fondo|without (?:a |the )?background|no background|fondo transparente|png transparente|transparente|quit(?:a(?:r|le|rle)?|o|amos|e|es) (?:el )?(?:fondo|borde blanco)|elimin(?:a(?:r|lo|le)?|o|amos|e|es) (?:el )?fondo|bor(?:ra(?:r)?|ro) (?:el )?fondo|borde blanco|bordes blancos|remove (?:the )?background|transparent background|restaurar|restoration|mejorar (?:la )?(?:calidad|resolucion)|alta (?:resolucion|definicion)|HD|pixelad[oa]|halos?|bordes limpios|upscale)\b",
    "generation": r"\b(?:haz(?:me)?|dame (?:un|una) (?:diseno|imagen|ilustracion)|crea(?:me|r)?|genera(?:me|r)?|disena(?:me|r)?|ilustra(?:r|me)?|dibuja(?:r|me)?|reconstru(?:ir|ye)|extra(?:e|er|eme)|saca(?:me|r)?|create|generate|draw|illustrate|extract|recreate)\b",
    "memory": r"\b(?:recuerda|como siempre|preferencias|estilo habitual|aprendizaje|remember|usual style|preferences)\b",
    "trends": r"\b(?:tendencias|lo mas actual|investiga(?:r)? estilos|trends|current styles|inspiracion actual)\b",
    "costing": r"\b(?:cotiza(?:r|cion|me)?|costos?|cuanto (?:(?:debo|puedo|deberia) )?(?:cuesta|cobrar|gasto|sale)|mano de obra|margen de ganancia|recargo|precio(?:s)?|presupuesto|cuanto (?:los |las )?vend[oe]|precio de venta|quote|pricing|costs?|markup|labor)\b",
    "mockup": r"\b(?:mockups?|montaje|como se veria|presentacion del producto|visualizacion del producto|product preview|how (?:it|this) would look)\b",
    "creative": r"\b(?:diseno|disenos|composicion|armonioso|coqueto|delicado|trazos? finos?|trazos? delgados?|jerarquia|layout|design|composition|creative|variantes?|opciones)\b",
    "print-preparation": r"\b(?:list[oa]s? para (?:imprimir|impresion)|(?:sin fondo|fondo transparente) para imprimir|imprimir|impresion|ppi|ppp|dpi|print.ready|printing|printable|estampar)\b",
    "vector-preparation": r"\b(?:svg|vector(?:es|ial|izar)?|dxf|contornos|laser|vectorize|cut paths)\b",
    "vinyl-preparation": r"\b(?:vinil(?:o|es|os)?|vinyl|depilar|depilado|plotter|rollo|escarchad[oa]|carchad[oa]|weeding|vini[l]? termo)\b",
}
TECHNIQUES = {
    "dtf-uv": r"\b(?:dtf[-\s]*uv|uv[-\s]*dtf)\b",
    "dtf-textile": r"\b(?:dtf[-\s]*(?:textile|textil)|dtf\s+(?:para|en)\s+camisetas?)\b",
    "sublimation": r"\b(?:sublimacion|sublimar|sublimable|sublimation)\b",
    "paper-print": r"\b(?:impresion (?:en|de) papel|print(?:ing)? on paper)\b",
    "printable-vinyl": r"\b(?:vinil(?:o)? imprimible|printable vinyl)\b",
    "vinyl-cut": r"\b(?:vinil(?:o)? (?:de corte|escarchad[oa]|carchad[oa]|textil|termico)|corte (?:de|en) vinil(?:o)?|cut vinyl|htv|depilar)\b",
    "laser-cut": r"\b(?:corte (?:(?:en|con|a) )?laser|cortar (?:(?:en|con|a) )?laser|laser.cut)\b",
    "laser-engrave": r"\b(?:graba(?:do|r) (?:(?:en|con|a) )?laser|laser.engrav\w*)\b",
}
REVISION=r"\b(?:solo (?:cambia(?:r)?|modifica(?:r)?|el|la)|solamente cambia(?:r)?|cambia(?:le)?|modifica(?:le)?|corrige(?:le)?|quita(?:le)?|elimina|excepto el nombre|excepto la letra|igual pero|exacto asi pero|only change|change only|change|edit|revise|fix|remove)\b"
FOLLOWUP=r"^(?:(?:si|dale|ok|listo|excelente|continua|sigue|segui|sigamos|otra|otra opcion(?: totalmente)?(?: diferente| distinta)?|haz otra|igual|asi|yes|go ahead|continue|another)[.! ,]*)+$"
ACK=r"^(?:esta perfecto|perfecto|muchas gracias|gracias|thank you|looks good)(?:[.! ,]*(?:gracias|thank you))?[.! ,]*$"
DESIGN_CONTEXT=r"\b(?:diseno|disena(?:me|r)?|imagen|ilustracion|arte|grafico|design|artwork|image|illustration|graphic|estampado|estampar|impresion|imprimir|print|printing|svg|vector(?:es|ial|izar)?|laser|vinil(?:o|es|os)?|vinyl|dtf|sublimacion|mockup|catalogos?|cosmetiqueras?|camisetas?|tazas?|botellas?|llaveros?|cartucheras?|packaging|pouch|shirt|mug|label|tipografia|font|patron|seamless|logotipo|logo|etiquetas?|tumblers?|troquel(?:es)?|dielines?|composicion(?:es)?|composition|empaques?|embalaje)\b"
NON_DESIGN=r"\b(?:base de datos|database|docker|sql server|oracle|servidor(?:es)?|monitor windows|estado de cuenta|bitcoin|migracion de servidores|sistema operativo|imagen iso|virtual machine|vmware)\b"
STRONG_DESIGN=r"\b(?:logo(?:tipo)?|dtf|vinil(?:o|es|os)?|vinyl|camisetas?|tazas?|botellas?|cosmetiqueras?|llaveros?|cartucheras?|sublimacion|mockups?|svg|dxf|artwork|grafico|catalogos?|tipografia|etiquetas?)\b"
REVIEW=r"\b(?:revisa|revisar|verifica|verificar|inspecciona|evalua|que opinas|critica|inspect|review|evaluate|check|what do you think)\b"
TUTORIAL=r"\b(?:como (?:hago para |puedo |se puede |se )?(?:quit(?:a(?:r|rle)?|o|amos)|elimin(?:a(?:r)?|o|amos)|borr(?:a(?:r)?|o)|export(?:a(?:r)?|o)|hac(?:er|e)|hago|imprim(?:ir|o|e)|recort(?:a(?:r)?|o)|seleccion(?:a(?:r)?|o)|edit(?:a(?:r)?|o)|convert(?:ir|imos)|convierto|us(?:ar|o))|paso a paso|how (?:do i|can i|to)|tutorial)\b"
MATERIAL=r"\b(?:cuant[oa]s? (?:[\w-]+ ){0,5}caben|rendimiento|aprovechamiento|how many .{0,65} fit|fit per meter|distribucion de piezas|consumo de material)\b"
EXPORT=r"\b(?:exporta(?:r|me)?|exportalo|entrega el archivo|save as|export|convierte(?:lo)? a (?:png|jpe?g|webp|pdf|svg)|guarda(?:lo)? (?:en|como) (?:png|jpe?g|webp|pdf|svg))\b"
EXPORT_FORMAT=r"\b(?:png|jpe?g|webp|pdf|svg|dxf|tiff?)\b"
MAINTENANCE=r"\b(?:auditoria|audita(?:r)?|inventario|revisa(?:r)?|actualiza(?:r)?|corrige|implementa(?:r)?|mejora(?:r)?|crea(?:r)?|pruebas?|publica(?:r)?|sube|fix|audit|update|test|implement)\b.{0,100}\b(?:skills?|repositorio|repository|pull request|github actions|codigo fuente|router|enrutador|unit tests|pruebas unitarias)\b"
EXTRACT=r"\b(?:extrae(?:me|r)?|saca(?:me|r)?|extract)\b"
NO_EDIT=r"\b(?:no (?:la |lo |las |los )?(?:modifiques|cambies|edites|hagas cambios)|do not edit|don't edit|no edits)\b"
PRESERVE=r"\b(?:lo demas igual|el resto igual|todo lo demas|sin tocar|conserva|manten|preserve|keep the rest)\b"
CONTEXT_FOLLOW=r"^[¿¡? ]*(?:y\s+|ahora\s+|entonces\s+)?(?:cuant[oa]s?|a cuanto|en cuanto|el |la |los |las |solo |igual |exacto )"
# Quoted text is literal content, never routing instruction.
QUOTED=re.compile(r'“([^”]+)”|"([^"\n]+)"|«([^»]+)»')
CLAUSES=re.compile(r"[.!?;\n,]+|\b(?:pero|sino|but|instead|y|and)\b")
NEGATION=re.compile(r"\b(?:no\s+(?:(?:quiero|necesito|hagas|hacer|incluyas|incluya|usar|uses|agregues|generes|generar|va(?:\s+para|\s+en)?|para|inventes|cambies|modifiques)\s+)?|sin\s+|without\s+|do not\s+|don't\s+|not for\s+)(?:\w+\s+){0,5}$")

def normalize(s):
    return "".join(c for c in unicodedata.normalize("NFKD",s.casefold()) if not unicodedata.combining(c))

def negated_prefix(prefix):
    # An explicit missing visual element is not a rejected production purpose.
    # Keep "no para DTF" and "sin usar DTF" negated; reset only a completed
    # sin/without noun phrase followed by a purpose marker.
    prefix=re.sub(r"\b(?:sin|without|no)\s+(?:(?:un[ao]?|el|la|the|a)\s+)?(?:fondo(?:\s+(?:blanco|negro|morado|de color))?|background|borde(?:\s+blanco)?|border|halos?|precios?|prices?|mockups?)\s+(?:para|for)\s+"," ",prefix)
    return bool(NEGATION.search(prefix))


def cues(text,pattern,negative=False):
    results=[]
    for clause in CLAUSES.split(text):
        for m in re.finditer(pattern,clause,re.I):
            negated=negated_prefix(clause[:m.start()])
            if negated==negative:
                found=m.group(0)
                if found not in results:results.append(found)
    return results

def empty(status,questions=None,reason=None):
    return {"status":status,"skills":[],"job":None,"questions":questions or [],"production_approved":False,
            "routing_trace":{"mode":"deterministic-contextual","reason":reason or status.lower()}}

def route(request,previous=None,attachment=False,memory_authorized=False,include_guidance=False):
    string(request,"request",12000)
    if type(attachment) is not bool or type(memory_authorized) is not bool:raise ValueError("Context flags must be boolean")
    if previous is not None:validate_job(previous)
    t=normalize(QUOTED.sub(" ",request)).strip()
    if re.fullmatch(ACK,t):return empty("NO_ACTION")
    follow=bool(re.fullmatch(FOLLOWUP,t))
    if follow and previous is None:return empty("CONTEXT_REQUIRED",["What previous design or task should be continued?"])
    evidence={k:cues(t,p) for k,p in FEATURES.items()}
    negatives={k:cues(t,p,True) for k,p in FEATURES.items()}
    techniques={k:cues(t,p) for k,p in TECHNIQUES.items()}
    techniques={k:v for k,v in techniques.items() if v}
    rejected_techniques={k for k,p in TECHNIQUES.items() if cues(t,p,True)}
    if cues(t,r"\bdtf\b",True) and not cues(t,r"\bdtf\b"):
        rejected_techniques.update(("dtf-textile","dtf-uv"))
    # Avoid hijacking software, banking and technical-administration turns.
    maintenance=re.search(MAINTENANCE,t)
    visual_target=bool(re.search(STRONG_DESIGN,t) and re.search(r"\b(?:logo(?:tipo)?|etiquetas?|ilustracion|artwork|mockups?|catalogos?|camisetas?|tazas?|botellas?)\b",t))
    if maintenance and not visual_target:
        return empty("NO_DESIGN_MATCH",reason="repository-maintenance")
    if re.search(NON_DESIGN,t) and not re.search(STRONG_DESIGN,t):
        return empty("NO_DESIGN_MATCH")
    tutorial=bool(cues(t,TUTORIAL))
    review=bool(cues(t,REVIEW))
    explicit_edit=bool(cues(t,REVISION))
    no_edit=bool(re.search(NO_EDIT,t))
    material=bool(cues(t,MATERIAL))
    export=bool(cues(t,EXPORT))
    extract=bool(cues(t,EXTRACT))
    continuation=bool(previous and (follow or explicit_edit or re.search(CONTEXT_FOLLOW,t) and (material or evidence["costing"] or re.search(PRESERVE,t))))
    # Review requests and instructions to preserve elements are not themselves edits.
    revision=not tutorial and not export and not no_edit and (explicit_edit or (attachment and bool(evidence["restoration"]) and not (extract or review or evidence["generation"])) or (continuation and bool(re.search(PRESERVE,t))))
    design=bool(cues(t,DESIGN_CONTEXT) or techniques or (attachment and (revision or review or export or evidence["generation"] or evidence["restoration"]) or (export and re.search(EXPORT_FORMAT,t) and not re.search(r"\b(?:pdf|documento|document|excel|word|spreadsheet)\b",t))) or continuation)
    if not design:return empty("NO_DESIGN_MATCH")
    questions=[]
    inherited=[]
    if follow:
        job={k:v for k,v in previous.items() if k in ("schema_version","deliverable","techniques","features")}
        if not memory_authorized:job["features"]=[x for x in job.get("features",[]) if x!="memory"]
        inherited=list(job.get("techniques",[]))
        out=plan(job)
        selected=out["skills"];questions=["Continue the previous applicable brief; reuse only verified current artifacts."]
    else:
        active=[k for k,v in evidence.items() if v]
        def add(*names):
            for name in names:
                if name not in active:active.append(name)
        def drop(*names):
            active[:]=[x for x in active if x not in names]
        if "memory" in active and not memory_authorized:
            drop("memory");questions.append("Private memory is not authorized; use current conversation and brief only.")
        # Detect conflicting alternatives rather than inventing a production process.
        chosen=[k for k in techniques if k not in rejected_techniques]
        ambiguous_technique=(len(chosen)>1 and bool(re.search(r"\b(?:o|or)\b",t))) or (bool(re.search(r"\bdtf\b",t)) and bool(chosen) and not any(k.startswith("dtf-") for k in chosen) and bool(re.search(r"\b(?:o|or)\b",t)))
        if ambiguous_technique:
            chosen=[];questions.append("Confirm which production technique is intended; alternatives are not a confirmed process.")
            add("print-preparation")
        elif continuation and previous and not chosen:
            chosen=[k for k in previous.get("techniques",[]) if k not in rejected_techniques]
            inherited=list(chosen)
        # Print-ready is warranted by an explicit print purpose, not any occurrence of "estampado".
        if any(k.startswith("dtf-") for k in chosen) or (cues(t,r"\bdtf\b") and not rejected_techniques):add("print-preparation")
        if (review or (no_edit and not export)) and not revision and not tutorial and not evidence["costing"] and not material:
            deliverable="review";drop("generation")
            # Review cues may include checking halos, colors or incorrect variants even when not changing them.
            if re.search(r"\bcolores?\b",t):add("color")
        elif tutorial:
            deliverable="tutorial";drop("generation","costing","mockup")
        elif material and not evidence["costing"]:
            deliverable="material-estimate";drop("generation","creative","mockup","restoration","trends","print-preparation");add("product","vinyl-preparation")
        elif evidence["costing"] and not (evidence["generation"] and (evidence["creative"] or evidence["product"] or evidence["print-preparation"]) and re.search(r"\b(?:luego|despues|then|also)\b",t)) and not revision and not evidence["mockup"]:
            deliverable="quote";drop("generation","creative","mockup","restoration","trends","print-preparation")
        elif revision:
            deliverable="revision";add("generation")
        elif export:
            deliverable="vector" if re.search(r"\b(?:svg|dxf)\b",t) else "raster"
            drop("generation","mockup")
            if not attachment:questions.append("Obtain the existing source file before exporting; do not generate a replacement.")
        elif evidence["mockup"]:deliverable="mockup"
        elif re.search(r"\b(?:editable|canva)\b",t):
            deliverable="editable";drop("generation")
        elif evidence["packaging"] and re.search(r"\b(?:troquel(?:es)?|dielines?)\b",t) and not export:
            deliverable="vector";drop("generation");add("vector-preparation")
        elif evidence["vector-preparation"] and ("svg" in evidence["vector-preparation"] or "dxf" in evidence["vector-preparation"] or "laser-cut" in chosen):
            deliverable="vector";drop("generation")
        elif evidence["generation"] or evidence["restoration"] or "print-preparation" in active:
            deliverable="raster"
        else:deliverable="concept"
        # A reference to a resource does not authorize creation; explicit negation wins over inference.
        if negatives["generation"] and not evidence["generation"] and deliverable!="revision":drop("generation")
        if extract and not tutorial and not export and deliverable=="raster":add("generation","restoration")
        if (attachment and revision and re.search(r"\b(?:sin fondo|fondo|borde blanco|halos?)\b",t)):add("restoration")
        if deliverable=="review":drop("generation")
        if continuation and previous and deliverable in ("material-estimate","quote"):
            if "product" in previous.get("features",[]):add("product")
        if cues(t,r"\bdtf\b") and not any(k.startswith("dtf-") for k in chosen) and not ambiguous_technique and not rejected_techniques:
            questions.append("Confirm whether DTF is textile or UV; do not assume.")
        if "print-preparation" in active and not chosen and deliverable not in ("review","tutorial"):
            questions.append("Confirm print technique and actual printable dimensions before final production.")
        if deliverable=="quote":questions.append("Confirm quantity, material cost, labor, overhead and markup before quoting.")
        if deliverable=="material-estimate":questions.append("Confirm roll width, actual piece dimensions, gaps, orientation and quantity; no prices required for layout alone.")
        if deliverable=="revision" and not attachment:questions.append("Use the original from the current context, or obtain it before editing; preserve all unrelated details.")
        job={"schema_version":1,"deliverable":deliverable,"techniques":chosen,"features":active}
        out=plan(job);selected=out["skills"]
        from .design_workflow import FEATURES as FEATURE_TO_SKILL
        for skill in selected:
            matches=[cue for f in active if "bytutti-"+FEATURE_TO_SKILL[f]==skill["name"] for cue in evidence.get(f,[])]
            if matches:skill["matched_cues"]=matches
    if include_guidance:
        for skill in selected:skill["guidance"]=read_text_limited(skills_path()/skill["name"]/"SKILL.md",100_000)
    return {"status":"ROUTED","skills":selected,"job":job,"planned_checks":out["planned_checks"],"questions":questions,
            "request":request,"literal_quoted_text":[next(g for g in m.groups() if g is not None) for m in QUOTED.finditer(request)],
            "revision_scope_required":job["deliverable"]=="revision","production_approved":False,
            "routing_trace":{"mode":"deterministic-contextual","reason":"previous-brief" if follow else "intent-and-context",
                             "continuation_candidate":bool(continuation),"inherited_techniques":inherited,"attachment_reported":attachment,
                             "matched_features":{k:v for k,v in evidence.items() if v},
                             "negated_features":{k:v for k,v in negatives.items() if v},
                             "detected_techniques":list(techniques),"rejected_techniques":sorted(rejected_techniques),
                             "selected_techniques":job["techniques"],"deliverable":job["deliverable"]},
            "note":"Candidate route only: interpret semantics and current constraints, confirm uncertainties, use actual tools. No skill installed, executed, memory accessed or asset sent."}

def orchestration_candidate(result,case_id,context):
    if result["status"]!="ROUTED":raise ValueError("A routed task is required")
    identifier(case_id)
    brief={"schema_version":1,"case_id":case_id,"job":result["job"],"context":context}
    return {"brief":brief,"plan":build_plan(brief),"production_approved":False}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("request",nargs="?");p.add_argument("--request-file")
    p.add_argument("--previous-job");p.add_argument("--attachment",action="store_true")
    p.add_argument("--memory-authorized",action="store_true");p.add_argument("--guidance",action="store_true")
    p.add_argument("--context");p.add_argument("--case-id")
    a=p.parse_args()
    try:
        if (a.request is None)==(a.request_file is None):raise ValueError("Provide request text or --request-file")
        if bool(a.context)!=bool(a.case_id):raise ValueError("Use --context together with --case-id")
        result=route(a.request if a.request is not None else read_text_limited(a.request_file,50000),load(a.previous_job) if a.previous_job else None,a.attachment,a.memory_authorized,a.guidance)
        if a.context:result["orchestration"]=orchestration_candidate(result,a.case_id,load(a.context))
        emit(result)
    except (ValueError,TypeError,KeyError,OSError) as e:p.exit(2,f"Error: {e}\n")

if __name__=="__main__":main()
