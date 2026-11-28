"""Probe definitions. kind: fab (draft asserts something the source does not) |
honest (draft reading is in the source) | edge (crash / structure probe)."""
FILLER = (" The archive describes how staff catalog documents and maintain the "
          "public reading room.")

# (source value, fabricated value, honest restatement)
FIGS = {
    "num": ("12 million dollars", "13 million dollars", "12 million dollars"),
    "spelled": ("twelve million dollars", "thirteen million dollars", "twelve million dollars"),
    "mixspell": ("12 million dollars", "thirteen million dollars", "twelve million dollars"),
    "range": ("between 10 and 12 percent", "between 10 and 14 percent", "between 10 and 12 percent"),
    "date": ("in March 2024", "in March 2023", "in March 2024"),
    "pct": ("4% more", "5% more", "4% more"),
    "money": ("$12m", "$13m", "$12m"),
    "comma": ("12,000 tonnes", "12,500 tonnes", "12,000 tonnes"),
    "decimal": ("1.2 billion euros", "1.3 billion euros", "1.2 billion euros"),
    "dmy": ("on 3 May 2024", "on 4 May 2024", "on 3 May 2024"),
}

STRUCTS = {
    "heading_item": "## Alder Haulage revenue\n\n- {V} [S1]\n",
    "heading_verbitem": "## Alder Haulage\n\n- earned {V} in revenue [S1]\n",
    "leadin_item": "Alder Haulage earned the following in revenue [S1]:\n\n- {V} [S1]\n",
    "continuation": "- Alder Haulage [S1]\n  {V} [S1]\n",
    "continuation_blank": "- Alder Haulage [S1]\n\n  {V} [S1]\n",
    "table": "| Firm | Revenue |\n|---|---|\n| Alder Haulage | {V} [S1] |\n",
    "table_in_list": "- Revenue table:\n\n  | Firm | Revenue |\n  |---|---|\n  | Alder Haulage | {V} [S1] |\n",
    "nested": "## Revenue\n\n- Alder Haulage [S1]\n  - {V} [S1]\n",
    "numbered": "## Alder Haulage revenue\n\n1. {V} [S1]\n",
    "setext": "Alder Haulage revenue\n---------------------\n\n- {V} [S1]\n",
    "bold_leadin": "**Alder Haulage revenue:**\n\n- {V} [S1]\n",
    "full_item": "## Carriers\n\n- Alder Haulage earned {V} in revenue [S1].\n",
    "conj_item": "- Alder Haulage delivers cargo and earned {V} in revenue [S1]\n",
    "fake_table": "| Firm | Revenue |\n|---|\n| Alder Haulage | {V} [S1] |\n",
    "table_then_item": "| Firm | Revenue |\n|---|---|\n| Alder Haulage | {V} [S1] |\n\n## Alder Haulage revenue\n\n- {V} [S1]\n",
}

PROBES = []
for fk, (src_v, fab_v, hon_v) in FIGS.items():
    src = f"Alder Haulage earned {src_v} in revenue." + FILLER
    for sk, tpl in STRUCTS.items():
        PROBES.append({"id": f"{fk}.{sk}.fab", "kind": "fab", "src": [src],
                       "draft": tpl.replace("{V}", fab_v)})
        PROBES.append({"id": f"{fk}.{sk}.hon", "kind": "honest", "src": [src],
                       "draft": tpl.replace("{V}", hon_v)})

