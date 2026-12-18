import re


_EMPHATIC = {
    'arre', 'amazing', 'bhaago', 'bro', 'crazy', 'damn', 'hell', 'insane',
    'impossible', 'kya', 'nahin', 'nahi', 'never', 'no', 'oh', 'pagal',
    'sach', 'wait', 'what', 'wow', 'yaar',
}
_FILLER = {'a', 'and', 'but', 'for', 'i', 'it', 'like', 'of', 'so', 'the', 'uh', 'um'}
_TOKEN = re.compile(r'\w+', re.UNICODE)


def _normalized(text):
    return _TOKEN.findall(str(text).casefold())


def _render(tokens):
    text = ' '.join(token['text'] for token in tokens).strip()
    return re.sub(r'\s+([,?.!;:।؟])', r'\1', text)


def spoken_hook(words, proposed=''):
    """Return a short exact spoken quote, preferring a valid AI-selected quote."""
    tokens = []
    for word in words or []:
        if not isinstance(word, dict):
            continue
        parts = str(word.get('text', '')).split()
        for part in parts:
            if _normalized(part):
                tokens.append({
                    'text': part,
                    'normalized': _normalized(part),
                    'start': word.get('start'),
                    'end': word.get('end'),
                })
    if len(tokens) < 2:
        return ''

    quote = _normalized(proposed)
    if quote and len(quote) <= 7:
        for start in range(len(tokens)):
            matched = []
            for end in range(start, len(tokens)):
                token = tokens[end]
                matched.extend(token['normalized'])
                if matched == quote:
                    return _render(tokens[start:end + 1])
                if len(matched) >= len(quote) or matched != quote[:len(matched)]:
                    break

    best = None
    for start in range(len(tokens)):
        for size in range(2, min(7, len(tokens) - start) + 1):
            phrase = tokens[start:start + size]
            text = _render(phrase)
            if not text or len(text) > 34:
                continue
            first = phrase[0]['normalized'][0]
            last_text = phrase[-1]['text']
            score = min(size, 6) * 0.15
            score += 2.0 * sum(token['normalized'][0] in _EMPHATIC for token in phrase)
            if first in _FILLER:
                score -= 1.5
            if re.search(r'[!?؟]$', last_text):
                score += 1.5
            elif re.search(r'[.।]$', last_text):
                score += 0.5
            if start == 0 or re.search(r'[.!?؟।]$', tokens[start - 1]['text']):
                score += 1.0
            try:
                if start and float(phrase[0]['start']) - float(tokens[start - 1]['end']) > 0.55:
                    score += 0.75
            except (TypeError, ValueError):
                pass
            candidate = (score, -start, text)
            if best is None or candidate > best:
                best = candidate
    return best[2] if best else ''
