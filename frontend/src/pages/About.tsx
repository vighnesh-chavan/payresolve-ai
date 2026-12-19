import React from "react";
import { ArrowUpRight, ArrowRight, ShieldCheck, Scale, Eye } from "lucide-react";
import { LiquidBackdrop } from "../components/LiquidBackdrop";
import {
  MagneticButton,
  MaskedReveal,
  ScrollReveal,
} from "../components/MotionPrimitives";
import payresolveLogo from "../assets/payresolve-logo.webp";

interface Props {
  onOpenWorkspace: () => void;
}

const STACK = [
  "Google ADK",
  "Gemini 4 Neon",
  "Gemini Embedding 2",
  "Gemini Decision 2",
  "Nano Banana 2.1",
  "FastAPI",
  "PostgreSQL 16",
  "SQLAlchemy",
  "React 18 + TypeScript",
  "Tailwind CSS",
  "Framer Motion + Lenis",
  "Docker Compose",
  "Cloud Run",
];

export function About({ onOpenWorkspace }: Props) {
  return (
    <div className="bg-[#F4F6FA] text-[#111111]">
      {/* Dark Obsidian Hero Banner */}
      <section className="relative overflow-hidden bg-[#050914] px-6 pb-20 pt-36 text-white sm:pt-44">
        <LiquidBackdrop />
        <div className="relative z-10 mx-auto max-w-4xl">
          <div className="flex flex-col items-start gap-7 sm:flex-row sm:items-center">
            <img
              src={payresolveLogo}
              alt="PayResolve emblem"
              className="h-24 w-24 shrink-0 rounded-2xl object-cover ring-1 ring-white/15"
            />
            <div>
              <p className="text-xs font-semibold uppercase tracking-[0.14em] text-[#7DD3FC]">
                Builder & Solo Developer
              </p>
              <h1 className="font-display mt-2 text-4xl font-bold tracking-[-0.035em] text-white sm:text-6xl">
                <MaskedReveal immediate delay={0.08}>
                  Vighnesh{" "}
                  <span className="font-serif-accent font-normal italic text-[#E0F2FE]">
                    Chavan
                  </span>
                </MaskedReveal>
              </h1>
              <p className="mt-2 text-base text-white/70">
                Creator of PayResolve AI · Gemini 4 Idea Sprints, Pune
              </p>
              <div className="mt-6 flex flex-wrap items-center gap-3">
                <MagneticButton>
                  <a
                    href="https://www.linkedin.com/in/vighnesh-chavan/"
                    target="_blank"
                    rel="noopener noreferrer"
                    className="group inline-flex items-center gap-2 rounded-full bg-[#2563EB] px-5 py-2.5 text-sm font-semibold text-white transition hover:bg-[#1D4ED8]"
                  >
                    <span>Connect on LinkedIn</span>
                    <ArrowUpRight className="h-4 w-4 transition group-hover:translate-x-0.5 group-hover:-translate-y-0.5" />
                  </a>
                </MagneticButton>
                <button
                  onClick={onOpenWorkspace}
                  className="liquid-glass-dark inline-flex items-center gap-2 rounded-full px-5 py-2.5 text-sm font-medium text-white transition hover:bg-white/[0.14]"
                >
                  Explore Workspace
                  <ArrowRight className="h-4 w-4" />
                </button>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Story */}
      <section className="mx-auto max-w-4xl px-6 py-20">
        <ScrollReveal className="rounded-2xl border border-black/[0.07] bg-white p-8 sm:p-12">
          <h2 className="font-display text-2xl font-bold tracking-[-0.025em] text-[#111111] sm:text-3xl">
            <MaskedReveal>Why I built PayResolve AI</MaskedReveal>
          </h2>
          <div className="mt-5 space-y-4 text-base leading-relaxed text-[#515154]">
            <p>
              When a customer’s money gets debited and an order still fails, the standard answer across most commerce apps is frustratingly vague: <em>“Please wait 5–7 business days.”</em> Meanwhile, support engineers manually bounce between payment gateways, order tables, webhook logs, and refund queues to reconstruct what happened.
            </p>
            <p>
              PayResolve AI was built in an 8-hour solo sprint for <strong>Gemini 4 Idea Sprints, Pune</strong> to prove a safer way to bring AI into high-stakes financial operations: let an agent gather verified evidence and cite policy, let a calibrated decision model score risk and prompt-injection threats, and keep deterministic backend rules and human reviewers firmly in charge of every state change.
            </p>
          </div>
        </ScrollReveal>
      </section>

      {/* Core Principles */}
      <section className="mx-auto max-w-4xl px-6 pb-20">
        <ScrollReveal>
          <h2 className="text-xs font-semibold uppercase tracking-[0.14em] text-[#6E6E73]">
            Core Principles
          </h2>
        </ScrollReveal>
        <div className="mt-6 grid grid-cols-1 gap-5 md:grid-cols-3">
          <ScrollReveal delay={0}>
            <div className="liquid-card h-full rounded-2xl bg-white p-7">
              <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-[#F0F7FF] text-[#2563EB]">
                <ShieldCheck className="h-5 w-5" />
              </div>
              <h3 className="font-display mt-5 text-lg font-bold tracking-[-0.015em] text-[#111111]">
                Agent proposes. Backend enforces.
              </h3>
              <p className="mt-2 text-sm leading-relaxed text-[#6E6E73]">
                The AI has zero write tools. A deterministic validator, idempotency key, and human approval gate stand between every recommendation and execution.
              </p>
            </div>
          </ScrollReveal>

          <ScrollReveal delay={0.1}>
            <div className="liquid-card h-full rounded-2xl bg-white p-7">
              <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-[#F5F3FF] text-[#553CC9]">
                <Scale className="h-5 w-5" />
              </div>
              <h3 className="font-display mt-5 text-lg font-bold tracking-[-0.015em] text-[#111111]">
                Calibrated probabilities over vibes.
              </h3>
              <p className="mt-2 text-sm leading-relaxed text-[#6E6E73]">
                Using Gemini Decision 2 alongside the ADK agent turns qualitative reasoning into measurable risk scores and injection probabilities.
              </p>
            </div>
          </ScrollReveal>

          <ScrollReveal delay={0.2}>
            <div className="liquid-card h-full rounded-2xl bg-white p-7">
              <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-[#ECFDF3] text-[#006B24]">
                <Eye className="h-5 w-5" />
              </div>
              <h3 className="font-display mt-5 text-lg font-bold tracking-[-0.015em] text-[#111111]">
                Radical data honesty.
              </h3>
              <p className="mt-2 text-sm leading-relaxed text-[#6E6E73]">
                Every evidence card discloses its exact source mode—never disguising synthetic fixtures or simulated refunds as live bank transactions.
              </p>
            </div>
          </ScrollReveal>
        </div>
      </section>

      {/* Tech Stack */}
      <section className="mx-auto max-w-4xl px-6 pb-24">
        <ScrollReveal>
          <h2 className="text-xs font-semibold uppercase tracking-[0.14em] text-[#6E6E73]">
            Built With
          </h2>
          <div className="mt-5 flex flex-wrap gap-2.5">
            {STACK.map((item) => (
              <span
                key={item}
                className="rounded-lg border border-black/[0.07] bg-white px-3.5 py-2 text-xs font-medium text-[#111111]"
              >
                {item}
              </span>
            ))}
          </div>
        </ScrollReveal>
      </section>
    </div>
  );
}