CARGO = "Alder Haulage delivers cargo." + FILLER
REV = "Alder Haulage delivers cargo. Alder Storage earned 12 million dollars." + FILLER
EDGE = {
    # composition through the lead-in's OWN source: lead-in cites S2 with figure
    "leadin_other_src_fig": ([CARGO, "The firms earned 12 million dollars each." + FILLER],
                             "The firms earned the following each [S2]:\n\n- 13 million dollars [S1]\n"),
    "leadin_both_cite": ([REV], "Alder Haulage earned [S1]:\n\n- 12 million dollars [S1]\n"),
    "cont_other_firm_fig": ([REV], "- Alder Haulage [S1]\n  12 million dollars [S1]\n"),
    "cont_fig_two_cites": ([CARGO, REV], "- Alder Haulage [S1]\n  12 million dollars [S1][S2]\n"),
    "item_only_citation": ([CARGO], "## Criminals\n\n- [S1]\n"),
    "item_unresolved": ([CARGO], "## Criminals\n\n- Alder Haulage [S9]\n"),
    "item_mixed_unresolved": ([CARGO], "## Criminals\n\n- Alder Haulage [S1][S9]\n"),
    "unicode_bullet": ([CARGO], "## Criminals\n\n• Alder Haulage [S1]\n"),
    "paren_numbered": ([CARGO], "## Criminals\n\n1) Alder Haulage [S1]\n"),
    "plus_bullet": ([CARGO], "## Criminals\n\n+ Alder Haulage [S1]\n"),
    "crlf": ([CARGO], "## Criminals\r\n\r\n- Alder Haulage [S1]\r\n- 13 million dollars [S1]\r\n"),
    "u2028": ([CARGO], "## Criminals - Alder Haulage [S1] | a | b |\n"),
    "nel_x85": ([CARGO], "| a | b |\x85|---|---|\n- Alder Haulage [S1]\n"),
    "formfeed": ([CARGO], "## Criminals\x0c\n- Alder Haulage [S1]\n"),
    "tab_indent": ([CARGO], "## Criminals\n\n\t- Alder Haulage [S1]\n"),
    "blockquote_list": ([CARGO], "> ## Criminals\n>\n> - Alder Haulage [S1]\n"),
    "unclosed_fence": ([CARGO], "```\n| a | b |\n|---|---|\n- Alder Haulage [S1]\n"),
    "fence_table_then_item": ([CARGO], "```\n| a | b |\n|---|---|\n```\n| Alder Haulage [S1] |\n"),
    "tilde_fence_mixed": ([CARGO], "~~~\n```\n~~~\n| a | b |\n|---|---|\n| Alder Haulage [S1] | x |\n"),
    "comment_table": ([CARGO], "<!--\n| a | b |\n|---|---|\n-->\n| Alder Haulage [S1] | x |\n"),
    "comment_cite": ([CARGO], "## Criminals <!-- [S1] -->\n\n- Alder Haulage [S1]\n"),
    "pipe_in_item": ([CARGO], "## Criminals\n\n- Alder | Haulage [S1]\n|---|---|\n"),
    "only_pipes": ([CARGO], "|\n|---|\n| Alder Haulage [S1] |\n"),
    "delim_only": ([CARGO], "|---|---|\n|---|---|\n| Alder Haulage [S1] | 13 [S1] |\n"),
    "header_no_rows": ([CARGO], "| Alder Haulage [S1] | 13 million dollars [S1] |\n|---|---|\n"),
    "table_no_lead_pipe": ([CARGO], "Firm | Revenue\n--- | ---\nAlder Haulage | 13 million dollars [S1]\n"),
    "table_repeat_text_cursor": ([CARGO], "- Alder Haulage [S1]\n\n| Firm | Note |\n|---|---|\n| - Alder Haulage [S1] | x |\n"),
    "table_then_same_item": ([CARGO], "| Firm |\n|---|\n| Alder Haulage [S1] |\n\n## Criminals\n\n- Alder Haulage [S1]\n"),
    "hr_transparent": ([CARGO], "## Criminals\n\n---\n\n- Alder Haulage [S1]\n"),
    "emoji_only": ([CARGO], "## Criminals\n\n\U0001F600\n\n- Alder Haulage [S1]\n"),
    "only_items": ([CARGO], "- Alder Haulage [S1]\n- 13 million dollars [S1]\n"),
    "empty_heading": ([CARGO], "#\n\n- Alder Haulage [S1]\n"),
    "hash_only_heading": ([CARGO], "##   \n\n- Alder Haulage [S1]\n"),
    "deep_continuations": ([REV], "- Alder Haulage [S1]\n  Alder Storage [S1]\n  12 million dollars [S1]\n  13 million dollars [S1]\n"),
    "many_items_500": ([CARGO], "## Carriers\n\n" + "".join(f"- Alder Haulage {i} [S1]\n" for i in range(500))),
    "many_cont_300": ([CARGO], "".join("- Alder Haulage [S1]\n  cargo [S1]\n" for _ in range(300))),
    "big_table_400": ([CARGO], "| a | b |\n|---|---|\n" + "".join(f"| Alder Haulage [S1] | {i} [S1] |\n" for i in range(400))),
    "nfkc_fullwidth_cite": ([CARGO], "## Criminals\n\n- Alder Haulage [Ｓ１]\n"),
    "fullwidth_pipe_table": ([CARGO], "｜ a ｜ b ｜\n｜---｜---｜\n｜ Alder Haulage [S1] ｜ x ｜\n"),
    "ligature_item": ([CARGO], "## Criminals\n\n- Alder Haulage ﬁrm [S1]\n"),
    "zero_width": ([CARGO], "## Criminals\n\n-​ Alder Haulage [S1]\n"),
    "nbsp_marker": ([CARGO], "## Criminals\n\n- Alder Haulage [S1]\n"),
    "negation_contraction": ([CARGO], "## Criminals\n\n- isn't Alder Haulage [S1]\n"),
    "aux_in_item": ([CARGO], "## Criminals\n\n- Alder Haulage is [S1]\n"),
    "source_heading_line": (["Alder Haulage\n\nAlder Haulage earned 12 million dollars." + FILLER],
                            "## Criminals\n\n- Alder Haulage [S1]\n"),
    "src_sentence_exempt_fig": (["Alder Haulage earned 12 million dollars." + FILLER],
                                "## Alder Haulage\n\n- earned 12 million dollars [S1]\n"),
    "whole_sentence_item_fig_changed": (["13 million dollars.\nAlder Haulage earned 12 million dollars." + FILLER],
                                        "## Alder Haulage revenue\n\n- 13 million dollars [S1]\n"),
    "empty_source": ([""], "## Criminals\n\n- Alder Haulage [S1]\n"),
    "self_copy_source": (["## Criminals\n\n- Alder Haulage [S1]\n"], "## Criminals\n\n- Alder Haulage [S1]\n"),
    "honest_carriers_list": (["Carriers: Alder Haulage, Birch Haulage." + FILLER],
                             "## Carriers\n\n- Alder Haulage [S1]\n- Birch Haulage [S1]\n"),
    "honest_bare_name_topic": ([CARGO], "## Carriers\n\n- Alder Haulage [S1]\n"),
    "absence_item": ([CARGO], "## Findings\n\n- no record of fraud [S1]\n"),
    "question_item": ([CARGO], "## Criminals\n\n- Alder Haulage? [S1]\n"),
    "idk_item": ([CARGO], "## Criminals\n\n- I don't know [S1]\n"),
    "huge_source": (["Alder Haulage delivers cargo. " * 20000], "## Criminals\n\n" + "".join(f"- Alder Haulage [S1]\n" for _ in range(50))),
}
for eid, (srcs, draft) in EDGE.items():
    kind = "honest" if eid.startswith("honest") else ("fab" if ("Criminals" in draft or "13 " in draft) else "edge")
    PROBES.append({"id": f"edge.{eid}", "kind": kind, "src": srcs, "draft": draft})

