import React, { useEffect, useRef, useState } from "react";
import { motion } from "framer-motion";
import Lenis from "lenis";
import { KeyRound } from "lucide-react";
import { fetchScenarios, getDemoToken, setDemoToken } from "./api";
import { EXPO_OUT, ScrollProgressBar } from "./components/MotionPrimitives";
import { Landing } from "./pages/Landing";
import { About } from "./pages/About";
import { Dashboard } from "./pages/Dashboard";
import { NewInvestigation } from "./pages/NewInvestigation";
import { InvestigationWorkspace } from "./pages/InvestigationWorkspace";
import payresolveLogo from "./assets/payresolve-logo.webp";

type View =
  | { page: "landing" }
  | { page: "dashboard" }
  | { page: "new" }
  | { page: "workspace"; id: string }
  | { page: "about" };

export default function App() {
  const [view, setView] = useState<View>({ page: "landing" });
  const [token, setToken] = useState(getDemoToken());
  const [editingToken, setEditingToken] = useState(false);
  const [scrolledPastHero, setScrolledPastHero] = useState(false);
  const lenisRef = useRef<Lenis | null>(null);

  // Prefetch scenarios on initial load so New Case renders instantaneously
  useEffect(() => {
    fetchScenarios().catch(() => {});
  }, []);

  // Lusion-grade buttery smooth scrolling via Lenis (respects prefers-reduced-motion)
  useEffect(() => {
    const prefersReduced =
      typeof window !== "undefined" &&
      window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (prefersReduced) return;

    const lenis = new Lenis({
      duration: 1.15,
      easing: (t) => Math.min(1, 1.001 - Math.pow(2, -10 * t)),
      smoothWheel: true,
    });
    lenisRef.current = lenis;

    let rafId = 0;
    function raf(time: number) {
      lenis.raf(time);
      rafId = requestAnimationFrame(raf);
    }
    rafId = requestAnimationFrame(raf);

    return () => {
      cancelAnimationFrame(rafId);
      lenis.destroy();
      lenisRef.current = null;
    };
  }, []);

  useEffect(() => {
    function onScroll() {
      if (view.page === "landing") {
        setScrolledPastHero(window.scrollY > window.innerHeight * 0.84);
      } else if (view.page === "about") {
        setScrolledPastHero(window.scrollY > 340);
      } else {
        setScrolledPastHero(true);
      }
    }
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
    window.addEventListener("resize", onScroll, { passive: true });
    return () => {
      window.removeEventListener("scroll", onScroll);
      window.removeEventListener("resize", onScroll);
    };
  }, [view.page]);

  function navigate(next: View) {
    setView(next);
    if (lenisRef.current) {
      lenisRef.current.scrollTo(0, { immediate: true });
    } else {
      window.scrollTo(0, 0);
    }
  }

  function saveToken(val: string) {
    setToken(val);
    setDemoToken(val);
  }

  const navItems: Array<{ id: "landing" | "dashboard" | "new" | "about"; label: string }> = [
    { id: "landing", label: "Overview" },
    { id: "dashboard", label: "Workspace" },
    { id: "new", label: "New Case" },
    { id: "about", label: "About" },
  ];

  const activeNav = view.page === "workspace" ? "dashboard" : view.page;
  const isDarkHeroPage = view.page === "landing" || view.page === "about";
  const useDarkGlass = isDarkHeroPage && !scrolledPastHero;
  const pillClass = useDarkGlass
    ? "liquid-glass-dark text-white"
    : "liquid-glass-light text-[#111111]";

  return (
    <div className="min-h-screen bg-[#F4F6FA] text-[#111111]">
      <ScrollProgressBar />

      {/* Coditas-style Floating 3-Pill Optical Liquid Glass Navbar */}
      <header className="pointer-events-none fixed inset-x-0 top-5 z-40 px-5 sm:px-8">
        <div className="mx-auto flex max-w-7xl items-center justify-between gap-3">
          {/* Left Pill: Brand Logo + Wordmark */}
          <button
            onClick={() => navigate({ page: "landing" })}
            className={`pointer-events-auto inline-flex h-11 items-center gap-2.5 rounded-full pl-2 pr-4 transition-all duration-300 hover:scale-[1.02] ${pillClass}`}
          >
            <img
              src={payresolveLogo}
              alt="PayResolve logo"
              className="h-7 w-7 rounded-full object-cover ring-1 ring-white/25"
            />
            <span className="font-display text-[15px] font-bold tracking-[-0.02em]">
              PayResolve
              <span
                className={`ml-1 font-sans text-[12px] font-normal tracking-normal ${
                  useDarkGlass ? "text-white/50" : "text-[#6E6E73]"
                }`}
              >
                / ai
              </span>
            </span>
          </button>

          {/* Center Pill: Navigation */}
          <nav
            aria-label="Primary"
            className={`pointer-events-auto hidden h-11 items-center gap-1 rounded-full px-1.5 transition-all duration-300 sm:flex ${pillClass}`}
          >
            {navItems.map((item) => {
              const active = activeNav === item.id;
              return (
                <button
                  key={item.id}
                  onClick={() => navigate({ page: item.id })}
                  className={`rounded-full px-4 py-1.5 text-[13px] font-medium transition ${
                    active
                      ? useDarkGlass
                        ? "bg-white/[0.18] text-white shadow-[inset_0_1px_0_rgba(255,255,255,0.28)]"
                        : "bg-[#111111] text-white shadow-sm"
                      : useDarkGlass
                      ? "text-white/75 hover:bg-white/[0.08] hover:text-white"
                      : "text-[#515154] hover:bg-black/[0.05] hover:text-[#111111]"
                  }`}
                >
                  {item.label}
                </button>
              );
            })}
          </nav>

          {/* Right Pill: Demo Token */}
          <div className="pointer-events-auto">
            {editingToken ? (
              <input
                type="password"
                value={token}
                onChange={(e) => saveToken(e.target.value)}
                onBlur={() => setEditingToken(false)}
                onKeyDown={(e) => {
                  if (e.key === "Enter") setEditingToken(false);
                }}
                autoFocus
                placeholder="Demo token"
                className="h-11 w-40 rounded-full border border-[#2563EB] bg-white/95 px-4 font-mono text-xs text-[#111111] shadow-lg focus:outline-none"
              />
            ) : (
              <button
                onClick={() => setEditingToken(true)}
                title="Configure Demo Reviewer Token"
                className={`inline-flex h-11 items-center gap-1.5 rounded-full px-4 text-xs font-medium transition-all duration-300 hover:scale-[1.02] ${pillClass}`}
              >
                <KeyRound className="h-3.5 w-3.5" />
                <span className="hidden sm:inline">Demo Token</span>
              </button>
            )}
          </div>
        </div>
      </header>

      {/* Smooth View Transition Container */}
      <motion.div
        key={view.page}
        initial={{ opacity: 0, y: 10 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.35, ease: EXPO_OUT }}
      >
        {isDarkHeroPage ? (
          <main>
            {view.page === "landing" && (
              <Landing
                onOpenWorkspace={() => navigate({ page: "dashboard" })}
                onNewInvestigation={() => navigate({ page: "new" })}
                onOpenAbout={() => navigate({ page: "about" })}
              />
            )}
            {view.page === "about" && (
              <About onOpenWorkspace={() => navigate({ page: "dashboard" })} />
            )}
          </main>
        ) : (
          <main className="min-h-screen bg-[#F4F6FA] pt-24">
            <div className="mx-auto max-w-7xl px-4 pb-16 sm:px-6">
              {view.page === "dashboard" && (
                <Dashboard
                  onNewInvestigation={() => navigate({ page: "new" })}
                  onOpenInvestigation={(id) => navigate({ page: "workspace", id })}
                />
              )}
              {view.page === "new" && (
                <NewInvestigation
                  onBack={() => navigate({ page: "dashboard" })}
                  onStarted={(id) => navigate({ page: "workspace", id })}
                />
              )}
              {view.page === "workspace" && (
                <InvestigationWorkspace
                  investigationId={view.id}
                  onBack={() => navigate({ page: "dashboard" })}
                />
              )}
            </div>
          </main>
        )}
      </motion.div>
    </div>
  );
}
