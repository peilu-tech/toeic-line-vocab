"""用 CMU 發音字典產生 KK 音標（美式）。查不到的字回傳空字串。"""
import re
try:
    import cmudict
except ImportError:                      # 沒裝就自動安裝
    import subprocess, sys
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "cmudict"], check=False)
try:
    import cmudict
    _D = cmudict.dict()
except Exception:
    _D = {}

V = {"AA": "ɑ", "AE": "æ", "AO": "ɔ", "AW": "aʊ", "AY": "aɪ", "EH": "ɛ", "EY": "e",
     "IH": "ɪ", "IY": "i", "OW": "o", "OY": "ɔɪ", "UH": "ʊ", "UW": "u"}
C = {"B": "b", "CH": "tʃ", "D": "d", "DH": "ð", "F": "f", "G": "g", "HH": "h", "JH": "dʒ",
     "K": "k", "L": "l", "M": "m", "N": "n", "NG": "ŋ", "P": "p", "R": "r", "S": "s", "SH": "ʃ",
     "T": "t", "TH": "θ", "V": "v", "W": "w", "Y": "j", "Z": "z", "ZH": "ʒ"}
ONSETS = {"pr", "br", "tr", "dr", "kr", "gr", "fr", "θr", "ʃr", "pl", "bl", "kl", "gl", "fl", "sl",
          "sp", "st", "sk", "sm", "sn", "sw", "tw", "kw", "dw", "pj", "bj", "kj", "mj", "fj", "vj", "hj",
          "spr", "str", "skr", "spl", "skw"}


def _word(w):
    prons = _D.get(w.lower())
    if not prons:
        return None
    ph = prons[0]
    out, nvow = [], sum(1 for p in ph if p[-1].isdigit())
    for p in ph:
        base, st = re.match(r"([A-Z]+)(\d?)", p).groups()
        if base == "AH":
            sym = "ʌ" if st in ("1", "2") else "ə"
        elif base == "ER":
            sym = "ɝ" if st in ("1", "2") else "ɚ"
        elif base in V:
            sym = V[base]
        else:
            out.append(("c", C[base])); continue
        mark = {"1": "ˋ", "2": "ˏ"}.get(st, "") if nvow > 1 else ""
        out.append(("v", sym, mark))
    # 重音符號放在該音節開頭（往前取合理的子音群）
    res = []
    for i, t in enumerate(out):
        if t[0] == "v" and t[2]:
            j = len(res)
            k = j
            while k > 0 and res[k - 1][0] == "c" and "".join(x[1] for x in res[k - 1:j]) in ONSETS | {res[k - 1][1]} \
                    and (k - 1 == 0 or True):
                cl = "".join(x[1] for x in res[k - 1:j])
                if k - 1 < j - 1 and cl not in ONSETS:
                    break
                k -= 1
            res.insert(k, ("m", t[2]))
        res.append(t)
    return "".join(x[1] for x in res)


def kk(text):
    parts = []
    for w in re.findall(r"[A-Za-z']+", text.replace("é", "e")):
        r = _word(w)
        if r is None:
            return ""
        parts.append(r)
    return "[" + " ".join(parts) + "]" if parts else ""


if __name__ == "__main__":
    import sys
    for a in sys.argv[1:]:
        print(a, kk(a))
