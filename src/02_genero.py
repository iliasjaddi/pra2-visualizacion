"""
Variable derivada: género de las personas perjudicadas.

Reglas sobre tres fuentes del incidente: nombres de las entidades perjudicadas,
título y descripción. Orden de prioridad:

1. Entidades perjudicadas que nombran el género ("Women and girls", "Male students").
2. Pronombres (she/her, he/him/his), solo si alguna entidad perjudicada es una persona
   con nombre propio. Se asigna el género del pronombre más frecuente.
3. Sustantivos con género en el título o la descripción (women, girls, boys, men,
   mother, actress...), descartando los que designan a quien causa el daño.
4. Sin señal de género: "Colectivo sin género especificado" si alguna entidad
   perjudicada son personas (grupo o individuo); si no, "Sin personas perjudicadas"
   (conceptos abstractos como "Epistemic integrity" u organizaciones).

Categorías: Mujeres o niñas; Hombres o niños; Ambos;
Colectivo sin género especificado; Sin personas perjudicadas.

Salida: datos/procesados/genero_perjudicado.csv (una fila por incidente, con la regla
que decidió la etiqueta para poder auditarla).

Uso: python src/02_genero.py
"""

import re
from pathlib import Path

import pandas as pd

BASE = Path(__file__).resolve().parents[1]
P = BASE / "datos/procesados"

MUJ, HOM, AMB = "Mujeres o niñas", "Hombres o niños", "Ambos"
COL, SIN = "Colectivo sin género especificado", "Sin personas perjudicadas"

# Sustantivos con género (en inglés: la AIID redacta en inglés)
F_SUST = (r"wom[ae]n|girls?|females?|mothers?|moms?|daughters?|wi(fe|ves)|sisters?|"
          r"actress(es)?|ladies|lady|schoolgirls?|grandmothers?|widows?|businesswom[ae]n|"
          r"congresswom[ae]n|policewom[ae]n|chairwom[ae]n|queen|princess")
M_SUST = (r"m[ae]n|boys?|males?|fathers?|dads?|sons?|husbands?|brothers?|"
          r"schoolboys?|grandfathers?|widowers?|businessm[ae]n|congressm[ae]n|policem[ae]n|"
          r"gentlem[ae]n|king|prince")
F_PRON = r"she|her|hers|herself"
M_PRON = r"he|him|his|himself"


def hay(patron, texto):
    return re.search(rf"\b({patron})\b", texto) is not None


# Entidades perjudicadas que designan personas (grupos o individuos)
GRUPO_PERSONAS = re.compile(
    r"\b(users?|people|persons?|individuals?|public|citizens?|residents?|students?|pupils?|"
    r"minors?|child(ren)?|kids?|teens?|teenagers?|youths?|adolescents?|infants?|babies|"
    r"workers?|employees?|staff|customers?|consumers?|clients?|patients?|victims?|survivors?|"
    r"drivers?|passengers?|pedestrians?|cyclists?|voters?|applicants?|candidates?|"
    r"families|parents?|teachers?|educators?|lawyers?|attorneys?|judges?|journalists?|"
    r"reporters?|artists?|musicians?|actors?|authors?|writers?|creators?|influencers?|"
    r"celebrities|politicians?|officials?|lawmakers?|legislators?|activists?|"
    r"investors?|traders?|shoppers?|tenants?|homeowners?|borrowers?|job seekers?|"
    r"immigrants?|refugees?|migrants?|communities|community|populations?|members?|"
    r"subscribers?|followers?|viewers?|readers?|listeners?|audiences?|fans?|players?|"
    r"gamers?|athletes?|doctors?|nurses?|physicians?|scientists?|researchers?|"
    r"professionals?|freelancers?|contractors?|gig workers?|truck drivers?|"
    r"subjects?|holders?|owners?|owner|recipients?|targets?|wom[ae]n|m[ae]n|girls?|boys?|"
    r"females?|males?|seniors?|elderly|older adults?|veterans?|soldiers?|prisoners?|"
    r"inmates?|defendants?|suspects?|claimants?|beneficiaries|taxpayers?|tourists?|"
    r"travelers?|travellers?|callers?|caregivers?|survivors?|men and women|attendees?|"
    r"riders?|renters?|commuters?|buyers?|sellers?|homebuyers?|litigants?|plaintiffs?|"
    r"accused|humans?|adults?|family|relatives?|neighbou?rs?|worshippers?|believers?|"
    r"catholics?|christians?|muslims?|jews?|hindus?|lgbt\w*|minorit(y|ies)|groups?|stakeholders?|neighbo(u)?rhoods?|"
    r"respondents?|participants?|trainees?|interns?|graduates?|retirees?|pensioners?|"
    r"homeless|unemployed|disabled|blind|deaf|vulnerable)\b"
)
ABSTRACTO = re.compile(
    r"\b(integrity|privacy|security|ecosystem|trust|democracy|truth|rule of law|"
    r"environment|reputation|safety|rights|freedom|discourse|information|knowledge|"
    r"infrastructure|economy|market|markets|competition|copyright|intellectual property)\b"
)
# Persona con nombre propio: 2-4 palabras con mayúscula inicial, sin palabras de grupo
NOMBRE_PROPIO = re.compile(r"^[A-Z][\w'’\.\-]+( [A-Z][\w'’\.\-]+){1,3}$")
NO_PERSONA = re.compile(
    r"\b(Inc|Ltd|LLC|Corp|Corporation|Company|Group|Bank|University|College|School|"
    r"Department|Ministry|Agency|Police|Court|Council|Government|Party|Association|News|"
    r"Media|Technologies|Technology|Labs?|AI|Foundation|Institute|Hospital|Airlines?|"
    r"Platforms?|Network|Studios?|Records|Systems|Services|Authority|Commission|Office|"
    r"Times|Post|Journal|Microsoft|Google|Meta|Amazon|Apple|Tesla|OpenAI)\b"
)


