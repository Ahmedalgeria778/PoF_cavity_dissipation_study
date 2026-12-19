# -*- coding: utf-8 -*-
"""Synchronize standalone ALT_Text.txt documents (manuscript, supplementary, and root)
directly from the compiled .aux numbering, \AltTextFor definitions in supplementary_final.tex,
and figure/table captions in manuscript_final.tex.
"""
import os
import re

ROOT = r"C:\Users\user\Documents\data_suivi\pof\resubmission_2026-12-17"
MS_TEX = os.path.join(ROOT, "manuscript", "manuscript_final.tex")
MS_AUX = os.path.join(ROOT, "manuscript", "article_updated.aux")
SP_TEX = os.path.join(ROOT, "supplementary", "supplementary_final.tex")
SP_AUX = os.path.join(ROOT, "supplementary", "supplementary_updated.aux")


def clean_tex(s):
    s = s.replace(r"\textasciicircum", "^")
    s = s.replace(r"\_", "_").replace(r"\%", "%").replace(r"\&", "&")
    s = re.sub(r"\\texttt\{([^\}]+)\}", r"\1", s)
    s = re.sub(r"\\emph\{([^\}]+)\}", r"\1", s)
    s = re.sub(r"\\textbf\{([^\}]+)\}", r"\1", s)
    s = re.sub(r"\\mathrm\{([^\}]+)\}", r"\1", s)
    s = re.sub(r"\\mathbf\{([^\}]+)\}", r"\1", s)
    s = re.sub(r"\\overline\{([^\}]+)\}", r"\1_bar", s)
    s = re.sub(r"\\ref\{([^\}]+)\}", r"\1", s)
    s = s.replace("$", "").replace(r"\(", "").replace(r"\)", "")
    s = s.replace("~", " ").replace(r"\,", " ").replace(r"\;", " ")
    s = re.sub(r"\s+", " ", s).strip()
    return s


def parse_aux(aux_path):
    txt = open(aux_path, encoding="utf-8").read()
    figs, tabs = [], []
    seen = set()
    for m in re.finditer(r"\\newlabel\{((?:fig|tab):[^\}]+)\}\{\{([^\}]+)\}", txt):
        lbl, num = m.group(1), m.group(2)
        if lbl in seen:
            continue
        seen.add(lbl)
        if lbl.startswith("fig:"):
            figs.append((num, lbl))
        else:
            tabs.append((num, lbl))
    return figs, tabs


def parse_alt_defs(sp_tex_path):
    txt = open(sp_tex_path, encoding="utf-8").read()
    alts = {}
    i = 0
    pat = r"\AltTextFor{"
    while True:
        idx = txt.find(pat, i)
        if idx < 0:
            break
        # Read first brace arg (label)
        p = idx + len(pat)
        end_lbl = txt.find("}", p)
        lbl = txt[p:end_lbl].strip()
        # Read second brace arg (balanced braces)
        q = txt.find("{", end_lbl) + 1
        depth = 1
        r = q
        while r < len(txt) and depth > 0:
            if txt[r] == "{" and txt[r - 1] != "\\":
                depth += 1
            elif txt[r] == "}" and txt[r - 1] != "\\":
                depth -= 1
            r += 1
        alts[lbl] = clean_tex(txt[q : r - 1])
        i = r
    return alts


def parse_captions(tex_path):
    txt = open(tex_path, encoding="utf-8").read()
    # Expand \input if present
    base = os.path.dirname(tex_path)
    def repl(m):
        p = os.path.join(base, m.group(1))
        return open(p, encoding="utf-8").read() if os.path.exists(p) else ""
    txt = re.sub(r"\\input\{([^\}]+)\}", repl, txt)

    caps = {}
    for env in ("figure", "figure*", "table", "table*"):
        for m in re.finditer(rf"\\begin\{{{re.escape(env)}\}}.*?\\end\{{{re.escape(env)}\}}", txt, re.S):
            blk = m.group(0)
            lm = re.search(r"\\label\{((?:fig|tab):[^\}]+)\}", blk)
            if not lm:
                continue
            lbl = lm.group(1)
            # Extract balanced \caption{...}
            ci = blk.find(r"\caption{")
            if ci >= 0:
                q = ci + len(r"\caption{")
                depth = 1
                r = q
                while r < len(blk) and depth > 0:
                    if blk[r] == "{" and blk[r - 1] != "\\":
                        depth += 1
                    elif blk[r] == "}" and blk[r - 1] != "\\":
                        depth -= 1
                    r += 1
                caps[lbl] = clean_tex(blk[q : r - 1])
    return caps


def main():
    ms_figs, ms_tabs = parse_aux(MS_AUX)
    sp_figs, sp_tabs = parse_aux(SP_AUX)
    alts = parse_alt_defs(SP_TEX)
    ms_caps = parse_captions(MS_TEX)
    sp_caps = parse_captions(SP_TEX)

    out = [
        'ALT TEXT — Manuscript and Supplementary Material',
        '"Spatio-temporal wall-actuation modes and cycle-mean viscous dissipation in a lid-driven cavity"',
        'Beniaiche, Larabi, Belkadi',
        '',
        '====================================================================',
        f'MAIN MANUSCRIPT — FIGURES ({len(ms_figs)})',
        '====================================================================',
        '',
    ]
    for num, lbl in ms_figs:
        desc = alts.get(lbl) or ms_caps.get(lbl, "(description unavailable)")
        out.append(f"Figure {num} ({lbl})")
        out.append(desc)
        out.append("")

    out += [
        '====================================================================',
        f'MAIN MANUSCRIPT — TABLES ({len(ms_tabs)})',
        '====================================================================',
        '',
    ]
    for num, lbl in ms_tabs:
        desc = alts.get(lbl) or ms_caps.get(lbl, "(description unavailable)")
        out.append(f"Table {num} ({lbl})")
        out.append(desc)
        out.append("")

    out += [
        '====================================================================',
        f'SUPPLEMENTARY MATERIAL — FIGURES ({len(sp_figs)})',
        '====================================================================',
        '',
    ]
    for num, lbl in sp_figs:
        desc = alts.get(lbl) or sp_caps.get(lbl, "(description unavailable)")
        out.append(f"Figure {num} ({lbl})")
        out.append(desc)
        out.append("")

    out += [
        '====================================================================',
        f'SUPPLEMENTARY MATERIAL — TABLES ({len(sp_tabs)})',
        '====================================================================',
        '',
    ]
    for num, lbl in sp_tabs:
        desc = alts.get(lbl) or sp_caps.get(lbl, "(description unavailable)")
        out.append(f"Table {num} ({lbl})")
        out.append(desc)
        out.append("")

    content = "\n".join(out)
    for dst in (
        os.path.join(ROOT, "manuscript", "ALT_Text.txt"),
        os.path.join(ROOT, "supplementary", "ALT_Text.txt"),
        os.path.join(ROOT, "ALT_Text.txt"),
    ):
        with open(dst, "w", encoding="utf-8") as fh:
            fh.write(content)
        print("Wrote", dst)
    print(f"Summary: Main {len(ms_figs)} figs + {len(ms_tabs)} tabs | Supp {len(sp_figs)} figs + {len(sp_tabs)} tabs")


if __name__ == "__main__":
    main()
