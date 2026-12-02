"""Static, predefined seed content for the platform.

All information here is GENERAL and for informational purposes only.
It is intentionally hand-curated (no AI/ML involved).
"""

DOMAINS = [
    {"name": "tenant", "description": "Tenant and rental issues: deposits, agreements, eviction, rent."},
    {"name": "consumer", "description": "Consumer rights: defective goods, deficient services, refunds, complaints."},
    {"name": "harassment", "description": "Harassment: workplace harassment (POSH), stalking, safety and complaints."},
    {"name": "rti", "description": "Right to Information: filing requests, timelines, fees and appeals."},
]

# Realistic, general legal information for India across the four domains.
LEGAL_INFORMATION = [
    # ---------------- TENANT ----------------
    {
        "domain": "tenant",
        "title": "Return of Security Deposit",
        "section": "Model Tenancy Act, 2021 — Sec. 11",
        "jurisdiction": "India (model law; adopted state-wise)",
        "source_url": "https://mohua.gov.in/",
        "content": (
            "A landlord must return the security deposit to the tenant at the time of taking over "
            "vacant possession, after deducting any lawful dues (unpaid rent or the cost of agreed "
            "repairs). Under the Model Tenancy Act, 2021 the security deposit for residential premises "
            "is capped at two months' rent. Undue withholding of the deposit can be challenged before "
            "the Rent Authority/Rent Court in states that have adopted the Act, or under the applicable "
            "state Rent Control law."
        ),
    },
    {
        "domain": "tenant",
        "title": "Written Tenancy Agreement",
        "section": "Model Tenancy Act, 2021 — Sec. 4",
        "jurisdiction": "India (model law)",
        "source_url": "https://mohua.gov.in/",
        "content": (
            "Every tenancy should be backed by a written agreement stating rent, deposit, duration and "
            "the responsibilities of each party. Registering the agreement protects both landlord and "
            "tenant and is the primary evidence in any dispute. Keep dated payment receipts and all "
            "written communication."
        ),
    },
    {
        "domain": "tenant",
        "title": "Notice and Eviction",
        "section": "Model Tenancy Act, 2021 — Sec. 21 & 22",
        "jurisdiction": "India (model law)",
        "source_url": "https://mohua.gov.in/",
        "content": (
            "A landlord generally cannot evict a tenant without following due process. Eviction requires "
            "valid grounds (such as non-payment of rent or misuse of premises) and an order from the Rent "
            "Court/Authority. A tenant is entitled to reasonable written notice. Self-help eviction — "
            "changing locks or cutting utilities — is not permitted."
        ),
    },
    # ---------------- CONSUMER ----------------
    {
        "domain": "consumer",
        "title": "Rights of a Consumer",
        "section": "Consumer Protection Act, 2019 — Sec. 2(9)",
        "jurisdiction": "India",
        "source_url": "https://consumeraffairs.nic.in/",
        "content": (
            "Consumers have the right to be protected against goods and services that are hazardous, the "
            "right to be informed, the right to choose, the right to be heard, the right to seek redressal "
            "and the right to consumer education. A defective product or deficient service can be taken up "
            "with the seller/service provider and, if unresolved, before a Consumer Commission."
        ),
    },
    {
        "domain": "consumer",
        "title": "Filing a Consumer Complaint",
        "section": "Consumer Protection Act, 2019 — Sec. 35 & 34",
        "jurisdiction": "India",
        "source_url": "https://edaakhil.nic.in/",
        "content": (
            "A complaint can be filed before the District Commission (claims up to Rs.50 lakh), the State "
            "Commission (Rs.50 lakh to Rs.2 crore) or the National Commission (above Rs.2 crore). "
            "Complaints can be filed online via the e-Daakhil portal. A complaint should ordinarily be "
            "filed within two years from the date the cause of action arose, along with supporting "
            "documents like the invoice and correspondence."
        ),
    },
    {
        "domain": "consumer",
        "title": "Defective Product and Refund",
        "section": "Consumer Protection Act, 2019 — Sec. 2(10) & 2(11)",
        "jurisdiction": "India",
        "source_url": "https://consumerhelpline.gov.in/",
        "content": (
            "For a defective product or deficiency in service you may seek repair, replacement or refund. "
            "First raise a written complaint with the seller and retain proof. If unresolved, escalate to "
            "the National Consumer Helpline (1915) and then file a formal complaint before the appropriate "
            "Consumer Commission."
        ),
    },
    # ---------------- HARASSMENT ----------------
    {
        "domain": "harassment",
        "title": "Workplace Harassment (POSH)",
        "section": "Sexual Harassment of Women at Workplace Act, 2013 — Sec. 9",
        "jurisdiction": "India",
        "source_url": "https://wcd.nic.in/",
        "content": (
            "Every employer with 10 or more employees must constitute an Internal Committee (IC) to receive "
            "complaints of sexual harassment at the workplace. An aggrieved woman may submit a written "
            "complaint to the IC within three months of the incident (extendable). The IC must complete its "
            "inquiry within 90 days and maintain confidentiality throughout."
        ),
    },
    {
        "domain": "harassment",
        "title": "Local Committee for Establishments",
        "section": "POSH Act, 2013 — Sec. 6",
        "jurisdiction": "India",
        "source_url": "https://wcd.nic.in/",
        "content": (
            "Where an Internal Committee is not available (for example, in very small establishments or when "
            "the complaint is against the employer), a complaint may be made to the Local Committee "
            "constituted by the District Officer. The She-Box portal also allows online filing of workplace "
            "harassment complaints."
        ),
    },
    {
        "domain": "harassment",
        "title": "Stalking and Criminal Intimidation",
        "section": "Bharatiya Nyaya Sanhita, 2023 — Sec. 78 (stalking)",
        "jurisdiction": "India",
        "source_url": "https://www.indiacode.nic.in/",
        "content": (
            "Stalking, unwanted contact and intimidation may amount to criminal offences. A First "
            "Information Report (FIR) can be filed at the police station having jurisdiction, and many "
            "states allow online FIR/e-complaint for such matters. In an emergency, dial 112, or the women's "
            "helpline 181."
        ),
    },
    # ---------------- RTI ----------------
    {
        "domain": "rti",
        "title": "Filing an RTI Request",
        "section": "Right to Information Act, 2005 — Sec. 6",
        "jurisdiction": "India (Central public authorities)",
        "source_url": "https://rtionline.gov.in/",
        "content": (
            "Any citizen may request information from a public authority by applying in writing (or "
            "electronically) to the Public Information Officer (PIO), specifying the information sought. "
            "For Central public authorities, requests can be filed online through the RTI Online portal. "
            "No reason for seeking the information needs to be given."
        ),
    },
    {
        "domain": "rti",
        "title": "Time Limit for a Reply",
        "section": "Right to Information Act, 2005 — Sec. 7",
        "jurisdiction": "India",
        "source_url": "https://rtionline.gov.in/",
        "content": (
            "The PIO must ordinarily provide the information within 30 days of receiving the request. Where "
            "the information concerns the life or liberty of a person, it must be provided within 48 hours. "
            "The standard application fee is Rs.10 for Central public authorities (with exemptions for "
            "persons below the poverty line)."
        ),
    },
    {
        "domain": "rti",
        "title": "First Appeal",
        "section": "Right to Information Act, 2005 — Sec. 19(1)",
        "jurisdiction": "India",
        "source_url": "https://rtionline.gov.in/",
        "content": (
            "If you do not receive a response within the time limit, or are dissatisfied with the reply, you "
            "may file a First Appeal to the First Appellate Authority within 30 days. A Second Appeal to the "
            "Information Commission may be filed within 90 days of the First Appeal decision."
        ),
    },
]

