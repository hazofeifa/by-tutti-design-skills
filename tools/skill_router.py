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
    "color": r"\b(?:paleta|colores?|pantone|cmyk|rgb|contraste|colorimetria|palette|colour|color|icc)\b",
    "product": r"\b(?:cosmetiqueras?|cartucheras?|camisetas?|tazas?|botellas?|vasos?|bolsos?|llaveros?|etiquetas?|tumblers?|pouches?|mugs?|shirts?|bottles?|producto|product|medidas|dimensions)\b",
    "pattern": r"\b(?:patron(?:es)?|estampado repetido|motivos repetidos|seamless|pattern|motivos pequenos|fondo de elementos|huellitas|corazoncitos|repeticion|repeating)\b",
    "packaging": r"\b(?:empaques?|embalaje|cajas?|packaging|boxes?|troquel|dieline|dobleces)\b",
    "catalog": r"\b(?:catalogos?|marca|branding|identidad visual|catalogue|catalog|brand|ficha de producto)\b",
    "restoration": r"\b(?:sin fondo|fondo transparente|quitar(?:le)? (?:el )?fondo|eliminar fondo|remove (?:the )?background|transparent background|restaurar|restoration|mejorar (?:la )?(?:calidad|resolucion)|alta (?:resolucion|definicion)|HD|pixelad[oa]|halos?|bordes limpios|upscale)\b",
    "generation": r"\b(?:haz(?:me)?|crea(?:me|r)?|genera(?:me|r)?|disena(?:me|r)?|ilustracion|imagen|dibujo|reconstru(?:ir|ye)|extra(?:e|er)|saca(?:me|r)?|create|generate|draw|illustration|image|extract|recreate)\b",
    "memory": r"\b(?:recuerda|como siempre|preferencias|estilo habitual|aprendizaje|remember|usual style|preferences)\b",
    "trends": r"\b(?:tendencias|lo mas actual|investiga(?:r)? estilos|trends|current styles|inspiracion actual)\b",
    "costing": r"\b(?:cotiza(?:r|cion|me)?|costos?|cuanto (?:cuesta|cobrar|gasto|sale)|mano de obra|margen de ganancia|recargo|precio(?:s)?|presupuesto|quote|pricing|costs?|markup|labor)\b",
    "mockup": r"\b(?:mockups?|montaje|como se veria|presentacion del producto|visualizacion del producto|product preview|how (?:it|this) would look)\b",
    "creative": r"\b(?:diseno|disenos|composicion|armonioso|coqueto|delicado|trazos? finos?|trazos? delgados?|jerarquia|layout|design|composition|creative|variantes?|opciones)\b",
    "print-preparation": r"\b(?:list[oa]s? para (?:imprimir|impresion)|imprimir|impresion|ppi|ppp|dpi|print.ready|printing|printable|estampar|estampado)\b",
    "vector-preparation": r"\b(?:svg|vector(?:es|ial|izar)?|dxf|contornos|laser|vectorize|cut paths)\b",
    "vinyl-preparation": r"\b(?:vinil(?:o|es|os)?|vinyl|depilar|depilado|plotter|rollo|escarchado|weeding|vini[l]? termo)\b",
}
TECHNIQUES = {
    "dtf-uv": r"\b(?:dtf\s*uv|uv\s*dtf)\b",
    "dtf-textile": r"\b(?:dtf\s*(?:textil|textile)|dtf\s+(?:para|en)\s+camisetas?)\b",
    "sublimation": r"\b(?:sublimacion|sublimar|sublimable|sublimation)\b",
    "paper-print": r"\b(?:impresion (?:en|de) papel|print(?:ing)? on paper)\b",
    "printable-vinyl": r"\b(?:vinil(?:o)? imprimible|printable vinyl)\b",
    "vinyl-cut": r"\b(?:vinil(?:o)? (?:de corte|escarchado|textil|termico)|corte (?:de|en) vinil(?:o)?|cut vinyl|htv|depilar)\b",
    "laser-cut": r"\b(?:corte (?:en|con|a) laser|cortar (?:en|con|a) laser|laser.cut)\b",
    "laser-engrave": r"\b(?:graba(?:do|r) (?:en|con|a) laser|laser.engrav\w*)\b",
}
REVISION=r"\b(?:solo cambia(?:r)?|solo modifica(?:r)?|solamente cambia(?:r)?|cambia(?:le)?|modifica(?:le)?|corrige|corrigele|conserva|mant[eé]n|no cambies|no modifiques|igual pero|exacto asi pero|keep|change only|edit|revise|fix|preserve)\b"
FOLLOWUP=r"^(?:si|dale|ok|listo|excelente|continua|sigue|otra|otra opcion|haz otra|igual|asi|yes|go ahead|continue|another)[.! ]*$"
DESIGN_CONTEXT=r"\b(?:diseno|disena(?:me|r)?|imagen|ilustracion|arte|grafico|design|artwork|image|illustration|graphic|estampado|estampar|impresion|imprimir|print|printing|svg|vector(?:es|ial|izar)?|laser|vinil(?:o|es|os)?|vinyl|dtf|sublimacion|mockup|catalogos?|cosmetiqueras?|camisetas?|tazas?|botellas?|llaveros?|cartucheras?|packaging|pouch|shirt|mug|label|tipografia|font|patron|seamless|logotipo|logo)\b"
# Explicit quoted text is content to reproduce, not routing instruction.
QUOTED=re.compile(r'“([^”]+)”|"([^"\n]+)"|«([^»]+)»')
CLAUSES=re.compile(r"[.!?;\n]+|\b(?:pero|sino|but|instead|y|and)\b")
NEGATION=re.compile(r"\b(?:no (?:quiero|necesito|hagas|hacer|incluyas|incluya|usar|uses|agregues|generes|generar)|sin|without|do not|don't|not for)\s+(?:\w+\s+){0,3}$")

