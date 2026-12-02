"""
Extra source-first routes (update 13).

Each rule answers one narrow, common question straight from the official provision and cites the
exact chunk(s) of the Act.  Rules are tried in order BEFORE the older per-domain handlers in
pipeline.py, so the more specific question wins (e.g. "second appeal" is answered from Section 19(3),
not from the Section 7 deadline).

A rule is a dict:
  name      short id (printed in the log)
  domain    router domain it applies to
  any       list of regexes (lower-case query); at least one must match
  all       list of regexes that must ALL match (optional)
  none      list of regexes that must NOT match (optional)
  sources   list of (source_name, start_regex_or_None, [phrases that must be in the chunk], focus_phrase_or_None, citation_title)
  answer    text, or a function(query) -> text

Everything here quotes or closely paraphrases the Act text held in the index.  Answers marked LAWYER
in the comments should be re-read by the lawyer reviewer.
"""
import re

RTI = "RTI Act 2005 (Amended)"
RTI_RULES = "RTI Rules 2012"
RENT = "Maharashtra Rent Control Act 1999"
CPA = "Consumer Protection Act 2019"
POSH = "POSH Act 2013"


def _n(text):
    """Normalise whitespace and curly quotes so phrase matching survives the PDF extraction."""
    return re.sub(r"\s+", " ", text).replace("“", '"').replace("”", '"').replace("’", "'")


def find_chunk(chunks, source, start, phrases, focus=None):
    """Smallest chunk of `source` that starts with `start` (regex) and contains every phrase.
    If `focus` is given, the returned copy starts at that phrase so the cited snippet is the right part."""
    best = None
    for chunk in chunks:
        if chunk.get("source") != source:
            continue
        text = _n(chunk.get("text", ""))
        if start and not re.match(start, text, flags=re.IGNORECASE):
            continue
        low = text.lower()
        if not all(p.lower() in low for p in phrases):
            continue
        if best is None or len(text) < len(_n(best["text"])):
            best = chunk
    if best is None:
        return None
    copy = dict(best)
    text = _n(best["text"])
    if focus:
        index = text.lower().find(focus.lower())
        if index >= 0:
            text = text[index:]
    copy["text"] = text
    return copy


def _amount_rupees(query):
    match = re.search(r"(\d+(?:\.\d+)?)\s*(lakh|lakhs|lac|crore|crores|cr)\b", query.lower())
    if not match:
        return None
    value = float(match.group(1))
    return value * (10_000_000 if match.group(2) in ("crore", "crores", "cr") else 100_000)


def _jurisdiction_answer(query):
    base = (
        "The Commission depends on the value of the goods or services paid as consideration. The Consumer Protection "
        "Act, 2019 as published says the District Commission hears complaints up to one crore rupees (Section 34(1)), "
        "the State Commission above one crore and up to ten crore rupees (Section 47(1)), and the National Commission "
        "above ten crore rupees (Section 58(1)); each section lets the Central Government prescribe a different value. "
        "The Central Government has since prescribed lower limits by rules in 2021: District Commission up to Rs. 50 "
        "lakh, State Commission above Rs. 50 lakh and up to Rs. 2 crore, and National Commission above Rs. 2 crore. "
        "Please confirm the limits currently in force."
    )
    amount = _amount_rupees(query)
    if amount is None:
        return base
    if amount <= 5_000_000:
        which = "the District Commission"
    elif amount <= 20_000_000:
        which = "the State Commission"
    else:
        which = "the National Commission"
    return f"On the limits now prescribed, a claim of that value falls before {which}. " + base


