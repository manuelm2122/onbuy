import { useEffect, useState } from "react";
import { Link, useLocation } from "react-router-dom";
import { ArrowRight } from "lucide-react";
import { api } from "@/lib/api";
import { SiteNav } from "@/components/SiteNav";
import { SiteFooter } from "@/components/SiteFooter";
import { WhatsAppButton } from "@/components/WhatsAppButton";
import { ContactSection } from "@/components/ContactSection";
import { BlogCard } from "@/components/BlogCard";
import { LegalComparison } from "@/components/LegalComparison";
import { PromoBanner } from "@/components/PromoBanner";
import { Ecosystem } from "@/components/OtherServices";
import { Hero } from "@/components/home/Hero";
import { Pillars } from "@/components/home/Pillars";
import { CasesGrid } from "@/components/home/CasesGrid";
import { HowItWorks } from "@/components/home/HowItWorks";
import { CreditsSummary, Pricing } from "@/components/home/Pricing";
import { LegalFaq } from "@/components/home/LegalFaq";
import { SectionHead, WRAP } from "@/components/home/ui";

const DEFAULTS = { price_chat_usd: 15.99, chat_credits: 1200, price_extra_usd: 7.99, extra_credits: 600, trial_credits: 50 };

export default function Home() {
  const [cfg, setCfg] = useState(DEFAULTS);
  const [posts, setPosts] = useState([]);
  const { hash } = useLocation();

  useEffect(() => {
    api.get("/public/settings").then(({ data }) => setCfg((c) => ({ ...c, ...data }))).catch(() => {});
    api.get("/blog").then(({ data }) => setPosts(data.slice(0, 3))).catch(() => {});
  }, []);

  useEffect(() => {
    if (!hash) return undefined;
    const t = setTimeout(() => document.querySelector(hash)?.scrollIntoView({ behavior: "smooth" }), 150);
    return () => clearTimeout(t);
  }, [hash]);

  const priceLabel = `US$ ${Number(cfg.price_chat_usd).toFixed(2)}`;

  return (
    <div className="bg-[#020617] text-slate-100 min-h-screen overflow-x-clip" data-testid="home-page">
      <SiteNav />
      <div className="pt-16"><PromoBanner /></div>
      <main data-testid="legal-service-page">
        <Hero cfg={cfg} priceLabel={priceLabel} />
        <Pillars priceLabel={priceLabel} />
        <CasesGrid />
        <HowItWorks cfg={cfg} />
        <LegalComparison />
        <Pricing cfg={cfg} priceLabel={priceLabel} />
        <CreditsSummary guide={cfg.credit_guide} />
        <LegalFaq cfg={cfg} />

        {posts.length > 0 && (
          <section className="bg-[#020617] py-20 lg:py-28" data-testid="section-blog">
            <div className={WRAP}>
              <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-6">
                <SectionHead dark eyebrow="Blog" title="Casos y guías prácticas" />
                <Link to="/blog" className="inline-flex items-center gap-2 text-sm font-semibold text-[#0EA5E9] hover:text-white transition-colors" data-testid="home-blog-all-link">
                  Ver todos los artículos <ArrowRight size={16} />
                </Link>
              </div>
              <div className="mt-12 grid md:grid-cols-3 gap-4 sm:gap-6">
                {posts.map((p) => <BlogCard key={p.id} post={p} dark />)}
              </div>
            </div>
          </section>
        )}

        <Ecosystem />
        <ContactSection defaultService="legal" heading="Cuéntanos tu caso" />
      </main>
      <SiteFooter />
      <WhatsAppButton defaultService="legal" />
    </div>
  );
}
