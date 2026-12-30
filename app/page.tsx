
"use client";

import { useEffect, useRef, Suspense } from "react";
import dynamic from "next/dynamic";
import { gsap } from "gsap";
import { ScrollTrigger } from "gsap/ScrollTrigger";
import {
  ArrowUpRight,
  MoveDown,
  Zap,
  Layers3,
  Ruler,
  CarFront,
  Menu,
} from "lucide-react";

const ExperienceScene = dynamic(
  () => import("./components/3d/ExperienceScene"),
  { ssr: false }
);

export default function Home() {
  const pageRef = useRef<HTMLElement>(null);

  useEffect(() => {
    gsap.registerPlugin(ScrollTrigger);

    const ctx = gsap.context(() => {
      gsap.from(".hero-label, .hero-title, .hero-description, .hero-button", {
        opacity: 0,
        y: 35,
        duration: 1,
        stagger: 0.15,
        ease: "power3.out",
      });

      gsap.from(".chapter-content", {
        opacity: 0,
        y: 60,
        duration: 1,
        stagger: 0.15,
        scrollTrigger: {
          trigger: ".story-track",
          start: "top top",
          end: "bottom bottom",
          toggleActions: "play none none reverse",
        },
      });

      gsap.from(".spec-row", {
        opacity: 0,
        x: 35,
        stagger: 0.12,
        duration: 0.8,
        scrollTrigger: {
          trigger: ".specifications",
          start: "top 80%",
        },
      });

      gsap.from(".final-title", {
        opacity: 0,
        y: 80,
        duration: 1.2,
        scrollTrigger: {
          trigger: ".final-section",
          start: "top 70%",
        },
      });
    }, pageRef);

    return () => ctx.revert();
  }, []);

  return (
    <main ref={pageRef}>

      {/* FIXED GLOBAL 3D EXPERIENCE */}

      <Suspense fallback={<div className="scene-loader">AETHER / LOADING</div>}>
        <ExperienceScene />
      </Suspense>

      {/* NAVIGATION */}

      <nav className="navbar">
        <a href="#home" className="brand">
          AETHER<span>.</span>
        </a>

        <div className="nav-links">
          <a href="#home">VISION</a>
          <a href="#design">DESIGN</a>
          <a href="#specifications">SPECIFICATIONS</a>
        </div>

        <a href="#final" className="nav-cta">
          DISCOVER AETHER
          <ArrowUpRight size={15} />
        </a>

        <a href="#chapters" className="mobile-menu" aria-label="Explore">
          <Menu />
        </a>
      </nav>

      {/* HERO */}

      <section className="hero story-panel" id="home">
        <div className="hero-content">
          <div className="hero-label">
            <span className="live-dot" />
            A NEW FORM OF AUTOMOTIVE ART
          </div>

          <h1 className="hero-title">
            <span>LOW.</span>
            <span className="title-outline">WIDE.</span>
            <span>UNTAMED.</span>
          </h1>

          <p className="hero-description">
            A sculpted mid-engine silhouette.
            Carbon precision. A stance built to
            command every angle.
          </p>

          <a href="#chapters" className="hero-button">
            EXPLORE THE MACHINE
            <ArrowUpRight size={18} />
          </a>
        </div>

        <div className="hero-car-label">
          AETHER / WEDGE 001
        </div>

        <div className="hero-bottom">
          <span>01 — THE MACHINE</span>
          <span className="scroll-indicator">
            SCROLL TO EXPLORE
            <MoveDown size={15} />
          </span>
          <span>DESIGNED TO BE DIFFERENT</span>
        </div>
      </section>

      {/* FULL PAGE 3D STORY */}

      <div className="story-track" id="chapters">

        {/* CHAPTER 01 */}

        <section className="story-panel story-front">
          <div className="chapter-content">
            <span className="eyebrow">
              01 / THE FRONT
            </span>

            <h2>
              FIRST
              <br />
              <span>IMPRESSIONS.</span>
            </h2>

            <p>
              A low front profile. Sculpted surfaces.
              A distinctive expression from every angle.
            </p>

            <span className="chapter-number">
              01 — 04
            </span>
          </div>
        </section>

        {/* CHAPTER 02 */}

        <section className="story-panel story-side" id="design">
          <div className="chapter-content">
            <span className="eyebrow">
              02 / THE PROFILE
            </span>

            <h2>
              SCULPTED
              <br />
              <span>TO MOVE.</span>
            </h2>

            <p>
              A dramatic wedge silhouette.
              Deep side intakes and a carefully
              balanced mid-engine proportion.
            </p>

            <span className="chapter-number">
              02 — 04
            </span>
          </div>
        </section>

        {/* CHAPTER 03 */}

        <section className="story-panel story-rear">
          <div className="chapter-content">
            <span className="eyebrow">
              03 / THE REAR
            </span>

            <h2>
              BUILT
              <br />
              <span>TO STAND OUT.</span>
            </h2>

            <p>
              A carbon-fibre rear wing.
              Distinctive rear detailing and
              a bold finishing profile.
            </p>

            <span className="chapter-number">
              03 — 04
            </span>
          </div>
        </section>

        {/* CHAPTER 04 */}

        <section className="story-panel story-finale">
          <div className="chapter-content">
            <span className="eyebrow">
              04 / THE COMPLETE FORM
            </span>

            <h2>
              EVERY
              <br />
              <span>ANGLE MATTERS.</span>
            </h2>

            <p>
              Explore WEDGE 001 as one complete
              automotive design experience.
            </p>

            <a href="#specifications" className="text-link">
              DISCOVER THE DETAILS
              <ArrowUpRight size={17} />
            </a>

            <span className="chapter-number">
              04 — 04
            </span>
          </div>
        </section>

      </div>

      {/* DESIGN DETAILS */}

      <section className="features">
        <div className="section-heading">
          <span className="eyebrow">
            02 / DESIGN LANGUAGE
          </span>

          <h2>
            FORM FOLLOWS
            <br />
            <span>FEELING.</span>
          </h2>
        </div>

        <div className="feature-grid">

          <div className="feature-card">
            <CarFront size={23} />
            <h3>MID-ENGINE</h3>
            <p>LOW TWO-SEATER DESIGN</p>
          </div>

          <div className="feature-card">
            <Layers3 size={23} />
            <h3>CARBON</h3>
            <p>ROOF AND REAR WING DETAILS</p>
          </div>

          <div className="feature-card">
            <Zap size={23} />
            <h3>GOLD MESH</h3>
            <p>ALLOY WHEELS / RED CALIPERS</p>
          </div>

        </div>
      </section>

      {/* SPECIFICATIONS */}

      <section className="specifications" id="specifications">

        <div className="spec-intro">
          <span className="eyebrow">
            03 / TECHNICAL PROFILE
          </span>

          <h2>
            BUILT AROUND
            <br />
            <span>PROPORTION.</span>
          </h2>

          <p>
            Detailed geometry and materials
            define the WEDGE 001 digital model.
          </p>
        </div>

        <div className="spec-list">

          <div className="spec-row">
            <span>01 / LENGTH</span>
            <strong>4.46 <small>M</small></strong>
          </div>

          <div className="spec-row">
            <span>02 / WIDTH</span>
            <strong>2.15 <small>M</small></strong>
          </div>

          <div className="spec-row">
            <span>03 / HEIGHT</span>
            <strong>1.16 <small>M</small></strong>
          </div>

          <div className="spec-row">
            <span>04 / TRIANGLES</span>
            <strong>130,450</strong>
          </div>

          <div className="spec-row">
            <span>05 / MATERIALS</span>
            <strong>59</strong>
          </div>

          <div className="spec-row">
            <span>06 / TEXTURES</span>
            <strong>19</strong>
          </div>

        </div>

        <div className="spec-footnote">
          <Ruler size={15} />
          WIDTH × DEPTH × HEIGHT
        </div>

        <p className="concept-note">
          These figures describe the digital 3D asset,
          not verified production vehicle specifications.
        </p>
      </section>

      {/* FINAL */}

      <section className="final-section contact" id="final">
        <span className="eyebrow">
          AETHER / WEDGE 001
        </span>

        <h2 className="final-title">
          BEYOND
          <br />
          <span>ORDINARY.</span>
        </h2>

        <a href="#home" className="contact-button">
          EXPERIENCE AGAIN
          <ArrowUpRight size={18} />
        </a>

        <div className="footer">
          <a href="#home" className="brand">
            AETHER<span>.</span>
          </a>

          <p>CONCEPT EXPERIENCE / 2026</p>

          <p>ENGINEERED BEYOND LIMITS.</p>
        </div>

        <div className="model-credit">
          3D MODEL: WEDGE SUPERCAR BY VINISH.DEV.
          CC BY 4.0.
          <br />
          <a
            href="https://vinish.dev/free-3d-models/supercars"
            target="_blank"
            rel="noreferrer"
          >
            ORIGINAL MODEL & ATTRIBUTION
          </a>
        </div>
      </section>

    </main>
  );
}