def normalize(s):
    return "".join(c for c in unicodedata.normalize("NFKD",s.casefold()) if not unicodedata.combining(c))

def cues(text,pattern):
    results=[]
    for clause in CLAUSES.split(text):
        for m in re.finditer(pattern,clause,re.I):
            if not NEGATION.search(clause[:m.start()]):
                found=m.group(0)
                if found not in results:results.append(found)
    return results

def route(request,previous=None,attachment=False,memory_authorized=False,include_guidance=False):
    string(request,"request",12000)
    if type(attachment) is not bool or type(memory_authorized) is not bool:raise ValueError("Context flags must be boolean")
    if previous is not None:validate_job(previous)
    masked=QUOTED.sub(" ",request)
    t=normalize(masked).strip()
    follow=bool(re.fullmatch(FOLLOWUP,t))
    revision=bool(re.search(REVISION,t))
    evidence={k:cues(t,p) for k,p in FEATURES.items()}
    techniques={k:cues(t,p) for k,p in TECHNIQUES.items()}
    techniques={k:v for k,v in techniques.items() if v}
    # A generic request for colors, prices or an image must not hijack unrelated tasks.
    design=bool(cues(t,DESIGN_CONTEXT) or techniques or (attachment and (revision or evidence["generation"] or evidence["restoration"])) or (previous is not None and (follow or revision)))
    if follow and previous is None:
        return {"status":"CONTEXT_REQUIRED","skills":[],"job":None,"questions":["What previous design or task should be continued?"],"production_approved":False}
    if not design:
        return {"status":"NO_DESIGN_MATCH","skills":[],"job":None,"questions":[],"production_approved":False}
    if follow:
        job={k:v for k,v in previous.items() if k in ("schema_version","deliverable","techniques","features")}
        if not memory_authorized:job["features"]=[x for x in job.get("features",[]) if x!="memory"]
        out=plan(job)
        selected=out["skills"];questions=["Continue the previous approved brief; reuse only verified current artifacts."]
    else:
        active=[k for k,v in evidence.items() if v]
        questions=[]
        if "memory" in active and not memory_authorized:
            active.remove("memory")
            questions.append("Private memory is not authorized; use current conversation and brief only.")
        if revision:
            # Preservation alone is not permission to generate a new design.
            if "generation" not in active:active.append("generation")
        if evidence["costing"] and not (evidence["generation"] and (evidence["creative"] or evidence["print-preparation"])) and not revision and not evidence["mockup"]:
            deliverable="quote"
            active=[a for a in active if a not in ("generation","creative","mockup","restoration","trends")]
        elif revision:deliverable="revision"
        elif evidence["mockup"]:deliverable="mockup"
        elif evidence["vector-preparation"] and ("svg" in evidence["vector-preparation"] or "dxf" in evidence["vector-preparation"] or "laser-cut" in techniques):deliverable="vector"
        elif evidence["generation"] or evidence["restoration"] or evidence["print-preparation"]:deliverable="raster"
        elif "editable" in t or "canva" in t:deliverable="editable"
        else:deliverable="concept"
        # Carry technique only for an explicit revision, not an unrelated new request.
        chosen=list(techniques)
        if revision and previous and not chosen:
            chosen=list(previous.get("techniques",[]))
        if ("dtf" in t and not any(k.startswith("dtf-") for k in chosen)):
            questions.append("Confirm whether DTF is textile or UV; do not assume.")
        if "print-preparation" in active and not chosen:
            questions.append("Confirm print technique and actual printable dimensions before final production.")
        if deliverable=="quote":
            questions.append("Confirm quantity, material cost, labor, overhead and markup before quoting.")
        if deliverable=="revision" and not attachment:
            questions.append("Use the original from the current context, or obtain it before editing; preserve all unrelated details.")
        job={"schema_version":1,"deliverable":deliverable,"techniques":chosen,"features":active}
        out=plan(job);selected=out["skills"]
        from .design_workflow import FEATURES as FEATURE_TO_SKILL
        for s in selected:
            matches=[cue for f in active if "bytutti-"+FEATURE_TO_SKILL[f]==s["name"] for cue in evidence.get(f,[])]
            if matches:s["matched_cues"]=matches
    if include_guidance:
        for s in selected:
            s["guidance"]=read_text_limited(skills_path()/s["name"]/"SKILL.md",100_000)
    return {"status":"ROUTED","skills":selected,"job":job,"planned_checks":out["planned_checks"],"questions":questions,
            "request":request,"literal_quoted_text":[next(g for g in m.groups() if g is not None) for m in QUOTED.finditer(request)],
            "revision_scope_required":revision,"production_approved":False,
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