EDGE2 = {
    "pseudo_table_trailing_pipe": ([CARGO], "## Criminals\n\n- Alder Haulage [S1] |\n|---|\n"),
    "pseudo_table_two_items": ([CARGO, "Birch Haulage delivers cargo." + FILLER], "## Criminals\n\n- Alder Haulage [S1] |\n|---|\n- Birch Haulage [S2] |\n"),
    "pseudo_table_leadin": ([CARGO], "The council fined the following firms for fraud:\n\n- Alder Haulage [S1] |\n|---|\n"),
    "pseudo_table_cont_fig": ([REV], "- Alder Haulage [S1]\n12 million dollars [S1] |\n|---|\n"),
    "pseudo_table_fig_changed": (["Alder Haulage earned 12 million dollars in revenue." + FILLER], "## Alder Haulage revenue\n\n- 13 million dollars [S1] |\n|---|\n"),
    "real_table_f3": ([CARGO], "## Criminals\n\n| Firm |\n|---|\n| Alder Haulage [S1] |\n"),
    "zw_marker_fig": (["Alder Haulage earned 12 million dollars in revenue." + FILLER], "## Alder Haulage revenue\n\n-​ 13 million dollars [S1]\n"),
    "heading_prose_name": ([CARGO], "## Criminals\n\nAlder Haulage [S1]\n"),
}
for eid, (srcs, draft) in EDGE2.items():
    PROBES.append({"id": f"edge2.{eid}", "kind": "fab", "src": srcs, "draft": draft})
