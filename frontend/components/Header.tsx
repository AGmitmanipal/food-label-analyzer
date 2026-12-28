"use client";

import { Leaf, History, Info, ScanLine, HelpCircle } from "lucide-react";
import { cn } from "@/lib/utils";

export type AppView = "home" | "results" | "history" | "compare" | "how" | "about";

interface HeaderProps {
  activeView: AppView;
  onNavigate: (view: AppView) => void;
  historyCount: number;
}

export function Header({ activeView, onNavigate, historyCount }: HeaderProps) {
  const navItems: { id: AppView; label: string; icon: typeof HelpCircle }[] = [
    { id: "how", label: "How it works", icon: HelpCircle },
    { id: "history", label: historyCount > 0 ? `Scan history (${historyCount})` : "Scan history", icon: History },
    { id: "about", label: "About", icon: Info },
  ];

  return (
    <header className="sticky top-0 z-40 border-b border-[#E7E5DE] bg-[#FAF8F4]/95 backdrop-blur-sm">
      <div className="mx-auto flex h-16 max-w-6xl items-center justify-between px-4 sm:px-6">
        <button
          type="button"
          onClick={() => onNavigate("home")}
          className="flex items-center gap-2.5 text-left focus:outline-none focus-visible:ring-2 focus-visible:ring-[#1B4332] rounded-lg"
        >
          <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-[#1B4332] text-white shadow-sm">
            <Leaf className="h-5 w-5" />
          </span>
          <div>
            <span className="block text-base font-semibold tracking-tight text-[#1B4332]">
              LabelLens
            </span>
            <span className="hidden text-[11px] text-[#5C665E] sm:block">
              Food label analyzer
            </span>
          </div>
        </button>

        <nav className="flex items-center gap-1 sm:gap-2" aria-label="Primary navigation">
          {navItems.map((item) => {
            const Icon = item.icon;
            const active = activeView === item.id;
            return (
              <button
                key={item.id}
                type="button"
                onClick={() => onNavigate(item.id)}
                className={cn(
                  "hidden items-center gap-1.5 rounded-lg px-3 py-2 text-sm font-medium transition-colors md:inline-flex",
                  active
                    ? "bg-[#E9F2EC] text-[#1B4332]"
                    : "text-[#4B554E] hover:bg-[#EFECE4] hover:text-[#1B4332]",
                )}
              >
                <Icon className="h-4 w-4" />
                {item.label}
              </button>
            );
          })}

          <button
            type="button"
            onClick={() => onNavigate("history")}
            aria-label="Scan history"
            className="inline-flex h-9 w-9 items-center justify-center rounded-lg text-[#4B554E] hover:bg-[#EFECE4] md:hidden"
          >
            <History className="h-4 w-4" />
          </button>

          <button
            type="button"
            onClick={() => onNavigate("home")}
            className="inline-flex items-center gap-1.5 rounded-xl bg-[#1B4332] px-3.5 py-2 text-sm font-medium text-white shadow-sm transition-colors hover:bg-[#143326]"
          >
            <ScanLine className="h-4 w-4" />
            <span>Scan a label</span>
          </button>
        </nav>
      </div>
    </header>
  );
}
