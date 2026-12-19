import React from "react";
import { NavLink } from "react-router-dom";
import {
  Activity,
  BookOpen,
  FileUp,
  History,
  Home,
  Settings,
  ShieldCheck,
} from "lucide-react";

interface LayoutProps {
  children: React.ReactNode;
}

const navItems = [
  { to: "/", label: "Home", icon: Home },
  { to: "/upload", label: "Upload PDF", icon: FileUp },
  { to: "/dashboard", label: "Dashboard", icon: Activity },
  { to: "/viewer", label: "Viewer", icon: BookOpen },
  { to: "/history", label: "History", icon: History },
  { to: "/api-status", label: "API Status", icon: ShieldCheck },
  { to: "/settings", label: "Settings", icon: Settings },
];

export function Layout({ children }: LayoutProps) {
  return (
    <div className="min-h-screen flex flex-col bg-slate-50 text-slate-900">
      <a href="#main-content" className="skip-link">
        Skip to main content
      </a>

      <header className="bg-white border-b border-slate-200 sticky top-0 z-30">
        <div className="max-w-6xl mx-auto px-4 sm:px-6 py-3 flex flex-col md:flex-row md:items-center md:justify-between gap-3">
          <div className="flex items-center gap-3">
            <span
              aria-hidden="true"
              className="inline-flex h-10 w-10 items-center justify-center rounded-lg bg-blue-700 text-white font-bold text-lg"
            >
              ∑
            </span>
            <div>
              <p className="text-lg font-bold tracking-tight text-slate-900 leading-tight">
                STEMBridge
              </p>
              <p className="text-xs text-slate-600">
                Accessible Mathematics PDF-to-HTML Converter
              </p>
            </div>
          </div>

          <nav aria-label="Main navigation">
            <ul className="flex flex-wrap gap-1.5">
              {navItems.map(({ to, label, icon: Icon }) => (
                <li key={to}>
                  <NavLink
                    to={to}
                    end={to === "/"}
                    className={({ isActive }) =>
                      `inline-flex items-center gap-1.5 px-3 py-2 rounded-lg text-sm font-medium transition-colors ${
                        isActive
                          ? "bg-blue-700 text-white"
                          : "text-slate-700 hover:bg-slate-100 hover:text-slate-900"
                      }`
                    }
                  >
                    <Icon className="w-4 h-4" aria-hidden="true" />
                    <span>{label}</span>
                  </NavLink>
                </li>
              ))}
            </ul>
          </nav>
        </div>
      </header>

      <main id="main-content" className="flex-1 max-w-6xl w-full mx-auto px-4 sm:px-6 py-8">
        {children}
      </main>

      <footer className="bg-white border-t border-slate-200 mt-12">
        <div className="max-w-6xl mx-auto px-4 sm:px-6 py-6 text-sm text-slate-600 flex flex-col sm:flex-row justify-between gap-3">
          <p>
            STEMBridge — Built for blind and low-vision STEM learners. Supports MathML, MathCAT, and NVDA workflows.
          </p>
          <p>
            Privacy: API keys remain server-side; embedded PDF scripts are never executed.
          </p>
        </div>
      </footer>
    </div>
  );
}
