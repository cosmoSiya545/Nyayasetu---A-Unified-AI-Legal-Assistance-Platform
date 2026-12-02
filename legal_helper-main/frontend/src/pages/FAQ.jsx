import { useState } from "react";
import { ChevronDown, Scale } from "lucide-react";
import { DISCLAIMER_TEXT } from "../utils/constants";

const FAQS = [
  {
    q: "Is this legal advice?",
    a: "No. NyayaSetu provides general legal information to help you understand your rights and the options available. It is not a substitute for advice from a qualified lawyer who can review the specific facts of your situation.",
  },
  {
    q: "Which areas of law does the platform cover?",
    a: "Four domains: tenant and rent matters (Maharashtra Rent Control Act, 1999), consumer protection (Consumer Protection Act, 2019), workplace sexual harassment (POSH Act, 2013) and the Right to Information (RTI Act, 2005).",
  },
  {
    q: "Where does the information come from?",
    a: "Answers come from the official text of these four Acts. Common questions are answered directly from the relevant section; other questions use retrieval and a language model, and an answer is shown only if an automatic check finds it supported by the cited text. Each response cites the Act and section so you can verify it at the source. Questions outside these four areas are politely declined.",
  },
  {
    q: "How does the government portal guidance work?",
    a: "For each domain we list the relevant official portals — such as RTI Online, the National Consumer Helpline, SHe-Box and e-Daakhil — along with the typical steps and documents needed to file.",
  },
  {
    q: "What is the document modernizer?",
    a: "You can upload a dense legal document (PDF, Word or text). The platform extracts the text and produces a plain-language, side-by-side version by simplifying common legal phrasing. It does not alter the legal meaning or replace professional review.",
  },
  {
    q: "Is my data private?",
    a: "Your account, saved answers and uploaded documents are tied to your login and are not shared. Uploaded files are stored to support the modernizer feature and can be deleted from your account.",
  },
  {
    q: "Is the platform free to use?",
    a: "Yes. Creating an account and using the core features is free.",
  },
];

function Item({ item, open, onToggle }) {
  return (
    <div className="border-b border-slate-200">
      <button
        onClick={onToggle}
        className="flex w-full items-center justify-between gap-4 py-5 text-left"
        aria-expanded={open}
      >
        <span className="font-medium text-ink-900">{item.q}</span>
        <ChevronDown
          size={20}
          className={`shrink-0 text-slate-400 transition-transform ${open ? "rotate-180" : ""}`}
        />
      </button>
      {open && <p className="pb-5 pr-8 text-sm leading-relaxed text-slate-600">{item.a}</p>}
    </div>
  );
}

export default function FAQ() {
  const [openIndex, setOpenIndex] = useState(0);

  return (
    <div className="bg-white">
      <section className="border-b border-slate-200 bg-slate-50">
        <div className="container-page py-16 text-center">
          <h1 className="font-serif text-4xl font-semibold text-ink-900">Help &amp; FAQ</h1>
          <p className="mx-auto mt-3 max-w-xl text-slate-500">
            Answers to common questions about how NyayaSetu works and what it can help with.
          </p>
        </div>
      </section>

      <div className="container-page py-14">
        {/* Prominent disclaimer */}
        <div className="mx-auto max-w-3xl">
          <div className="flex gap-4 rounded-2xl border-2 border-brass-300 bg-brass-50 p-5">
            <span className="inline-flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-brass-100 text-brass-700">
              <Scale size={22} />
            </span>
            <div>
              <p className="font-serif text-lg font-semibold text-ink-900">Important disclaimer</p>
              <p className="mt-1 text-sm leading-relaxed text-ink-700">{DISCLAIMER_TEXT}</p>
            </div>
          </div>

          <div className="mt-10">
            {FAQS.map((item, i) => (
              <Item
                key={item.q}
                item={item}
                open={openIndex === i}
                onToggle={() => setOpenIndex(openIndex === i ? -1 : i)}
              />
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
