// 极简语法高亮：只区分注释、字符串、关键字、数字、注解，够读代码用
(function () {
  const KW = {
    python: "False None True and as assert async await break class continue def del elif else except finally for from global if import in is lambda nonlocal not or pass raise return try while with yield match case",
    java: "abstract boolean break byte case catch char class const continue default do double else enum extends final finally float for if implements import instanceof int interface long new null package private protected public record return short static super switch synchronized this throw throws try true false var void while",
    json: "true false null",
    powershell: "", text: ""
  };
  const RULES = {
    python: /(#[^\n]*)|((?:[rbfRBF]{1,2})?(?:"""[\s\S]*?"""|'''[\s\S]*?'''|"(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*'))|(@[\w.]+)|\b(\d[\d_]*(?:\.\d+)?)\b|([A-Za-z_]\w*)/g,
    java: /(\/\/[^\n]*|\/\*[\s\S]*?\*\/)|("""[\s\S]*?"""|"(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*')|(@\w+)|\b(\d[\d_]*(?:\.\d+)?[LlFfDd]?)\b|([A-Za-z_]\w*)/g,
    json: /(\/\/[^\n]*)|("(?:\\.|[^"\\\n])*")|(?!)()|(-?\b\d+(?:\.\d+)?)\b|([A-Za-z_]\w*)/g,
    powershell: /(#[^\n]*)|("[^"\n]*"|'[^'\n]*')|(?!)()|(?!)()|([A-Za-z_]\w*)/g
  };
  const esc = s => s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");

  window.highlight = function (src, lang) {
    const rule = RULES[lang];
    if (!rule) return esc(src);
    const kws = new Set(KW[lang].split(" "));
    let out = "", last = 0;
    for (const m of src.matchAll(rule)) {
      out += esc(src.slice(last, m.index));
      const cls = m[1] ? "com" : m[2] ? "str" : m[3] ? "dec" : m[4] ? "num" : kws.has(m[0]) ? "kw" : "";
      out += cls ? `<span class="t-${cls}">${esc(m[0])}</span>` : esc(m[0]);
      last = m.index + m[0].length;
    }
    return out + esc(src.slice(last));
  };
})();
