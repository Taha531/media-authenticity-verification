import Image from "next/image";
import Link from "next/link";
import { BRAND, NAV, SITE } from "@/lib/content";

export default function Footer() {
  return (
    <footer className="mt-auto bg-navy-900 text-slate-300">
      <div className="container-page grid gap-10 py-12 md:grid-cols-3">
        <div className="space-y-4">
          <div className="flex items-center gap-3">
            {/* logos sit on white plates: the PES wordmark is navy and would vanish on navy */}
            <span className="rounded-lg bg-white px-3 py-2">
              <Image src={BRAND.pes.src} alt={BRAND.pes.alt} width={BRAND.pes.width} height={BRAND.pes.height} className="h-9 w-auto" />
            </span>
            <span className="rounded-lg bg-white px-3 py-2">
              <Image src={BRAND.isfcr.src} alt={BRAND.isfcr.alt} width={BRAND.isfcr.width} height={BRAND.isfcr.height} className="h-9 w-auto" />
            </span>
          </div>
          <p className="text-sm leading-relaxed">{SITE.org}</p>
        </div>
        <div>
          <h2 className="mb-3 text-sm font-extrabold uppercase tracking-wider text-white">Explore</h2>
          <ul className="grid grid-cols-2 gap-2 text-sm">
            {NAV.map((n) => (
              <li key={n.href}>
                <Link href={n.href} className="focus-ring hover:text-brand-orange">{n.label}</Link>
              </li>
            ))}
            <li>
              <Link href="/admin" className="focus-ring hover:text-brand-orange">Admin</Link>
            </li>
          </ul>
        </div>
        <div>
          <h2 className="mb-3 text-sm font-extrabold uppercase tracking-wider text-white">Visit</h2>
          <p className="text-sm leading-relaxed">{SITE.address}</p>
        </div>
      </div>
      <div className="border-t border-white/10">
        <p className="container-page py-4 text-xs text-slate-400">
          © {new Date().getFullYear()} PESU C-ISFCR. All rights reserved. Uploaded files are analysed locally and never stored.
        </p>
      </div>
    </footer>
  );
}
