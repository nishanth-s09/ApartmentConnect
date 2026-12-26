import { lazy, Suspense, useState, type FormEvent } from "react";
import { Link } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { motion } from "framer-motion";
import {
  ArrowRight,
  ChevronDown,
  Menu,
  ShieldCheck,
  Sparkles,
  Users,
  X,
  Building2,
} from "lucide-react";
import { apiRequest, ApiError } from "../../api/client";
import type { PublicCampusDTO } from "../../api/types";
import { BrandMark } from "../../components/ui/BrandMark";
import { Button, DemoDataBadge, InputField } from "../../components/ui";
import { ArchitecturalCampusSvg } from "../../components/feedback/ArchitecturalCampusSvg";
import { useReducedMotion } from "../../hooks/useEnvironment";

const PublicCampusScene = lazy(() => import("../../three/home/PublicCampusScene"));

const FEATURE_GROUPS = [
  {
    name: "Living",
    description: "Everyday essentials for residents and households.",
    features: [
      { id: 1, title: "Registration & Login", detail: "Self-register, Management approval, profile, flat link, and secure recovery." },
      { id: 2, title: "Notice Board", detail: "Categories, priority tags, pinning, expiry, and read status tracking." },
      { id: 10, title: "Payments", detail: "Monthly dues generation, Razorpay test mode, verified status, and PDF receipts." },
      { id: 11, title: "Domestic Help", detail: "Registered workers, linked flats, and gate entry/exit logs." },
    ],
  },
  {
    name: "Care and Services",
    description: "Keep maintenance, vendors, and utilities responsive.",
    features: [
      { id: 3, title: "Complaints", detail: "Photo-backed tickets, staff assignment, workflow statuses, and full history." },
      { id: 4, title: "Escalation", detail: "Configurable priority time limits with automated overdue Management alerts." },
      { id: 12, title: "Service Directory", detail: "Verified local providers with category, contact, and availability." },
      { id: 13, title: "Service Booking", detail: "Request, confirm, complete, cancel, and rate community services." },
      { id: 15, title: "Water Alerts", detail: "Manual tank readings, thresholds, alerts, and clearly labelled simulator feeds." },
    ],
  },
  {
    name: "Access and Security",
    description: "Structured gate operations without compromising privacy.",
    features: [
      { id: 6, title: "Parcels", detail: "Security arrival logs, resident notifications, and one-time code collection." },
      { id: 16, title: "Parking", detail: "Resident slots, visitor slots, and constraint-enforced allocation." },
    ],
  },
  {
    name: "Community",
    description: "Shared spaces, mutual help, and transparent decisions.",
    features: [
      { id: 5, title: "Facility Booking", detail: "Slots, capacities, approvals, and DB-locked booking preventing overbooking." },
      { id: 7, title: "Marketplace", detail: "Searchable neighbour listings with photos, sold status, and moderation." },
      { id: 8, title: "Community Help", detail: "Post requests, volunteer to assist, update status, and report issues." },
      { id: 9, title: "Events", detail: "Create gatherings, manage capacities, register, and view attendees." },
      { id: 14, title: "Voting", detail: "One vote per flat with secret ballots and results published after closing." },
    ],
  },
  {
    name: "Transparency",
    description: "Clear community finances built on immutable records.",
    features: [
      { id: 17, title: "Financial Transparency", detail: "Collections, expenses, salaries (totals only for residents), charts, and exports." },
    ],
  },
];

const FAQS = [
  {
    q: "How do residents join ApartmentConnect?",
    a: "Residents register from the public portal and stay in pending status until Management verifies their details, links them to their flat, and approves the account.",
  },
  {
    q: "Can Security staff view finances or resident account settings?",
    a: "No. Role permissions are enforced on every backend API endpoint. Security sees gate operations only — never invoices, payments, salaries, or resident administration.",
  },
  {
    q: "How are votes kept private?",
    a: "Flat participation is recorded separately from anonymous ballot selections, enforcing strictly one vote per flat while keeping individual choices hidden from all dashboards and reports.",
  },
  {
    q: "How are maintenance payments handled?",
    a: "Money is stored as exact integer paise with an immutable ledger. Payments integrate with Razorpay test mode and generate verified PDF receipts; corrections use documented adjustment entries.",
  },
  {
    q: "Are CCTV streams part of ApartmentConnect?",
    a: "No. CCTV integration is intentionally out of scope to keep the platform calm, focused, and privacy-respecting.",
  },
];