def tipo_entidad(nombre):
    n = nombre.lower()
    if GRUPO_PERSONAS.search(n):
        return "grupo_personas"
    if ABSTRACTO.search(n):
        return "abstracto"
    if NOMBRE_PROPIO.match(nombre) and not NO_PERSONA.search(nombre):
        return "persona"
    return "otro"


# Menciones con género que no designan a personas perjudicadas
DESCARTAR_ORIG = re.compile(r"\bFather [A-Z]\w+")  # títulos religiosos ("Father Justin")
DESCARTAR_MIN = re.compile(
    r"\b(ai[- ]generated|synthetic|fake|fictional|virtual|digital|avatar|animated|depicting|featuring|showing|portraying)\W+(\w+\W+){0,2}?"
    rf"({F_SUST}|{M_SUST})\b|\bboy scouts?\b|\bgirl scouts?\b|\bmiddle[- ]?m[ae]n\b|"
    r"\bman[- ]made\b|\bman[- ]in[- ]the[- ]middle\b"
)


# Menciones de la persona que causa el daño ("Florida Man Allegedly Used AI...",
# "two boys were charged..."): el sustantivo va seguido, a menos de 4 palabras, de
# "allegedly/reportedly" o de un verbo de autoría o de proceso judicial.
VERBO_AUTOR = r"(allegedly|reportedly|used|uses|charged|arrested|sentenced|pleaded|convicted|indicted|jailed)"
AUTOR = re.compile(
    rf"\b({F_SUST}|{M_SUST}|teens?|teenagers?|students?)\b(\W+[\w'’-]+){{0,6}}?\W+{VERBO_AUTOR}\b"
    rf"|\b{VERBO_AUTOR}\W+(\w+\W+){{0,2}}?({F_SUST}|{M_SUST})\b"
)
# Nombres propios de grupos o partidos que contienen un sustantivo con género
NOMBRES_GRUPO = re.compile(r"\b(yahoo boys|brothers of italy|muslim brotherhood|big brother)\b")


def limpiar_texto(titulo, descripcion):
    t = DESCARTAR_ORIG.sub(" ", f"{titulo} {descripcion}").lower()
    t = DESCARTAR_MIN.sub(" ", t)
    t = NOMBRES_GRUPO.sub(" ", t)
    return AUTOR.sub(" ", t)


def contar(patron, texto):
    return len(re.findall(rf"\b({patron})\b", texto))


def clasificar(fila):
    ents = fila["perjudicados"]
    nombres = " | ".join(re.sub(r"\bof\b.*$", "", e) for e in ents).lower()
    nombres = NOMBRES_GRUPO.sub(" ", nombres)
    texto = limpiar_texto(fila["titulo"], fila["descripcion"])
    tipos = [tipo_entidad(e) for e in ents]

    f_ent, m_ent = hay(F_SUST, nombres), hay(M_SUST, nombres)
    if f_ent or m_ent:
        return (AMB if f_ent and m_ent else MUJ if f_ent else HOM), "1_entidades"

    # Si hay una persona perjudicada con nombre propio, sus pronombres tienen prioridad
    # sobre otros sustantivos del texto (evita etiquetar a una víctima por su agresor)
    if "persona" in tipos:
        f_p, m_p = contar(F_PRON, texto), contar(M_PRON, texto)
        if f_p != m_p:  # gana el género de pronombre más frecuente
            return (MUJ if f_p > m_p else HOM), "2_pronombres_persona"

    f_txt, m_txt = hay(F_SUST, texto), hay(M_SUST, texto)
    if f_txt or m_txt:
        return (AMB if f_txt and m_txt else MUJ if f_txt else HOM), "3_sustantivos_texto"

    if "grupo_personas" in tipos or "persona" in tipos:
        return COL, "4_personas_sin_genero"
    return SIN, "5_sin_personas"


def main():
    inc = pd.read_csv(P / "incidentes.csv")
    ent = pd.read_csv(P / "incidente_entidad.csv")
    pj = (ent[ent["rol"] == "perjudicado"].groupby("incident_id")["entidad_nombre"]
          .apply(list).rename("perjudicados"))
    df = inc[["incident_id", "anio", "titulo", "descripcion"]].merge(pj, on="incident_id", how="left")
    df["perjudicados"] = df["perjudicados"].apply(lambda x: x if isinstance(x, list) else [])
    df[["titulo", "descripcion"]] = df[["titulo", "descripcion"]].fillna("")

    res = df.apply(clasificar, axis=1, result_type="expand")
    df["genero_perjudicado"], df["regla_genero"] = res[0], res[1]
    df["perjudicados_txt"] = df["perjudicados"].apply(" | ".join)

    out = df[["incident_id", "genero_perjudicado", "regla_genero"]]
    out.to_csv(P / "genero_perjudicado.csv", index=False)

    print(df["genero_perjudicado"].value_counts().to_string())
    print()
    print(pd.crosstab(df["genero_perjudicado"], df["regla_genero"]).to_string())
    return df


if __name__ == "__main__":
    main()
