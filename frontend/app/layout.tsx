import type { Metadata } from "next";
import Link from "next/link";
import "./globals.css";

export const metadata: Metadata = {
  title: "Bike Fit Analyzer",
  description: "Review your cycling position using a side-view trainer video."
};

const navItems = [
  { href: "/", label: "Home" },
  { href: "/new", label: "New analysis" },
  { href: "/compare", label: "Compare" }
];

export default function RootLayout({
  children
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body className="font-sans antialiased">
        <div className="mx-auto flex min-h-screen w-full max-w-5xl flex-col px-5 py-6">
          <header className="flex flex-col gap-4 border-b border-ink/15 pb-5 sm:flex-row sm:items-center sm:justify-between">
            <Link href="/" className="text-xl font-semibold tracking-tight">
              Bike Fit Analyzer
            </Link>
            <nav aria-label="Main navigation" className="flex flex-wrap gap-2 text-sm">
              {navItems.map((item) => (
                <Link
                  key={item.href}
                  href={item.href}
                  className="rounded-full border border-ink/15 px-3 py-1.5 transition hover:border-ink/40"
                >
                  {item.label}
                </Link>
              ))}
            </nav>
          </header>
          <main className="flex-1 py-10">{children}</main>
          <footer className="flex flex-col gap-3 border-t border-ink/15 py-5 text-sm text-ink/70 sm:flex-row sm:items-center sm:justify-between">
            <span>
              Basic side-view measurements only. Not a professional bike fit or medical diagnosis.
            </span>
            <div className="flex flex-wrap gap-3">
              <Link href="/terms" className="font-semibold text-ink transition hover:text-clay">
                Terms
              </Link>
              <Link href="/privacy" className="font-semibold text-ink transition hover:text-clay">
                Privacy Policy
              </Link>
            </div>
          </footer>
        </div>
      </body>
    </html>
  );
}
