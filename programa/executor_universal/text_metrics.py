"""Núcleo portátil de métricas: bytes já lidos por adaptador autorizado; sem I/O."""
def measure_text(raw,capability,needle=None):
    if not isinstance(raw,(bytes,bytearray)) or len(raw)>1048576:
        raise ValueError("buffer inválido")
    text=raw.decode("utf-8",errors="strict")
    if "\x00" in text:raise ValueError("arquivo não textual")
    if capability=="files.text_count":
        if not isinstance(needle,str) or not needle:raise ValueError("literal inválido")
        return {"matches":text.count(needle)}
    if capability=="files.word_count":
        return {"words":len(text.split())}
    lines=text.count("\n")+int(bool(text) and not text.endswith("\n"))
    if capability=="files.line_count":
        return {"lines":lines}
    if capability=="files.text_stats":
        return {"lines":lines,"words":len(text.split()),"chars":len(text)}
    raise ValueError("métrica desconhecida")