# --------------------------------------------------------------------------------------------------------------
RULES = [
    # ------------------------------------------------------------------ RTI
    {"name": "rti_fee", "domain": "rti",
     "any": [r"\bfees?\b", r"how much (does|do|will|is)", r"\bcharges?\b", r"\bcost\b", r"\bpay(ment)?\b.*\b(apply|application|rti)\b"],
     "none": [r"\bpenalt", r"\bappeal"],
     "sources": [(RTI_RULES, r"3\.\s*Application Fee", ["fee of rupees ten"], None, "3. Application Fee (RTI Rules, 2012)")],
     "answer": ("Under Rule 3 of the Right to Information Rules, 2012, an RTI application under Section 6(1) must be "
                "accompanied by a fee of rupees ten, and should ordinarily not contain more than five hundred words "
                "(excluding annexures). An application cannot be rejected only because it has more than five hundred "
                "words. These are the Central Government's rules; fees for State authorities are set by the "
                "State Government's rules.")},
    {"name": "rti_no_reply", "domain": "rti",
     "any": [r"(does|do|did|has|have|is|was)(n't| not)? ?(not )?(reply|respond|answer|give|provide|decid)", r"no (reply|response|answer)",
             r"not (replied|responded|received|answered)", r"fails? to (reply|respond|decide|give)", r"within 30 days.*(not|no)",
             r"(ignor|silent)"],
     "all": [r"pio|information officer|public authority|authority|rti|reply|respond"],
     "none": [r"how many days", r"how long does", r"penalt"],
     "sources": [(RTI, r"7\.\s*Disposal", ["deemed to have refused"], "(2) If the Central Public Information Officer", "7. Disposal of request"),
                 (RTI, r"19\.\s*Appeal", ["senior in rank"], None, "19. Appeal"),
                 (RTI, None, ["who has not been given a response to a request for information"], "(b) who has been refused access", "18. Powers and functions of Information Commissions")],
     "answer": ("If the Public Information Officer does not decide your request within the period in Section 7(1) (thirty "
                "days), Section 7(2) treats this as a deemed refusal. You may then file a first appeal under Section "
                "19(1) within thirty days of the end of that period, to an officer senior in rank to the PIO in the same "
                "public authority. A second appeal lies within ninety days to the Central or State Information Commission "
                "(Section 19(3)). Section 18(1)(c) also lets a person who has not been given a response within the time "
                "limit complain to the Information Commission.")},
    {"name": "rti_second_appeal", "domain": "rti",
     "any": [r"second appeal", r"appeal.*information commission", r"information commission.*appeal", r"\bcic\b.*appeal", r"\bsic\b.*appeal"],
     "sources": [(RTI, r"19\.\s*Appeal", ["second appeal", "ninety days"], None, "19. Appeal")],
     "answer": ("Under Section 19(3) of the Right to Information Act, 2005, a second appeal against the decision of the first "
                "appellate authority lies to the Central Information Commission or the State Information Commission, as "
                "applicable, within 90 days from the date on which the decision should have been made or was actually "
                "received. The Commission may admit a late appeal if it is satisfied that the appellant had sufficient cause.")},
    {"name": "rti_first_appellate_authority", "domain": "rti",
     "any": [r"first appellate", r"appellate authority", r"who (hears|decides|handles|receives) (the )?(first )?appeal", r"appeal to whom", r"to whom.*appeal"],
     "sources": [(RTI, r"19\.\s*Appeal", ["senior in rank"], None, "19. Appeal")],
     "answer": ("Under Section 19(1) of the Right to Information Act, 2005, the first appeal is made to an officer who is "
                "senior in rank to the Central or State Public Information Officer in the same public authority. It must be "
                "filed within thirty days of the expiry of the period for a decision, or of receiving the decision; the "
                "officer may admit a late appeal for sufficient cause.")},
    {"name": "rti_private_bodies", "domain": "rti",
     "any": [r"private (compan|sector|bod|entit|firm|organi|business|employer|institution|school|hospital)", r"\bcompan(y|ies)\b", r"\bngo\b",
             r"landlord|neighbou?r|\bemployer\b|private (person|individual)|housing society|\bbank\b"],
     "all": [r"\brti\b|right to information|information act"],
     "sources": [(RTI, None, ["public authority\" means any authority or body or institution"], '(h) "public authority" means', "2(h). Definition of public authority"),
                 (RTI, None, ["information relating to any private body which can be accessed by a public authority"], '(f) "information" means', "2(f). Definition of information")],
     "answer": ("The RTI Act applies to \"public authorities\". Section 2(h) defines a public authority as any authority, body "
                "or institution of self-government established or constituted by or under the Constitution, by a law of "
                "Parliament or of a State Legislature, or by a government notification or order, and it includes bodies "
                "owned, controlled or substantially financed by the government and non-government organisations "
                "substantially financed by it. A private company that is not such a body is therefore not itself covered. "
                "Section 2(f) does allow a request for information relating to a private body when a public authority can "
                "access that information under any other law in force.")},
    {"name": "rti_reason", "domain": "rti",
     "any": [r"\breason", r"\bwhy\b.*(want|need|ask|seek)", r"personal details", r"purpose"],
     "all": [r"inform|rti|apply|application|request|ask"],
     # "What is the purpose of the RTI Act?" is not asking whether a reason must be given
     "none": [r"reject|refus|exempt|penalt", r"purpose of (the |this )?(rti|right to information|act|law)\b"],
     "sources": [(RTI, r"6\.\s*Request for obtaining information\.—|6\.\s*Request for obtaining information\.—", ["shall not be required to give any reason"], None, "6. Request for obtaining information")],
     "answer": ("No. Section 6(2) of the Right to Information Act, 2005 says an applicant making a request for information "
                "shall not be required to give any reason for requesting the information or any other personal details, "
                "except those that may be necessary for contacting him or her.")},

    {"name": "rti_appeals_overview", "domain": "rti",
     "any": [r"\bappeals?\b"],
     "all": [r"rti|right to information|information officer|\bpio\b|information commission|public authority|first appeal|second appeal"],
     "sources": [(RTI, r"19\.\s*Appeal", ["second appeal", "ninety days"], None, "19. Appeal")],
     "answer": ("Section 19 of the Right to Information Act, 2005 provides two appeals. A first appeal lies within thirty "
                "days of the end of the time for a decision, or of receiving the decision, to an officer senior in rank to the "
                "Public Information Officer in the same public authority; a late appeal can be admitted for sufficient cause "
                "(Section 19(1)). A second appeal lies within ninety days to the Central or State Information Commission "
                "(Section 19(3)). Each appeal is to be disposed of within thirty days, extendable to forty-five days in all "
                "(Section 19(6)), and in appeal proceedings the onus of proving that a denial was justified is on the "
                "Public Information Officer (Section 19(5)).")},

    # ------------------------------------------------------------------ Tenant
    {"name": "tenant_rent_increase", "domain": "tenant",
     "any": [r"increas", r"\braise", r"\bhike", r"more rent", r"rent (went|goes|is) up", r"revise"],
     "all": [r"rent|landlord"],
     "none": [r"\bevict", r"\bdeposit"],
     "sources": [(RENT, r"10\.\s*\(1\)", ["increases above the standard rent"], None, "10. Increase of rent above the standard rent not lawful"),
                 (RENT, r"11\.\s*\(1\)", ["4 per cent"], None, "11. Increases allowed to the landlord")],
     "answer": ("Only within the limits in the Act. Under Section 10(1) of the Maharashtra Rent Control Act, 1999 it is not "
                "lawful to claim or receive rent above the standard rent and the permitted increases. Breaking this rule is "
                "an offence punishable on conviction with imprisonment of up to three months, a fine of up to Rs. 5,000, or "
                "both (Section 10(2)). The increases the Act permits include 4 per cent per annum (Section 11(1)), a "
                "reasonable increase for an improvement or structural alteration (Section 11(2)), and increases linked to "
                "new rates, taxes or levies the landlord must pay (Section 12).")},
    {"name": "tenant_deposit", "domain": "tenant",
     "any": [r"security deposit", r"\bdeposit\b", r"advance (money|amount)", r"\bpagdi\b|\bpagri\b", r"\bpremium\b"],
     # a rental context is required: "deposit" alone routes "interest on a fixed deposit" here
     "all": [r"landlord|\btenan|\brent|\blease|licen[cs]|owner|\bflat\b|\bhouse\b|\broom\b|premises|\bpg\b|pagdi|pagri|agreement|security deposit"],
     "none": [r"\bcourt\b.*\bdeposit", r"deposit.*\bcourt\b"],
     "sources": [(RENT, r"56\.\s*Notwithstanding", ["fine, premium or other like sum or deposit"], None, "56. Right of tenant and landlord to receive lawful charges")],
     "answer": ("The Maharashtra Rent Control Act, 1999 does not say when or how a landlord must refund a security deposit. "
                "The only provision that deals with a deposit taken by a landlord is Section 56, which says it is lawful for a "
                "landlord to receive any fine, premium or other like sum or deposit in respect of the grant or renewal of a lease. "
                "Refund of a deposit is therefore mainly a matter of the terms of your agreement. Check what your "
                "agreement says, and for your options consult a legal professional or the Maharashtra State Legal "
                "Services Authority, listed below.")},
    {"name": "tenant_landlord_entry", "domain": "tenant",
     "any": [r"\benter", r"\bentry", r"\binspect", r"come (in|into|inside)", r"visit (my|the) (flat|house|room|home|premises)", r"comes? (in|into|over|inside)", r"walks? in", r"without (telling|informing|asking)", r"\bspy|surprise visit", r"without (my )?(permission|consent|notice)", r"\bkey\b"],
     "all": [r"landlord|owner|licensor"],
     "none": [r"\bevict", r"cut off|disconnect|water|electric"],
     "sources": [(RENT, r"28\.", ["inspect the premises let or given on licence"], None, "28. Inspection of premises")],
     "answer": ("Section 28 of the Maharashtra Rent Control Act, 1999 says the landlord is entitled to inspect the premises "
                "let or given on licence, at a reasonable time after giving prior notice to the tenant, licensee or "
                "occupier. So the Act's right of inspection is tied to a reasonable time and prior notice.")},
    {"name": "tenant_sublet", "domain": "tenant",
     "any": [r"sub-?let", r"sub-?leas", r"sub-?tenan", r"give (it|the (flat|house|room|premises)) (on|to).{0,20}(licen|another|someone)", r"transfer (my )?(tenancy|lease)", r"\bassign"],
     "sources": [(RENT, r"26\.\s*Notwithstanding", ["lawful for any tenant to sub-let"], None, "26. In absence of contract tenant not to sub-let or transfer or give on licence")],
     "answer": ("Under Section 26 of the Maharashtra Rent Control Act, 1999, subject to any contract to the contrary, it is not "
                "lawful for a tenant to sub-let or give on licence the whole or any part of the premises let to him, or to "
                "assign or transfer his interest in any other manner. The State Government may by notification permit "
                "transfer of interest in certain kinds of leases in specified areas, other than premises let for business, "
                "trade or storage. A contract that allows sub-letting changes the position, so check your agreement.")},
    {"name": "tenant_grounds", "domain": "tenant",
     "any": [r"grounds?", r"reasons? (for|to) evict", r"when can a landlord (evict|recover|ask)", r"on what basis", r"when can (a|the) landlord"],
     "all": [r"evict|possession|ejectment|vacate|recover"],
     "none": [r"licen[cs]e (end|expire|is over|has ended|period)", r"\bwithout notice"],
     "sources": [(RENT, r"16\.\s*\(1\)", ["entitled to recover possession of any premises if the court is satisfied"], None, "16. When landlord may recover possession"),
                 (RENT, None, ["without the landlord's consent given in writing, erected on the premises any permanent structure"], "(b) that the tenant has, without the landlord", "16. When landlord may recover possession (continued)")],
     "answer": ("Under Section 16(1) of the Maharashtra Rent Control Act, 1999 a landlord can recover possession only if the "
                "court is satisfied that one of the listed grounds exists. They include: the tenant doing an act contrary to "
                "clause (o) of section 108 of the Transfer of Property Act, 1882; building a permanent structure without the "
                "landlord's written consent; conduct that is a nuisance or annoyance to neighbouring occupiers; the tenant "
                "having given notice to quit and the landlord having acted on it; a premises let for residence because of "
                "the tenant's employment with the landlord after that employment has ended; premises reasonably and bona fide "
                "required by the landlord for occupation, for repairs that cannot be done without vacating, or for "
                "demolition and rebuilding; and premises not used for the purpose for which they were let for a continuous "
                "period of six months without reasonable cause. Section 15 protects a tenant who pays or is ready and willing "
                "to pay the standard rent and permitted increases and observes the other conditions of the tenancy.")},
    {"name": "tenant_licence_end", "domain": "tenant",
     "any": [r"licen[cs]e.{0,25}(end|expire|over|terminat|period)", r"(end|expir|termination|period).{0,25}licen[cs]e", r"leave and licen[cs]e.{0,30}possession"],
     "sources": [(RENT, r"24\.", ["landlord shall be entitled to recover"], None, "24. Recovery of possession on expiry of licence")],
     "answer": ("Section 24 of the Maharashtra Rent Control Act, 1999 deals with residential premises given on licence. After "
                "the licence period expires, the licensee must deliver possession; if this does not happen, the landlord may "
                "apply to the Competent Authority, which may pass an eviction order after being satisfied that the licence "
                "period has expired.")},

    # ------------------------------------------------------------------ Consumer
    {"name": "consumer_jurisdiction", "domain": "consumer",
     "any": [r"which (commission|forum|court)", r"\b(lakh|lakhs|crore|crores)\b", r"pecuniary", r"state commission", r"national commission",
             r"where (do|should|can) i (file|go|approach).{0,40}(worth|value|rs|₹)"],
     "none": [r"\bpenalt", r"\bfine\b"],
     "sources": [(CPA, r"34\.\s*\(1\)", ["does not exceed one crore rupees"], None, "34. Jurisdiction of the District Commission"),
                 (CPA, r"47\.\s*\(1\)", ["exceeds rupees one crore"], None, "47. Jurisdiction of the State Commission"),
                 (CPA, r"58\.\s*\(1\)", ["exceeds ten crore rupees"], None, "58. Jurisdiction of the National Commission")],
     "answer": _jurisdiction_answer},
    {"name": "consumer_unfair_trade_practice", "domain": "consumer",
     "any": [r"unfair trade practice", r"unfair (method|practice)", r"deceptive practice"],
     "sources": [(CPA, r"2\.\s*In this Act", ['"unfair trade practice" means'], '(47) "unfair trade practice" means', "2(47). Definition of unfair trade practice")],
     "answer": ("Section 2(47) of the Consumer Protection Act, 2019 defines an unfair trade practice as a trade practice "
                "which, for the purpose of promoting the sale, use or supply of any goods or the provision of any service, "
                "adopts any unfair method or unfair or deceptive practice. The Act's examples include falsely representing "
                "that goods or services are of a particular standard, quality, quantity or grade; passing off second-hand or "
                "reconditioned goods as new; falsely claiming sponsorship, approval or performance characteristics; making a "
                "false or misleading statement about the need for or usefulness of goods or services; and giving a warranty "
                "or guarantee that is not based on an adequate or proper test.")},
    {"name": "consumer_misleading_ad", "domain": "consumer",
     "any": [r"misleading (ad|advert)", r"false (ad|advert)", r"fake (ad|advert)", r"deceptive (ad|advert)", r"advertis"],
     "sources": [(CPA, r"89\.", ["false or misleading advertisement"], None, "89. Punishment for false or misleading advertisement")],
     "answer": ("Yes. Under Section 89 of the Consumer Protection Act, 2019, a manufacturer or service provider who causes a "
                "false or misleading advertisement prejudicial to the interest of consumers to be made can be punished with "
                "imprisonment of up to two years and a fine of up to ten lakh rupees. For every subsequent offence the "
                "punishment can be imprisonment of up to five years and a fine of up to fifty lakh rupees.")},
    {"name": "consumer_product_liability", "domain": "consumer",
     "any": [r"product liability", r"liable for (a )?defective", r"harm caused by (a )?defective", r"defective product.{0,30}(injur|harm|damage)"],
     "sources": [(CPA, r"83\.", ["A product liability action may be brought"], None, "83. Product liability action"),
                 (CPA, r"84\.\s*\(1\)", ["product manufacturer shall be liable"], None, "84. Liability of product manufacturer"),
                 (CPA, r"87\.\s*\(1\)", ["cannot be brought against the product seller"], None, "87. Exceptions to product liability action")],
     "answer": ("Product liability is dealt with in Sections 82 to 87 of the Consumer Protection Act, 2019. Under Section 83, a "
                "complainant may bring a product liability action against a product manufacturer, a product service provider "
                "or a product seller for any harm caused by a defective product. Under Section 84, a manufacturer is liable "
                "if, for example, the product has a manufacturing defect, is defective in design, deviates from "
                "manufacturing specifications or does not conform to the express warranty. Section 87 lists cases where an "
                "action cannot be brought, for example against a product seller if the product was misused, altered or "
                "modified at the time of harm.")},

    # ------------------------------------------------------------------ POSH
    {"name": "posh_penalty", "domain": "harassment",
     "any": [r"penalt", r"punish", r"\bfine\b", r"consequence", r"what happens if", r"liable"],
     "all": [r"employer|company|organi[sz]ation|committee|constitute|set up|fail"],
     "none": [r"\bpio\b", r"\brti\b"],
     "sources": [(POSH, r"26\.", ["constitute an Internal Committee", "fifty thousand"], None, "26. Penalty for non-compliance with provisions of Act")],
     "answer": ("Under Section 26 of the POSH Act, 2013, an employer who fails to constitute an Internal Committee under "
                "Section 4, fails to take action under Sections 13, 14 and 22, or contravenes other provisions of the Act "
                "is punishable with a fine of up to fifty thousand rupees. For a repeat offence the punishment can be "
                "twice that, and the cancellation, withdrawal or non-renewal of the licence or registration needed to carry "
                "on the business or activity is also provided for.")},
    {"name": "posh_confidentiality", "domain": "harassment",
     "any": [r"confidential", r"\bname\b.{0,30}(public|reveal|disclos|known|published)", r"(public|reveal|disclos|publish).{0,30}\bname\b", r"\bidentity", r"\bprivacy", r"kept (secret|private)", r"made public", r"publish", r"disclos", r"anonymous", r"reveal"],
     "sources": [(POSH, r"16\.", ["shall not be published, communicated or made known to the public"], None, "16. Prohibition of publication or making known contents of complaint and inquiry proceedings")],
     "answer": ("Yes. Section 16 of the POSH Act, 2013 says that, despite anything in the Right to Information Act, 2005, the "
                "contents of the complaint, the identity and addresses of the aggrieved woman, the respondent and the "
                "witnesses, any information about conciliation and inquiry proceedings, the Committee's recommendations and "
                "the action taken by the employer or District Officer must not be published, communicated or made known to "
                "the public, press and media in any manner. Information may be shared about the justice secured to a victim "
                "of sexual harassment, without disclosing her name, identity, address or other particulars.")},
    {"name": "posh_conciliation", "domain": "harassment",
     "any": [r"conciliat", r"settle", r"compromise", r"mediat"],
     "sources": [(POSH, r"10\.", ["conciliation"], None, "10. Conciliation")],
     "answer": ("Yes, in a limited way. Under Section 10 of the POSH Act, 2013, before starting an inquiry and at the request "
                "of the aggrieved woman, the Internal Committee or Local Committee may take steps to settle the matter between "
                "her and the respondent through conciliation. No monetary settlement can be made as a basis of conciliation. "
                "Where a settlement is reached, the Committee records it, forwards it to the employer or District Officer for "
                "action, and gives copies to the aggrieved woman and the respondent. Once a settlement is reached, no further "
                "inquiry is conducted (Section 10(4)).")},
    {"name": "posh_definition", "domain": "harassment",
     "any": [r"what (counts|is|constitutes|qualifies|amounts)", r"define", r"definition", r"meaning of", r"what does .* mean", r"examples? of"],
     "all": [r"harass"],
     "none": [r"penalt", r"complain", r"file", r"time limit", r"committee"],
     "sources": [(POSH, r"2\.\s*In this Act", ['"sexual harassment" includes'], '(n) "sexual harassment" includes', "2(n). Definition of sexual harassment")],
     "answer": ("Section 2(n) of the POSH Act, 2013 says sexual harassment includes any one or more of these unwelcome acts or "
                "behaviour, whether directly or by implication: physical contact and advances; a demand or request for sexual "
                "favours; making sexually coloured remarks; showing pornography; or any other unwelcome physical, verbal or "
                "non-verbal conduct of a sexual nature.")},
]


def _matches(rule, lower):
    if not any(re.search(p, lower) for p in rule["any"]):
        return False
    if any(not re.search(p, lower) for p in rule.get("all", [])):
        return False
    if any(re.search(p, lower) for p in rule.get("none", [])):
        return False
    return True


def match(query, domain):
    lower = query.lower()
    for rule in RULES:
        if rule["domain"] == domain and _matches(rule, lower):
            return rule
    return None


def resolve(rule, query, chunks):
    """Return (answer_text, [chunks], [titles]) or None if any cited chunk cannot be found in the index."""
    found, titles = [], []
    for source, start, phrases, focus, title in rule["sources"]:
        chunk = find_chunk(chunks, source, start, phrases, focus)
        if chunk is None:
            return None
        found.append(chunk)
        titles.append(title)
    answer = rule["answer"](query) if callable(rule["answer"]) else rule["answer"]
    return answer, found, titles