export default function HomePage() {
  const reducedMotion = useReducedMotion();
  const [menuOpen, setMenuOpen] = useState(false);
  const [openFaq, setOpenFaq] = useState<number | null>(0);
  const [contactState, setContactState] = useState<{
    name: string;
    email: string;
    subject: string;
    message: string;
  }>({ name: "", email: "", subject: "", message: "" });
  const [contactSubmitting, setContactSubmitting] = useState(false);
  const [contactMessage, setContactMessage] = useState<{ tone: "ok" | "err"; text: string } | null>(null);

  const { data: campus } = useQuery({
    queryKey: ["public-campus"],
    queryFn: () => apiRequest<PublicCampusDTO>("/api/v1/public/campus"),
    staleTime: 60_000,
    retry: 1,
  });

  const handleContactSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setContactMessage(null);
    setContactSubmitting(true);
    try {
      const res = await apiRequest<{ message: string }>("/api/v1/public/contact", {
        method: "POST",
        json: contactState,
      });
      setContactMessage({ tone: "ok", text: res.message });
      setContactState({ name: "", email: "", subject: "", message: "" });
    } catch (err) {
      setContactMessage({
        tone: "err",
        text: err instanceof ApiError ? err.message : "Could not send inquiry. Please try again.",
      });
    } finally {
      setContactSubmitting(false);
    }
  };

  const navLinks = [
    ["About", "#about"],
    ["Features", "#features"],
    ["How It Works", "#how-it-works"],
    ["Roles", "#roles"],
    ["FAQ", "#faq"],
    ["Contact", "#contact"],
  ];

  return (
    <div className="min-h-screen bg-warm-ivory text-charcoal">
      {/* Glass Sticky Navbar */}
      <header className="sticky top-0 z-40 glass-navbar">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between">
          <Link to="/" aria-label="ApartmentConnect home">
            <BrandMark />
          </Link>
          <nav className="hidden lg:flex items-center gap-6 text-sm font-medium text-charcoal" aria-label="Primary">
            {navLinks.map(([label, href]) => (
              <a key={href} href={href} className="hover:text-deep-teal transition-colors">
                {label}
              </a>
            ))}
          </nav>
          <div className="flex items-center gap-2.5">
            <Link to="/register" className="hidden sm:inline-flex">
              <Button variant="secondary" size="sm">Register</Button>
            </Link>
            <Link to="/login">
              <Button size="sm">Login</Button>
            </Link>
            <button
              type="button"
              className="lg:hidden p-2 rounded-control hover:bg-soft-grey text-deep-teal"
              onClick={() => setMenuOpen((o) => !o)}
              aria-label="Toggle navigation menu"
              aria-expanded={menuOpen}
            >
              {menuOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
            </button>
          </div>
        </div>
        {menuOpen && (
          <div className="lg:hidden border-t border-soft-grey bg-warm-ivory px-4 py-3 space-y-2">
            {navLinks.map(([label, href]) => (
              <a
                key={href}
                href={href}
                onClick={() => setMenuOpen(false)}
                className="block py-2 text-base font-medium text-deep-teal"
              >
                {label}
              </a>
            ))}
            <Link to="/register" onClick={() => setMenuOpen(false)} className="block py-2 text-base text-muted">
              Resident Registration
            </Link>
          </div>
        )}
      </header>

      {/* 3D Architectural Hero */}
      <section className="relative max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 pt-6 pb-16 lg:pt-10 lg:pb-24">
        <div className="relative rounded-card overflow-hidden border border-soft-grey shadow-soft bg-[#EEF2EE] h-[520px] sm:h-[560px] lg:h-[600px]">
          {/* Interactive 3D Campus (lazy-loaded so hero text renders instantly) */}
          <Suspense fallback={<ArchitecturalCampusSvg className="w-full h-full object-cover" />}>
            <PublicCampusScene campus={campus} />
          </Suspense>

          {/* Frosted glass hero overlay card — readable & interactive before 3D finishes */}
          <motion.div
            initial={reducedMotion ? false : { opacity: 0, y: 12 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.4 }}
            className="absolute top-4 left-4 right-4 sm:top-8 sm:left-8 sm:right-auto sm:max-w-lg glass-3d-card rounded-card p-6 sm:p-8 space-y-4 pointer-events-auto"
          >
            <div className="flex flex-wrap items-center gap-2">
              <span className="inline-flex items-center gap-1.5 text-sm font-medium text-deep-teal">
                <Sparkles className="h-4 w-4 text-ai-ink" aria-hidden="true" />
                {campus?.apartment_name || "Green Meadows Residency"}
              </span>
              {campus?.is_demo && <DemoDataBadge />}
            </div>
            <h1 className="font-display font-bold text-[32px] sm:text-[42px] lg:text-hero text-deep-teal tracking-tight">
              Your Apartment. One Smart Connection.
            </h1>
            <p className="text-base text-charcoal leading-relaxed">
              Everything your apartment community needs, connected in one place. Experience easier living, smarter management and a better-connected community.
            </p>
            <div className="flex flex-wrap items-center gap-3 pt-1">
              <a href="#features">
                <Button>
                  Explore Features
                  <ArrowRight className="h-4 w-4" aria-hidden="true" />
                </Button>
              </a>
              <Link to="/login">
                <Button variant="secondary">Login</Button>
              </Link>
            </div>
            {campus && (
              <p className="text-sm text-muted tabular-nums pt-1">
                {campus.total_blocks} blocks · {campus.total_flats} flats · {campus.parking_capacity} parking slots
              </p>
            )}
          </motion.div>
        </div>
      </section>

      {/* About */}
      <section id="about" className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-16 border-t border-soft-grey">
        <div className="grid lg:grid-cols-12 gap-8 items-start">
          <div className="lg:col-span-5">
            <h2 className="font-display font-bold text-2xl text-deep-teal">Calm infrastructure for modern residential life</h2>
          </div>
          <div className="lg:col-span-7 space-y-4 text-base text-charcoal">
            <p>
              ApartmentConnect replaces scattered chat groups, paper registers, and disconnected spreadsheets with one structured, database-backed workspace built around strict role permissions and real audit trails.
            </p>
            <p className="text-muted">
              Every resident count, occupancy percentage, parking slot, and financial balance is computed live from verified records — keeping Management, Residents, and Security aligned without compromising privacy.
            </p>
          </div>
        </div>
      </section>

      {/* 17 Features Grouped */}
      <section id="features" className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-16 border-t border-soft-grey space-y-10">
        <div className="max-w-2xl space-y-2">
          <h2 className="font-display font-bold text-2xl text-deep-teal">All 17 modules, organized for daily clarity</h2>
          <p className="text-base text-muted">
            Delivered in structured phases starting with core authentication, resident approval, notices, complaints, facilities, and maintenance billing.
          </p>
        </div>
        <div className="space-y-8">
          {FEATURE_GROUPS.map((group) => (
            <div key={group.name} className="space-y-4">
              <div className="flex flex-col sm:flex-row sm:items-baseline sm:justify-between gap-1">
                <h3 className="font-display font-semibold text-xl text-deep-teal">{group.name}</h3>
                <p className="text-sm text-muted">{group.description}</p>
              </div>
              <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4">
                {group.features.map((feat) => (
                  <div key={feat.id} className="card-surface p-5 space-y-2">
                    <span className="inline-flex items-center justify-center h-7 px-2.5 rounded-full bg-soft-grey text-deep-teal text-sm font-medium tabular-nums">
                      Module {feat.id}
                    </span>
                    <h4 className="font-display font-semibold text-lg text-deep-teal">{feat.title}</h4>
                    <p className="text-sm text-muted">{feat.detail}</p>
                  </div>
                ))}
              </div>
            </div>
          ))}
        </div>
      </section>

      {/* How It Works */}
      <section id="how-it-works" className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-16 border-t border-soft-grey space-y-8">
        <h2 className="font-display font-bold text-2xl text-deep-teal">How it works</h2>
        <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4">
          {[
            ["01", "Self-register", "Residents submit their details online and wait securely in pending status."],
            ["02", "Verify & link", "Management approves the account and links residents to their flat and billing contact."],
            ["03", "Operate daily", "Each role sees only its own tools — notices, maintenance, gate logs, and bookings."],
            ["04", "Audit transparently", "Immutable ledgers, status histories, and audit logs preserve community trust."],
          ].map(([num, title, desc]) => (
            <div key={num} className="card-surface p-6 space-y-2">
              <span className="text-sm font-semibold text-deep-teal tabular-nums">{num}</span>
              <h3 className="font-display font-semibold text-lg text-deep-teal">{title}</h3>
              <p className="text-sm text-muted">{desc}</p>
            </div>
          ))}
        </div>
      </section>

      {/* Three Roles & Benefits */}
      <section id="roles" className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-16 border-t border-soft-grey space-y-10">
        <h2 className="font-display font-bold text-2xl text-deep-teal">Built for all three roles</h2>
        <div className="grid md:grid-cols-3 gap-6">
          <div className="card-surface p-6 space-y-3">
            <Building2 className="h-6 w-6 text-deep-teal" aria-hidden="true" />
            <h3 className="font-display font-semibold text-xl text-deep-teal">Management</h3>
            <p className="text-sm text-muted">
              Full visibility over flats, residents, staff administration, approvals, complaints, immutable finances, audit logs, and community settings.
            </p>
          </div>
          <div className="card-surface p-6 space-y-3">
            <Users className="h-6 w-6 text-deep-teal" aria-hidden="true" />
            <h3 className="font-display font-semibold text-xl text-deep-teal">Residents</h3>
            <p className="text-sm text-muted">
              A quiet, focused home for flat details, notices, complaints, maintenance receipts, facility bookings, parcels, services, and anonymous voting.
            </p>
          </div>
          <div className="card-surface p-6 space-y-3">
            <ShieldCheck className="h-6 w-6 text-deep-teal" aria-hidden="true" />
            <h3 className="font-display font-semibold text-xl text-deep-teal">Security</h3>
            <p className="text-sm text-muted">
              Large touch-target gatehouse tools for visitors, parcels, domestic help, attendance, and incidents — strictly isolated from financial data.
            </p>
          </div>
        </div>
        <div className="card-surface p-6 sm:p-8 grid sm:grid-cols-3 gap-6 bg-sage/20 border-sage/40">
          <div>
            <h4 className="font-display font-semibold text-lg text-deep-teal">Zero guesswork</h4>
            <p className="text-sm text-muted mt-1">All occupancy, resident, and financial totals come directly from PostgreSQL records.</p>
          </div>
          <div>
            <h4 className="font-display font-semibold text-lg text-deep-teal">Security by default</h4>
            <p className="text-sm text-muted mt-1">Argon2id passwords, HttpOnly server-side sessions, CSRF protection, and login alerts.</p>
          </div>
          <div>
            <h4 className="font-display font-semibold text-lg text-deep-teal">Mobile-first calm</h4>
            <p className="text-sm text-muted mt-1">Responsive across phone, tablet, and desktop with reduced-motion 3D support.</p>
          </div>
        </div>
      </section>

      {/* Login Portals */}
      <section className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-12 border-t border-soft-grey">
        <div className="card-surface p-8 flex flex-col md:flex-row md:items-center md:justify-between gap-6">
          <div className="space-y-1.5 max-w-xl">
            <h2 className="font-display font-bold text-2xl text-deep-teal">One secure portal for every role</h2>
            <p className="text-base text-muted">
              Sign in from a single login page — the server verifies your account and redirects you directly to the Management, Resident, or Security workspace.
            </p>
          </div>
          <div className="flex flex-wrap gap-3">
            <Link to="/login"><Button>Open Login Portal</Button></Link>
            <Link to="/register"><Button variant="secondary">Resident Self-Register</Button></Link>
          </div>
        </div>
      </section>

      {/* FAQ */}
      <section id="faq" className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-16 border-t border-soft-grey space-y-6">
        <h2 className="font-display font-bold text-2xl text-deep-teal">Frequently asked questions</h2>
        <div className="space-y-3 max-w-3xl">
          {FAQS.map((item, idx) => {
            const expanded = openFaq === idx;
            return (
              <div key={item.q} className="card-surface overflow-hidden">
                <button
                  type="button"
                  onClick={() => setOpenFaq(expanded ? null : idx)}
                  aria-expanded={expanded}
                  className="w-full px-6 py-4 text-left flex items-center justify-between gap-4 font-display font-semibold text-base text-deep-teal hover:bg-soft-grey/40"
                >
                  <span>{item.q}</span>
                  <ChevronDown
                    className={`h-5 w-5 shrink-0 transition-transform ${expanded ? "rotate-180" : ""}`}
                    aria-hidden="true"
                  />
                </button>
                {expanded && <div className="px-6 pb-4 text-sm text-muted leading-relaxed">{item.a}</div>}
              </div>
            );
          })}
        </div>
      </section>

      {/* Contact */}
      <section id="contact" className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-16 border-t border-soft-grey">
        <div className="grid lg:grid-cols-12 gap-8">
          <div className="lg:col-span-5 space-y-3">
            <h2 className="font-display font-bold text-2xl text-deep-teal">Contact management</h2>
            <p className="text-base text-muted">
              Have a question about onboarding, flat access, or community schedules? Send an inquiry directly to the Management inbox.
            </p>
            <p className="text-sm text-muted">
              Demo community inquiries stay inside your local PostgreSQL database.
            </p>
          </div>
          <form onSubmit={handleContactSubmit} className="lg:col-span-7 card-surface p-6 space-y-4">
            <div className="grid sm:grid-cols-2 gap-4">
              <InputField
                label="Full name"
                required
                value={contactState.name}
                onChange={(e) => setContactState({ ...contactState, name: e.target.value })}
              />
              <InputField
                label="Email address"
                type="email"
                required
                value={contactState.email}
                onChange={(e) => setContactState({ ...contactState, email: e.target.value })}
              />
            </div>
            <InputField
              label="Subject"
              required
              value={contactState.subject}
              onChange={(e) => setContactState({ ...contactState, subject: e.target.value })}
            />
            <div className="space-y-1.5">
              <label htmlFor="contact-message" className="block text-sm font-medium text-deep-teal">
                Message
              </label>
              <textarea
                id="contact-message"
                required
                minLength={10}
                rows={4}
                value={contactState.message}
                onChange={(e) => setContactState({ ...contactState, message: e.target.value })}
                className="w-full px-3.5 py-2.5 text-base bg-white border border-soft-grey rounded-control text-charcoal focus:outline-none focus:ring-2 focus:ring-deep-teal/30 focus:border-deep-teal"
              />
            </div>
            {contactMessage && (
              <p
                role={contactMessage.tone === "err" ? "alert" : "status"}
                className={`text-sm font-medium ${
                  contactMessage.tone === "ok" ? "text-status-success-fg" : "text-status-danger-fg"
                }`}
              >
                {contactMessage.text}
              </p>
            )}
            <Button type="submit" loading={contactSubmitting}>Send inquiry</Button>
          </form>
        </div>
      </section>

      {/* Footer */}
      <footer className="border-t border-soft-grey bg-white/70">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
          <div className="space-y-1">
            <BrandMark />
            <p className="text-sm text-muted">
              Phase 1A foundation · Seeded community info marked &ldquo;Demo data&rdquo; is fictional.
            </p>
          </div>
          <div className="flex flex-wrap gap-5 text-sm text-muted">
            <a href="#features" className="hover:text-deep-teal">Features</a>
            <a href="#faq" className="hover:text-deep-teal">FAQ</a>
            <Link to="/login" className="hover:text-deep-teal">Login</Link>
            <Link to="/register" className="hover:text-deep-teal">Register</Link>
          </div>
        </div>
      </footer>
    </div>
  );
}
