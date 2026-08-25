# backend/app/core/markdown.py
import html
import re

_CODE_BLOCK_RE = re.compile(r"```(\w*)\n?(.*?)\n?```", re.DOTALL)
_INLINE_CODE_RE = re.compile(r"`([^`]+)`")


def render_markdown(raw: str) -> str:
    escaped = html.escape(raw)
    def repl_code(m):
        lang = m.group(1) or ""
        code = m.group(2)
        lang_cls = f' class="language-{html.escape(lang)}"' if lang else ""
        return f'<pre><code{lang_cls}>{code}</code></pre>'
    out = _CODE_BLOCK_RE.sub(repl_code, escaped)
    out = _INLINE_CODE_RE.sub(r"<code>\1</code>", out)
    out = out.replace("\n", "<br>")
    return out


def extract_text(raw: str) -> str:
    return raw.strip()
