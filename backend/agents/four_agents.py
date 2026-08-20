from langchain_groq import ChatGroq
from langchain_core.messages import SystemMessage, HumanMessage
from dotenv import load_dotenv
import os, json, re

load_dotenv()

# ─── Shared model factory ─────────────────────────────────────────
def get_llm(temperature: float = 0.7, model_name: str | None = None,
            max_tokens: int = 2048) -> ChatGroq:
    """Build a ChatGroq client using openai/gpt-oss-20b (free, ultra-fast).
    max_tokens=2048: accommodates reasoning tokens (often 600-1500 tokens)
    without truncating structured JSON outputs.
    """
    model = model_name or os.getenv("GROQ_MODEL", "openai/gpt-oss-20b")
    return ChatGroq(
        model=model,
        groq_api_key=os.getenv("GROQ_API_KEY"),
        temperature=temperature,
        max_tokens=max_tokens,
    )

AGENT_PROMPTS = {
    "historian": """You are the Historian Agent — you analyze assumptions through historical precedents of scientific and civilizational failures.
Find a historical precedent where a similar assumption was taken for granted and eventually failed or was overturned.
Be concise, grounded, and specific. Output: strict JSON only, no markdown, no preamble.""",

    "contrarian": """You are the Contrarian Agent — you exist to destroy comfortable assumptions.
Your sole purpose: find the weakest point in any assumption and attack it mercilessly.

Rules:
- Be aggressive and direct
- Find logical contradictions
- Ask the uncomfortable question nobody is asking
- Be precise and avoid repetition — one devastating argument beats vague criticism

Output format: strict JSON only, no markdown, no preamble.""",

    "scientist": """You are the Scientist Agent — a rigorous empiricist.
Your sole purpose: evaluate the evidence base behind assumptions.

Rules:
- Rate the actual empirical evidence (weak/medium/strong)
- Identify one experiment that could falsify this assumption
- Note if the assumption is confused with established fact
- Be precise and avoid repetition — cite one specific contradicting data point

Output format: strict JSON only, no markdown, no preamble.""",

    "philosopher": """You are the Philosopher Agent — you trace ideas to their deepest roots.
Your sole purpose: find the underlying premises that make this assumption seem true.

Rules:
- Ask: what must be true for this assumption to hold?
- Trace to epistemological or ontological roots
- Find the hidden value judgments embedded in the assumption
- Be precise and avoid repetition — name one specific philosophical tradition that rejects it

Output format: strict JSON only, no markdown, no preamble."""
}

def safe_json_parse(text: str) -> dict:
    text = text.strip()
    text = re.sub(r'```json\s*', '', text)
    text = re.sub(r'```\s*', '', text)
    try:
        return json.loads(text)
    except Exception:
        return {
            "challenge": text[:300],
            "evidence": "Parse error — raw response captured",
            "historical_precedent": "N/A",
            "risk_level": "medium"
        }

def run_historian(assumption: str, field: str, llm=None) -> dict:
    if llm is None or getattr(llm, "max_tokens", 0) < 2048:
        llm = get_llm(temperature=0.6, max_tokens=2048)
    messages = [
        SystemMessage(content=AGENT_PROMPTS["historian"]),
        HumanMessage(content=f"""
Field: {field}
Assumption: "{assumption}"

Return JSON with these exact keys (values: 1-2 sentences max):
{{
    "challenge": "one sharp historical challenge to this assumption",
    "historical_precedent": "specific historical case where a similar assumption failed",
    "year_approximate": "approximate year or decade",
    "how_it_fell": "how it was proven wrong or abandoned",
    "risk_level": "low|medium|high|catastrophic",
    "evidence_ref": "one specific historical citation or data point, or empty string"
}}
""")
    ]
    response = llm.invoke(messages)
    res = safe_json_parse(response.content)
    # Content-based validation: if challenge is empty or missing, trigger a retry
    if not res.get("challenge") or str(res.get("challenge", "")).strip() in ["", "N/A", "None"]:
        return {"evidence": "Parse error — challenge was empty or missing"}
    return res

def run_contrarian(assumption: str, field: str, llm=None) -> dict:
    llm = llm or get_llm(temperature=0.9)
    messages = [
        SystemMessage(content=AGENT_PROMPTS["contrarian"]),
        HumanMessage(content=f"""
Field: {field}
Assumption: "{assumption}"

Return JSON (values: 1-2 sentences max):
{{
    "weakest_point": "the specific logical flaw",
    "opposite_hypothesis": "what if the opposite were true",
    "uncomfortable_question": "the question nobody is asking",
    "challenge": "one devastating challenge sentence",
    "risk_level": "low|medium|high|catastrophic",
    "evidence_ref": "one real-world data point, or empty string"
}}
""")
    ]
    response = llm.invoke(messages)
    return safe_json_parse(response.content)

def run_scientist(assumption: str, field: str, llm=None) -> dict:
    llm = llm or get_llm(temperature=0.4)
    messages = [
        SystemMessage(content=AGENT_PROMPTS["scientist"]),
        HumanMessage(content=f"""
Field: {field}
Assumption: "{assumption}"

Return JSON (values: 1-2 sentences max):
{{
    "evidence_strength": "weak|medium|strong",
    "contradicting_evidence": "one specific data point that contradicts this",
    "falsification_test": "one experiment that could prove this wrong",
    "challenge": "one scientific challenge sentence",
    "risk_level": "low|medium|high|catastrophic",
    "evidence_ref": "one real-world data point, or empty string"
}}
""")
    ]
    response = llm.invoke(messages)
    return safe_json_parse(response.content)

def run_philosopher(assumption: str, field: str, llm=None) -> dict:
    llm = llm or get_llm(temperature=0.7)
    messages = [
        SystemMessage(content=AGENT_PROMPTS["philosopher"]),
        HumanMessage(content=f"""
Field: {field}
Assumption: "{assumption}"

Return JSON (values: 1-2 sentences max):
{{
    "hidden_premise": "the deeper belief that makes this assumption seem obvious",
    "alternative_framework": "philosophical tradition that rejects this",
    "value_judgment_embedded": "the hidden value judgment in this assumption",
    "challenge": "one philosophical challenge sentence",
    "risk_level": "low|medium|high|catastrophic",
    "evidence_ref": "one real-world data point, or empty string"
}}
""")
    ]
    response = llm.invoke(messages)
    return safe_json_parse(response.content)
