import streamlit as st
import streamlit.components.v1 as components
import re
from groq import Groq

# ─────────────────────────────────────────────
#  CONFIG — reads GROQ_API_KEY from st.secrets
#  On Streamlit Cloud: Settings → Secrets → GROQ_API_KEY = "gsk_..."
#  Locally: create .streamlit/secrets.toml → GROQ_API_KEY = "gsk_..."
# ─────────────────────────────────────────────
import os

MODEL = "llama-3.1-8b-instant"
MAX_CODE_CHARS = 12_000  # safe limit for llama-3.1-8b-instant context window

def get_api_key() -> str:
    """Read key from st.secrets, then env variable, then return empty string."""
    try:
        return st.secrets["GROQ_API_KEY"]
    except Exception:
        return os.environ.get("GROQ_API_KEY", "")

# ─────────────────────────────────────────────
#  PAGE CONFIG
# ─────────────────────────────────────────────
st.set_page_config(
    page_title="Code Documentation Generator",
    page_icon="📄",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─────────────────────────────────────────────
#  GLOBAL CSS
#  Key fix: target every Streamlit text element
#  explicitly so text is always visible regardless
#  of OS/browser dark-mode setting.
# ─────────────────────────────────────────────
st.markdown("""
<style>
  @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap');

  :root { color-scheme: light !important; }

  /* App shell */
  .stApp {
    background: #F0F4FF !important;
    font-family: 'Inter', sans-serif;
  }

  /* ── TEXT VISIBILITY ── */
  [data-testid="stMarkdownContainer"],
  [data-testid="stMarkdownContainer"] *,
  [data-testid="stText"],
  .stMarkdown, .stMarkdown *,
  .stTextArea label,
  .stCheckbox label,
  .stSelectbox label,
  .css-nahz7x, .css-10trblm, .css-1629p8f,
  p, li, td, th, strong, em, blockquote {
    color: #1A1A1A !important;
    font-family: 'Inter', sans-serif;
  }

  /* ── DARK SIDEBAR ── */
  section[data-testid="stSidebar"] {
    background: #181C2E !important;
    border-right: none !important;
  }
  section[data-testid="stSidebar"] .block-container {
    padding: 0 !important;
  }

  /* All text inside sidebar defaults to visible white */
  section[data-testid="stSidebar"] *:not(button):not(svg):not(path) {
    color: rgba(255,255,255,0.78) !important;
  }

  /* Checkbox labels specifically */
  section[data-testid="stSidebar"] .stCheckbox label,
  section[data-testid="stSidebar"] .stCheckbox label span,
  section[data-testid="stSidebar"] .stCheckbox label p {
    color: rgba(255,255,255,0.78) !important;
    font-size: 0.83rem !important;
  }
  section[data-testid="stSidebar"] .stCheckbox:hover label,
  section[data-testid="stSidebar"] .stCheckbox:hover label span {
    color: #ffffff !important;
  }

  /* Checkbox tick box */
  section[data-testid="stSidebar"] input[type="checkbox"] + div {
    border-color: rgba(255,255,255,0.3) !important;
    background: transparent !important;
  }
  section[data-testid="stSidebar"] input[type="checkbox"]:checked + div {
    background: #4DA3FF !important;
    border-color: #4DA3FF !important;
  }

  /* Generate button — always bright white text */
  section[data-testid="stSidebar"] .stButton > button,
  section[data-testid="stSidebar"] .stButton > button *,
  .stButton > button,
  .stButton > button * {
    color: #ffffff !important;
    font-weight: 700 !important;
  }

  /* Selectbox */
  section[data-testid="stSidebar"] .stSelectbox div[data-baseweb="select"] > div {
    background: rgba(255,255,255,0.07) !important;
    border-color: rgba(255,255,255,0.15) !important;
  }
  section[data-testid="stSidebar"] .stSelectbox svg { fill: rgba(255,255,255,0.5) !important; }

  /* File uploader — fully dark themed */
  section[data-testid="stSidebar"] [data-testid="stFileUploader"] {
    background: transparent !important;
  }
  /* The actual drop zone box */
  section[data-testid="stSidebar"] [data-testid="stFileUploader"] > div,
  section[data-testid="stSidebar"] [data-testid="stFileUploadDropzone"],
  section[data-testid="stSidebar"] [data-testid="stFileUploader"] section {
    background: rgba(77,163,255,0.06) !important;
    border: 1.5px dashed rgba(77,163,255,0.45) !important;
    border-radius: 10px !important;
  }
  /* All text inside uploader */
  section[data-testid="stSidebar"] [data-testid="stFileUploader"] span,
  section[data-testid="stSidebar"] [data-testid="stFileUploader"] p,
  section[data-testid="stSidebar"] [data-testid="stFileUploader"] small,
  section[data-testid="stSidebar"] [data-testid="stFileUploadDropzone"] span {
    color: rgba(255,255,255,0.60) !important;
  }
  /* Browse / Upload button inside uploader */
  section[data-testid="stSidebar"] [data-testid="stFileUploader"] button,
  section[data-testid="stSidebar"] [data-testid="stFileUploadDropzone"] button {
    background: rgba(77,163,255,0.18) !important;
    color: #7EC8FF !important;
    border: 1px solid rgba(77,163,255,0.35) !important;
    border-radius: 7px !important;
  }
  section[data-testid="stSidebar"] [data-testid="stFileUploader"] button:hover {
    background: rgba(77,163,255,0.30) !important;
  }
  /* SVG icons inside uploader */
  section[data-testid="stSidebar"] [data-testid="stFileUploader"] svg {
    fill: rgba(255,255,255,0.35) !important;
    stroke: rgba(255,255,255,0.35) !important;
  }

  /* Sidebar section labels */
  .sidebar-section {
    font-size: 0.66rem;
    font-weight: 700;
    letter-spacing: 0.1em;
    text-transform: uppercase;
    color: rgba(255,255,255,0.35) !important;
    margin: 1.2rem 0 0.5rem 0;
    padding: 0 1rem;
  }

  /* Brand block */
  .sidebar-brand {
    padding: 1.2rem 1rem 1rem;
    border-bottom: 1px solid rgba(255,255,255,0.07);
    margin-bottom: 0.5rem;
  }
  .sidebar-brand-icon {
    width: 34px; height: 34px;
    background: linear-gradient(135deg, #6C63FF, #4DA3FF);
    border-radius: 9px;
    display: flex; align-items: center; justify-content: center;
    font-size: 17px;
    margin-bottom: 9px;
  }
  .sidebar-brand-name {
    font-size: 1rem !important;
    font-weight: 700 !important;
    color: #ffffff !important;
    letter-spacing: 0.01em;
  }
  .sidebar-brand-desc {
    font-size: 0.73rem !important;
    color: rgba(255,255,255,0.45) !important;
    line-height: 1.55;
    margin-top: 3px;
  }

  /* Sidebar hr */
  .sidebar-hr {
    border: none;
    border-top: 1px solid rgba(255,255,255,0.07);
    margin: 0.8rem 0;
  }

  /* Generate button */
  .stButton > button {
    background: linear-gradient(135deg, #4DA3FF, #6C63FF) !important;
    color: #FFFFFF !important;
    border: none !important;
    border-radius: 9px !important;
    font-weight: 700 !important;
    padding: 0.6rem 1.4rem !important;
    font-size: 0.9rem !important;
    transition: opacity 0.15s !important;
    width: 100% !important;
    letter-spacing: 0.02em !important;
  }
  .stButton > button:hover { opacity: 0.88 !important; }

  /* Download button */
  .stDownloadButton > button {
    background: #FFFFFF !important;
    color: #4DA3FF !important;
    border: 1.5px solid #4DA3FF !important;
    border-radius: 8px !important;
    font-weight: 600 !important;
    font-size: 0.88rem !important;
    transition: all 0.15s !important;
  }
  .stDownloadButton > button:hover {
    background: #4DA3FF !important;
    color: #FFFFFF !important;
  }

  /* Main headings */
  h1 { font-size: 1.65rem !important; font-weight: 700 !important; color: #1A1A1A !important; }
  h2 { font-size: 1.15rem !important; font-weight: 600 !important; color: #1A1A1A !important; }
  h3 { color: #1A1A1A !important; }

  hr { border: none; border-top: 1px solid #D6E6FA; margin: 1.4rem 0; }

  /* ── CODE EDITOR CARD ── */
  .code-editor-card {
    background: #1E2235;
    border-radius: 12px;
    overflow: hidden;
    border: 1px solid rgba(77,163,255,0.15);
    margin-bottom: 1rem;
  }
  .code-editor-header {
    background: #252A40;
    padding: 0.55rem 1rem;
    display: flex;
    align-items: center;
    gap: 6px;
    border-bottom: 1px solid rgba(255,255,255,0.06);
  }
  .code-dot {
    width: 11px; height: 11px;
    border-radius: 50%;
    display: inline-block;
  }
  .code-dot.red   { background: #FF5F57; }
  .code-dot.amber { background: #FEBC2E; }
  .code-dot.green { background: #28C840; }
  .code-editor-label {
    margin-left: 8px;
    font-size: 0.72rem;
    font-weight: 600;
    color: rgba(255,255,255,0.35) !important;
    letter-spacing: 0.06em;
    text-transform: uppercase;
    font-family: 'JetBrains Mono', monospace !important;
  }
  /* Override Streamlit textarea inside editor card */
  .code-editor-body .stTextArea textarea {
    font-family: 'JetBrains Mono', monospace !important;
    font-size: 0.83rem !important;
    background: #1E2235 !important;
    color: #A8BFFF !important;
    border: none !important;
    border-radius: 0 !important;
    padding: 1rem !important;
    line-height: 1.75 !important;
    box-shadow: none !important;
  }
  .code-editor-body .stTextArea textarea::placeholder {
    color: rgba(168,191,255,0.3) !important;
  }
  .code-editor-body .stTextArea textarea:focus {
    border: none !important;
    box-shadow: none !important;
  }
  .code-editor-body .stTextArea { margin-bottom: 0 !important; }
  .code-editor-body [data-testid="stTextArea"] { margin: 0 !important; }
  /* Hide the textarea label inside editor */
  .code-editor-body .stTextArea label { display: none !important; }

  /* Result section header */
  .result-header {
    background: #FFFFFF;
    border: 1px solid #D6E6FA;
    border-left: 4px solid #4DA3FF;
    border-radius: 10px;
    padding: 0.75rem 1.2rem;
    margin-bottom: 0.6rem;
    box-shadow: 0 1px 6px rgba(77,163,255,0.07);
  }
  .result-header span {
    font-size: 0.82rem !important;
    font-weight: 700 !important;
    color: #4DA3FF !important;
    letter-spacing: 0.07em;
    text-transform: uppercase;
  }

  /* Code blocks in results */
  .stCodeBlock, pre, code {
    font-family: 'JetBrains Mono', monospace !important;
    font-size: 0.83rem !important;
    background: #F0F7FF !important;
    color: #1A1A1A !important;
    border-radius: 6px !important;
  }

  /* Alerts */
  .stAlert { border-radius: 8px !important; }
  .stAlert * { color: #1A1A1A !important; }

  /* Subtitle */
  .subtitle { color: #555555 !important; font-size: 0.93rem; margin-top: -0.3rem; }
</style>
""", unsafe_allow_html=True)


# ─────────────────────────────────────────────
#  AI CALL HELPER
# ─────────────────────────────────────────────
def call_ai(prompt: str) -> str:
    """Send prompt to Groq and return the text response."""
    api_key = get_api_key()
    if not api_key:
        return (
            "❌ **API key not found.** "
            "Add `GROQ_API_KEY` to your Streamlit Secrets "
            "(Settings → Secrets → `GROQ_API_KEY = \"gsk_...\"`) and reboot the app."
        )
    try:
        groq_client = Groq(api_key=api_key)
        response = groq_client.chat.completions.create(
            model=MODEL,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.3,
        )
        return response.choices[0].message.content
    except Exception as e:
        err = str(e)
        if "401" in err or "authentication" in err.lower() or "invalid_api_key" in err.lower():
            return "❌ **Invalid API key** — the key was rejected by Groq. Go to console.groq.com, create a new key, and update it in Streamlit Secrets."
        elif "429" in err or "rate_limit" in err.lower():
            return "❌ **Rate limit hit** — Groq free tier has low RPM limits. Wait 1 minute and try again, or select fewer features."
        elif "413" in err or "too large" in err.lower() or "context_length" in err.lower():
            return "❌ **Code too large** — exceeds the model context window. Try a smaller snippet."
        elif "404" in err or "model_not_found" in err.lower():
            return f"❌ **Model not found** — `{MODEL}` may not be available. Check console.groq.com for available models."
        else:
            return f"❌ **Groq API error**: {err}"


# ─────────────────────────────────────────────
#  PROMPT TEMPLATES
# ─────────────────────────────────────────────
def documentation_prompt(code: str) -> str:
    return f"""You are an expert software documentation writer.
Analyze the code below and produce STRUCTURED technical documentation.
Use ## markdown headings for each section name exactly as listed:

## Program Overview
## Purpose
## Inputs
## Outputs
## Libraries Used
## Algorithm Explanation
## Step-by-Step Logic
## Edge Cases

Be thorough and professional.

```
{code}
```"""


def beginner_prompt(code: str) -> str:
    return f"""You are a patient teacher explaining code to a complete beginner.
Explain the following code in very simple language:
- Avoid jargon. If you must use a technical term, define it immediately.
- Use everyday analogies where helpful.
- Walk through what happens block-by-block in plain English.
- End with a "## Key Takeaways" section with 3 bullet points useful for exam revision.

```
{code}
```"""


def complexity_prompt(code: str) -> str:
    return f"""You are an expert in algorithm analysis.
Analyze the following code and provide:

## Time Complexity
State the Big-O notation and explain WHY with reference to specific loops or recursions.

## Space Complexity
State the Big-O notation and explain the memory usage reasoning.

## Overall Assessment
Is this efficient? What are the bottlenecks? Any suggestions to improve?

```
{code}
```"""


def testcase_prompt(code: str) -> str:
    return f"""You are a senior QA engineer.
Generate comprehensive test cases for the code below, organised into four groups:

## 1. Normal Cases
## 2. Edge Cases
## 3. Boundary Cases
## 4. Invalid Input Cases

For EVERY test case provide:
- **Input**: the exact input value(s)
- **Expected Output**: what the code should return or do
- **Reason**: one sentence explaining why this case matters

```
{code}
```"""


def refactor_prompt(code: str) -> str:
    return f"""You are a senior software engineer doing a code review.
Refactor the code below applying these improvements:
- Descriptive variable and function names
- Docstrings for every function/class
- Inline comments explaining non-obvious logic
- Modular structure (split large functions if needed)
- Clean PEP-8 / language best-practices formatting
- Remove redundancy and dead code

Return the refactored code in a single code block, then add a short "## Changes Made" bullet list.

```
{code}
```"""


def uml_prompt(code: str, uml_type: str) -> str:
    """
    Example-driven prompt optimised for smaller models like LLaMA-8b.
    Each diagram type gets a concrete minimal example to pattern-match.
    """
    examples = {
        "Class Diagram": (
            "classDiagram",
            "classDiagram\n  class Animal {\n    +String name\n    +speak() void\n  }\n  class Dog {\n    +fetch() void\n  }\n  Animal <|-- Dog"
        ),
        "Sequence Diagram": (
            "sequenceDiagram",
            "sequenceDiagram\n  participant User\n  participant System\n  participant DB\n  User->>System: submit\n  System->>DB: query\n  DB-->>System: result\n  System-->>User: response"
        ),
        "Activity Diagram": (
            "flowchart TD",
            "flowchart TD\n  A([Start]) --> B[Read Input]\n  B --> C{Valid?}\n  C -- Yes --> D[Process]\n  C -- No --> E[Show Error]\n  D --> F([End])\n  E --> B"
        ),
        "Use Case Diagram": (
            "flowchart LR",
            "flowchart LR\n  U([User]) --> UC1[Login]\n  U --> UC2[Upload]\n  A([Admin]) --> UC3[Manage Users]\n  A --> UC1"
        ),
        "Flowchart": (
            "flowchart TD",
            "flowchart TD\n  A([Start]) --> B[Step 1]\n  B --> C{Condition}\n  C -- True --> D[Branch A]\n  C -- False --> E[Branch B]\n  D --> F([End])\n  E --> F"
        ),
    }

    keyword, example = examples.get(uml_type, examples["Flowchart"])

    return f"""You are a Mermaid diagram expert.
Generate a {uml_type} in Mermaid syntax for the code below.

STRICT OUTPUT RULES:
1. Output ONLY the Mermaid diagram code. No explanations, no markdown fences, no extra text before or after.
2. Your response must start with exactly: {keyword}
3. Node IDs must be simple alphanumeric only (A, B, C1, MyClass). No spaces or special characters in IDs.
4. Do NOT use parentheses inside node labels unless it is a terminal node e.g. A([Start]).
5. Do NOT add comments (no %% lines).
6. Keep labels short and simple.

Correct example output (copy this style exactly):
{example}

Now generate the diagram for this code:
```
{code}
```"""


# ─────────────────────────────────────────────
#  GENERATOR FUNCTIONS
# ─────────────────────────────────────────────
def generate_documentation(code: str) -> str:
    return call_ai(documentation_prompt(code))

def generate_beginner_explanation(code: str) -> str:
    return call_ai(beginner_prompt(code))

def analyze_complexity(code: str) -> str:
    return call_ai(complexity_prompt(code))

def generate_test_cases(code: str) -> str:
    return call_ai(testcase_prompt(code))

def refactor_code(code: str) -> str:
    return call_ai(refactor_prompt(code))

def generate_uml(code: str, uml_type: str) -> str:
    return call_ai(uml_prompt(code, uml_type))


# ─────────────────────────────────────────────
#  MERMAID SYNTAX CLEANER
# ─────────────────────────────────────────────
MERMAID_KEYWORDS = (
    "classDiagram", "sequenceDiagram", "flowchart", "graph",
    "stateDiagram", "erDiagram", "gantt", "pie", "journey",
    "gitGraph", "mindmap", "timeline",
)

def clean_mermaid(raw: str) -> str:
    """
    Strip everything that is not valid Mermaid syntax.
    Handles the most common small-model mistakes:
      - Markdown code fences
      - Prose lines before/after the diagram
      - Extra explanations mixed into the diagram
    """
    # 1. Remove markdown fences
    raw = re.sub(r"```[a-zA-Z]*", "", raw).replace("```", "")

    lines = raw.split("\n")
    cleaned: list[str] = []
    inside = False

    for line in lines:
        stripped = line.strip()

        # Skip blank lines before diagram starts
        if not stripped:
            if inside:
                cleaned.append("")
            continue

        # Detect diagram start keyword
        if any(stripped.startswith(kw) for kw in MERMAID_KEYWORDS):
            inside = True
            cleaned.append(line)
            continue

        if inside:
            # Keep indented lines (always valid Mermaid)
            if line.startswith(" ") or line.startswith("\t"):
                cleaned.append(line)
                continue
            # Drop lines that look like prose sentences
            has_syntax = any(c in stripped for c in ["-", ">", ":", "+", "[", "{", "(", "<", "|"])
            is_prose = (
                len(stripped.split()) > 5
                and stripped[0].isupper()
                and not has_syntax
            )
            if not is_prose:
                cleaned.append(line)

    result = "\n".join(cleaned).strip()

    # Fallback: if cleaning ate too much, return the stripped original
    if not result or not any(result.startswith(kw) for kw in MERMAID_KEYWORDS):
        result = raw.strip()

    return result


# ─────────────────────────────────────────────
#  MERMAID RENDERER  (JS-side try/catch)
# ─────────────────────────────────────────────
def render_mermaid(diagram_code: str) -> None:
    """
    Render Mermaid diagram via CDN inside st.components.v1.html().
    Uses async mermaid.render() with a try/catch block, so a syntax error
    shows a styled message instead of a broken page.
    """
    # Escape for safe embedding in a JS template literal
    safe = (
        diagram_code
        .replace("\\", "\\\\")
        .replace("`", "\\`")
        .replace("$", "\\$")
    )

    html = f"""<!DOCTYPE html>
<html>
<head>
  <script src="https://cdn.jsdelivr.net/npm/mermaid@10/dist/mermaid.min.js"></script>
  <style>
    body {{ margin:0; padding:0; background:#FFFFFF; font-family:Inter,sans-serif; }}
    #wrap {{
      padding:1.2rem 1.5rem;
      background:#FFFFFF;
      border:1px solid #D6E6FA;
      border-radius:12px;
      text-align:center;
      overflow-x:auto;
      min-height:100px;
    }}
    #wrap svg {{ max-width:100%; height:auto; }}
    .err {{
      background:#FFF5F5;
      border:1px solid #FFCCCC;
      border-radius:8px;
      padding:.9rem 1.1rem;
      text-align:left;
      color:#CC3333;
      font-size:.85rem;
    }}
    .err pre {{
      font-size:.76rem;
      color:#555;
      background:#FFF0F0;
      padding:.4rem .6rem;
      border-radius:4px;
      white-space:pre-wrap;
      word-break:break-word;
      margin-top:.5rem;
    }}
  </style>
</head>
<body>
  <div id="wrap"><div id="out">Rendering…</div></div>
  <script>
    mermaid.initialize({{
      startOnLoad: false,
      theme: 'default',
      securityLevel: 'loose',
      fontFamily: 'Inter, sans-serif',
      flowchart: {{ htmlLabels: true, curve: 'linear' }},
    }});

    const code = `{safe}`;

    (async () => {{
      const el = document.getElementById('out');
      try {{
        const id  = 'mg' + Date.now();
        const {{ svg, bindFunctions }} = await mermaid.render(id, code);
        el.innerHTML = svg;
        if (typeof bindFunctions === 'function') bindFunctions(el);
      }} catch (e) {{
        el.innerHTML =
          '<div class="err">' +
          '<strong>⚠️ Diagram render failed</strong> — the AI produced invalid Mermaid syntax.<br>' +
          '<small>Copy the raw syntax below and paste it at ' +
          '<a href="https://mermaid.live" target="_blank">mermaid.live</a> to fix it manually.</small>' +
          '<pre>' + e.message + '</pre></div>';
      }}
    }})();
  </script>
</body>
</html>"""
    components.html(html, height=480, scrolling=True)


# ─────────────────────────────────────────────
#  SECTION HEADER HELPER
# ─────────────────────────────────────────────
def section_header(icon: str, title: str) -> None:
    st.markdown(
        f'<div class="result-header"><span>{icon}&nbsp;&nbsp;{title.upper()}</span></div>',
        unsafe_allow_html=True,
    )


# ─────────────────────────────────────────────
#  SIDEBAR
# ─────────────────────────────────────────────
with st.sidebar:
    # ── Brand block ──
    st.markdown(
        """<div class='sidebar-brand'>
          <div class='sidebar-brand-icon'>📄</div>
          <div class='sidebar-brand-name'>CodeDocs</div>
          <div class='sidebar-brand-desc'>Generate docs, diagrams, complexity analysis, test cases and refactored code using AI.</div>
        </div>""",
        unsafe_allow_html=True,
    )

    # ── Upload ──
    st.markdown("<div class='sidebar-section'>📁 Upload Code</div>", unsafe_allow_html=True)
    uploaded_file = st.file_uploader(
        "Upload your code file",
        type=["py", "java", "cpp", "txt"],
        label_visibility="hidden",
    )
    st.markdown("<hr class='sidebar-hr'>", unsafe_allow_html=True)

    # ── Features ──
    st.markdown("<div class='sidebar-section'>⚙️ Features</div>", unsafe_allow_html=True)
    feat_docs = st.checkbox("📋 Technical Documentation", value=True)
    feat_beginner = st.checkbox("🎓 Beginner-Friendly Explanation")
    feat_complexity = st.checkbox("📊 Complexity Analysis")
    feat_tests = st.checkbox("🧪 Generate Test Cases")
    feat_refactor = st.checkbox("✨ Refactor Code")
    feat_uml = st.checkbox("🗂️ Generate UML Diagram")

    uml_type = "Flowchart"
    if feat_uml:
        uml_type = st.selectbox(
            "Diagram Type",
            ["Class Diagram", "Sequence Diagram", "Activity Diagram", "Use Case Diagram", "Flowchart"],
        )

    st.markdown("<hr class='sidebar-hr'>", unsafe_allow_html=True)
    generate_clicked = st.button("⚡ Generate", use_container_width=True)


# ─────────────────────────────────────────────
#  MAIN — HEADER
# ─────────────────────────────────────────────
st.markdown("# Code Documentation Generator")
st.markdown(
    "<p class='subtitle'>Paste your code below or upload a file, choose your features, then hit <strong>Generate</strong>.</p>",
    unsafe_allow_html=True,
)
st.markdown("<hr>", unsafe_allow_html=True)

# ── Code editor card ──
st.markdown(
    """<div class='code-editor-card'>
      <div class='code-editor-header'>
        <span class='code-dot red'></span>
        <span class='code-dot amber'></span>
        <span class='code-dot green'></span>
        <span class='code-editor-label'>code input</span>
      </div>
    </div>""",
    unsafe_allow_html=True,
)
with st.container():
    st.markdown("<div class='code-editor-body'>", unsafe_allow_html=True)
    pasted_code = st.text_area(
        "Paste your code here",
        height=240,
        placeholder="# Paste Python, Java, C++, or plain-text code here…",
        label_visibility="collapsed",
    )
    st.markdown("</div>", unsafe_allow_html=True)

# ─────────────────────────────────────────────
#  RESOLVE CODE SOURCE
# ─────────────────────────────────────────────
source_code = ""
if uploaded_file is not None:
    try:
        source_code = uploaded_file.read().decode("utf-8")
        st.success(f"✅ Using uploaded file: **{uploaded_file.name}**")
    except Exception as e:
        st.error(f"Could not read file: {e}")
elif pasted_code.strip():
    source_code = pasted_code.strip()

# ─────────────────────────────────────────────
#  GENERATION
# ─────────────────────────────────────────────
if generate_clicked:
    if not source_code:
        st.warning("⚠️  Please paste some code or upload a file before generating.")
        st.stop()
    if not any([feat_docs, feat_beginner, feat_complexity, feat_tests, feat_refactor, feat_uml]):
        st.warning("⚠️  Please select at least one feature from the sidebar.")
        st.stop()
    if not get_api_key():
        st.error(
            "⚠️ **GROQ_API_KEY not set.** "
            "Go to your app **Settings → Secrets** and add: `GROQ_API_KEY = \"gsk_your_key_here\"`, then reboot."
        )
        st.stop()
    if len(source_code) > MAX_CODE_CHARS:
        st.warning(
            f"⚠️ Code is {len(source_code):,} characters — truncated to {MAX_CODE_CHARS:,} "
            "to stay within the model context limit."
        )
        source_code = source_code[:MAX_CODE_CHARS]

    all_outputs: dict = {}

    with st.spinner("⏳ Generating — this may take a moment…"):
        if feat_docs:
            all_outputs["documentation"] = generate_documentation(source_code)
        if feat_beginner:
            all_outputs["beginner"] = generate_beginner_explanation(source_code)
        if feat_complexity:
            all_outputs["complexity"] = analyze_complexity(source_code)
        if feat_tests:
            all_outputs["test_cases"] = generate_test_cases(source_code)
        if feat_refactor:
            all_outputs["refactored"] = refactor_code(source_code)
        if feat_uml:
            all_outputs["uml"] = generate_uml(source_code, uml_type)

    st.markdown("<hr>", unsafe_allow_html=True)
    st.markdown("## 📑 Results")

    if "documentation" in all_outputs:
        section_header("📋", "Technical Documentation")
        st.markdown(all_outputs["documentation"])
        st.markdown("<hr>", unsafe_allow_html=True)

    if "beginner" in all_outputs:
        section_header("🎓", "Beginner-Friendly Explanation")
        st.markdown(all_outputs["beginner"])
        st.markdown("<hr>", unsafe_allow_html=True)

    if "complexity" in all_outputs:
        section_header("📊", "Complexity Analysis")
        st.markdown(all_outputs["complexity"])
        st.markdown("<hr>", unsafe_allow_html=True)

    if "test_cases" in all_outputs:
        section_header("🧪", "Test Cases")
        st.markdown(all_outputs["test_cases"])
        st.markdown("<hr>", unsafe_allow_html=True)

    if "refactored" in all_outputs:
        section_header("✨", "Refactored Code")
        st.markdown(all_outputs["refactored"])
        st.markdown("<hr>", unsafe_allow_html=True)

    if "uml" in all_outputs:
        section_header("🗂️", f"UML Diagram — {uml_type}")
        diagram_raw = clean_mermaid(all_outputs["uml"])
        render_mermaid(diagram_raw)
        with st.expander("View / Copy Raw Mermaid Syntax"):
            st.code(diagram_raw, language="text")
        st.markdown(
            "<p style='font-size:0.78rem;color:#888888;margin-top:-0.4rem;'>"
            "If the diagram fails, copy the syntax above and paste it at "
            "<a href='https://mermaid.live' target='_blank'>mermaid.live</a> to debug.</p>",
            unsafe_allow_html=True,
        )
        st.markdown("<hr>", unsafe_allow_html=True)

    # ── Download ──
    if all_outputs:
        label_map = {
            "documentation": "TECHNICAL DOCUMENTATION",
            "beginner": "BEGINNER-FRIENDLY EXPLANATION",
            "complexity": "COMPLEXITY ANALYSIS",
            "test_cases": "TEST CASES",
            "refactored": "REFACTORED CODE",
            "uml": f"UML DIAGRAM ({uml_type})",
        }
        sep = "\n" + "=" * 60 + "\n"
        txt = f"AI CODE DOCUMENTATION GENERATOR — RESULTS\n{'=' * 60}\n"
        for key, content in all_outputs.items():
            txt += f"\n{label_map.get(key, key.upper())}\n{'-' * 40}\n{content}\n{sep}"

        _, col2, _ = st.columns([1, 2, 1])
        with col2:
            st.download_button(
                label="⬇️  Download All Outputs (.txt)",
                data=txt,
                file_name="code_documentation.txt",
                mime="text/plain",
                use_container_width=True,
            )