PORTALS = [
    {
        "name": "RTI Online",
        "domain": "rti",
        "description": "Central Government portal to file Right to Information requests and first appeals online.",
        "url": "https://rtionline.gov.in/",
        "steps": [
            "Open the RTI Online portal and read the guidelines",
            "Click 'Submit Request' and select the relevant Ministry/Department",
            "Fill in your details and the information you are seeking",
            "Pay the Rs.10 application fee online",
            "Note the registration number to track the status",
        ],
        "required_documents": [
            "Applicant identity details",
            "Clear description of information sought",
            "BPL certificate (only if claiming fee exemption)",
        ],
    },
    {
        "name": "National Consumer Helpline",
        "domain": "consumer",
        "description": "Central helpline (1915) and portal for registering consumer grievances before formal litigation.",
        "url": "https://consumerhelpline.gov.in/",
        "steps": [
            "Register or log in on the consumer helpline portal",
            "Select the sector and company/complaint category",
            "Enter the complaint details and desired resolution",
            "Upload supporting documents (invoice, correspondence)",
            "Submit and note the docket number to track progress",
        ],
        "required_documents": [
            "Invoice or proof of purchase",
            "Order/booking details",
            "Screenshots or copies of prior correspondence",
        ],
    },
    {
        "name": "e-Daakhil (Consumer Commissions)",
        "domain": "consumer",
        "description": "Official portal to file a formal consumer complaint before District/State/National Commissions.",
        "url": "https://edaakhil.nic.in/",
        "steps": [
            "Create an account on the e-Daakhil portal",
            "Choose the appropriate Commission based on claim value",
            "Draft the complaint and enter opposite-party details",
            "Upload the complaint, affidavit and evidence",
            "Pay the fee and submit; save the case number",
        ],
        "required_documents": [
            "Complaint and affidavit",
            "Invoice / proof of transaction",
            "Evidence of defect or deficiency",
        ],
    },
    {
        "name": "SHe-Box (Workplace Harassment)",
        "domain": "harassment",
        "description": "Online complaint box for reporting sexual harassment at the workplace.",
        "url": "https://shebox.wcd.gov.in/",
        "steps": [
            "Open the SHe-Box portal",
            "Select whether you are a government or private-sector employee",
            "Register your complaint with incident details",
            "Attach any supporting evidence",
            "Submit; the complaint is routed to the concerned authority",
        ],
        "required_documents": [
            "Details of the incident (date, place, persons)",
            "Any supporting evidence (messages, emails)",
            "Employment details",
        ],
    },
    {
        "name": "National Cyber Crime / Women Safety (112 & 181)",
        "domain": "harassment",
        "description": "Emergency and helpline services for harassment, stalking and safety concerns.",
        "url": "https://cybercrime.gov.in/",
        "steps": [
            "For emergencies dial 112; women's helpline is 181",
            "For online harassment, open the cyber crime portal",
            "Choose 'Report Women/Child related crime' if applicable",
            "Provide incident details and evidence",
            "Submit and preserve the acknowledgement",
        ],
        "required_documents": [
            "Incident description",
            "Screenshots / call records",
            "Identity details (may be kept confidential in some categories)",
        ],
    },
    {
        "name": "State Rent Authority (Model Tenancy Act)",
        "domain": "tenant",
        "description": "Rent Authority/Court for tenancy disputes in states that have adopted the Model Tenancy Act.",
        "url": "https://mohua.gov.in/",
        "steps": [
            "Check whether your state has adopted the Model Tenancy Act",
            "Gather your tenancy agreement and payment receipts",
            "Approach the designated Rent Authority/Rent Court",
            "File an application describing the dispute",
            "Attend the hearing and present your evidence",
        ],
        "required_documents": [
            "Written tenancy agreement",
            "Rent and deposit payment receipts",
            "Written communication with the landlord",
        ],
    },
]
