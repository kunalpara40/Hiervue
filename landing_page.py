"""Modular SaaS landing page for AI Interviewer (Streamlit)."""

from __future__ import annotations

from collections.abc import Callable

import streamlit as st

_LANDING_CSS = """
<style>
  /* Hide Streamlit chrome on the landing page for a clean SaaS layout */
  [data-testid="stSidebar"],
  [data-testid="collapsedControl"],
  #MainMenu,
  header[data-testid="stHeader"],
  footer {
    display: none !important;
  }

  [data-testid="stAppViewContainer"],
  .stApp {
    background: #FFFFFF !important;
  }

  .block-container {
    padding-top: 0 !important;
    padding-bottom: 0 !important;
    padding-left: 0 !important;
    padding-right: 0 !important;
    max-width: 100% !important;
  }

  html {
    scroll-behavior: smooth;
  }

  :root {
    --lp-primary: #2563EB;
    --lp-primary-dark: #1D4ED8;
    --lp-navy: #0F172A;
    --lp-light-blue: #EFF6FF;
    --lp-white: #FFFFFF;
    --lp-muted: #64748B;
    --lp-accent: #3B82F6;
    --lp-border: #E2E8F0;
    --lp-bg-soft: #F8FAFC;
  }

  .lp-root {
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Inter, sans-serif;
    color: var(--lp-navy);
    background: var(--lp-white);
    line-height: 1.6;
  }

  .lp-container {
    max-width: 1180px;
    margin: 0 auto;
    padding: 0 24px;
  }

  /* Section A: Sticky Navigation Header */
  .lp-nav {
    position: sticky;
    top: 0;
    z-index: 999;
    background: rgba(255, 255, 255, 0.96);
    border-bottom: 1px solid var(--lp-border);
    backdrop-filter: blur(8px);
  }

  .lp-nav-inner {
    display: flex;
    align-items: center;
    justify-content: space-between;
    height: 70px;
    gap: 16px;
  }

  .lp-brand {
    display: inline-flex;
    align-items: center;
    gap: 10px;
    text-decoration: none;
    color: var(--lp-navy);
    font-weight: 700;
    font-size: 1.125rem;
    letter-spacing: -0.02em;
  }

  .lp-brand-mark {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 36px;
    height: 36px;
    border-radius: 10px;
    background: var(--lp-primary);
    color: var(--lp-white);
    font-weight: 800;
    font-size: 0.95rem;
    box-shadow: 0 4px 12px rgba(37, 99, 235, 0.25);
  }

  .lp-nav-links {
    display: flex;
    align-items: center;
    gap: 28px;
  }

  .lp-nav-links a {
    text-decoration: none;
    color: var(--lp-muted);
    font-size: 0.94rem;
    font-weight: 500;
    transition: color 0.15s ease;
  }

  .lp-nav-links a:hover {
    color: var(--lp-primary);
  }

  .lp-nav-actions {
    display: inline-flex;
    align-items: center;
    gap: 10px;
  }

  .lp-btn-ghost {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    color: var(--lp-navy) !important;
    text-decoration: none !important;
    font-weight: 600;
    font-size: 0.92rem;
    padding: 9px 14px;
    border-radius: 10px;
    transition: background 0.15s ease, color 0.15s ease;
  }

  .lp-btn-ghost:hover {
    background: var(--lp-light-blue);
    color: var(--lp-primary) !important;
  }

  .lp-btn-primary {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    gap: 8px;
    background: var(--lp-primary);
    color: var(--lp-white) !important;
    text-decoration: none !important;
    font-weight: 600;
    font-size: 0.94rem;
    padding: 10px 20px;
    border-radius: 10px;
    border: 1px solid var(--lp-primary);
    box-shadow: 0 4px 14px rgba(37, 99, 235, 0.24);
    transition: background 0.15s ease, transform 0.15s ease, box-shadow 0.15s ease;
    cursor: pointer;
  }

  .lp-btn-primary:hover {
    background: var(--lp-primary-dark);
    transform: translateY(-1px);
    box-shadow: 0 6px 18px rgba(37, 99, 235, 0.3);
  }

  .lp-btn-secondary {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    gap: 8px;
    background: var(--lp-white);
    color: var(--lp-navy) !important;
    text-decoration: none !important;
    font-weight: 600;
    font-size: 0.94rem;
    padding: 10px 20px;
    border-radius: 10px;
    border: 1px solid var(--lp-border);
    transition: border-color 0.15s ease, background 0.15s ease;
    cursor: pointer;
  }

  .lp-btn-secondary:hover {
    border-color: var(--lp-accent);
    background: var(--lp-light-blue);
  }

  /* Section B: Hero */
  .lp-hero {
    background: linear-gradient(180deg, #EFF6FF 0%, #FFFFFF 100%);
    padding: 68px 0 76px;
    border-bottom: 1px solid var(--lp-border);
  }

  .lp-hero-grid {
    display: grid;
    grid-template-columns: 1.05fr 0.95fr;
    gap: 48px;
    align-items: center;
  }

  .lp-badge {
    display: inline-flex;
    align-items: center;
    gap: 8px;
    background: var(--lp-light-blue);
    color: var(--lp-primary);
    border: 1px solid #BFDBFE;
    padding: 6px 14px;
    border-radius: 999px;
    font-size: 0.82rem;
    font-weight: 600;
    margin-bottom: 18px;
  }

  .lp-hero h1 {
    font-size: 2.95rem;
    line-height: 1.12;
    letter-spacing: -0.03em;
    color: var(--lp-navy);
    margin: 0 0 18px;
    font-weight: 800;
  }

  .lp-hero-sub {
    font-size: 1.1rem;
    color: var(--lp-muted);
    margin: 0 0 28px;
    max-width: 540px;
  }

  .lp-hero-ctas {
    display: flex;
    flex-wrap: wrap;
    gap: 14px;
    margin-bottom: 26px;
  }

  .lp-btn-lg {
    padding: 13px 24px;
    font-size: 1rem;
  }

  .lp-trust-row {
    display: flex;
    flex-wrap: wrap;
    gap: 18px;
    font-size: 0.86rem;
    color: var(--lp-muted);
    font-weight: 500;
  }

  .lp-trust-item {
    display: inline-flex;
    align-items: center;
    gap: 6px;
  }

  .lp-check {
    color: var(--lp-primary);
    font-weight: 700;
  }

  /* Product Preview Mockup */
  .lp-mockup {
    background: var(--lp-white);
    border: 1px solid var(--lp-border);
    border-radius: 16px;
    box-shadow: 0 20px 50px rgba(15, 23, 42, 0.10);
    overflow: hidden;
  }

  .lp-mockup-bar {
    background: var(--lp-navy);
    color: #CBD5E1;
    padding: 10px 16px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    font-size: 0.78rem;
  }

  .lp-dots {
    display: inline-flex;
    gap: 6px;
  }

  .lp-dot {
    width: 9px;
    height: 9px;
    border-radius: 50%;
    background: #475569;
  }

  .lp-mockup-body {
    padding: 18px;
    background: var(--lp-bg-soft);
  }

  .lp-mockup-top {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 12px;
    flex-wrap: wrap;
    gap: 8px;
  }

  .lp-pill-blue {
    background: var(--lp-light-blue);
    color: var(--lp-primary);
    font-size: 0.74rem;
    font-weight: 600;
    padding: 4px 10px;
    border-radius: 999px;
  }

  .lp-pill-dark {
    background: #E2E8F0;
    color: var(--lp-navy);
    font-size: 0.74rem;
    font-weight: 600;
    padding: 4px 10px;
    border-radius: 999px;
  }

  .lp-mockup-panels {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 12px;
    margin-bottom: 12px;
  }

  .lp-mock-card {
    background: var(--lp-white);
    border: 1px solid var(--lp-border);
    border-radius: 12px;
    padding: 12px;
  }

  .lp-mock-avatar {
    background: linear-gradient(135deg, #0F172A 0%, #1E3A8A 100%);
    color: var(--lp-white);
    border-radius: 10px;
    padding: 16px 12px;
    text-align: center;
    margin-bottom: 8px;
  }

  .lp-avatar-circle {
    width: 44px;
    height: 44px;
    border-radius: 50%;
    background: rgba(59, 130, 246, 0.35);
    border: 2px solid #93C5FD;
    margin: 0 auto 8px;
    display: flex;
    align-items: center;
    justify-content: center;
    font-weight: 700;
    font-size: 0.9rem;
  }

  .lp-mock-label {
    font-size: 0.72rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    color: var(--lp-muted);
    margin-bottom: 6px;
  }

  .lp-mock-question {
    font-size: 0.84rem;
    color: var(--lp-navy);
    font-weight: 600;
    margin: 0 0 8px;
  }

  .lp-mock-answer {
    font-size: 0.76rem;
    color: var(--lp-muted);
    background: var(--lp-light-blue);
    border-radius: 8px;
    padding: 8px;
    margin: 0;
  }

  .lp-mock-bottom {
    display: grid;
    grid-template-columns: 1.1fr 0.9fr;
    gap: 12px;
  }

  .lp-skill-tags {
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
  }

  .lp-tag {
    font-size: 0.72rem;
    background: var(--lp-light-blue);
    color: var(--lp-primary);
    padding: 3px 8px;
    border-radius: 6px;
    font-weight: 600;
  }

  .lp-tag-warn {
    font-size: 0.72rem;
    background: #FEF3C7;
    color: #92400E;
    padding: 3px 8px;
    border-radius: 6px;
    font-weight: 600;
  }

  .lp-mini-score {
    display: flex;
    align-items: baseline;
    gap: 6px;
  }

  .lp-mini-score strong {
    font-size: 1.5rem;
    color: var(--lp-primary);
    line-height: 1;
  }

  /* Generic Section Headings */
  .lp-section {
    padding: 76px 0;
  }

  .lp-section-alt {
    background: var(--lp-bg-soft);
    border-top: 1px solid var(--lp-border);
    border-bottom: 1px solid var(--lp-border);
  }

  .lp-section-head {
    text-align: center;
    max-width: 680px;
    margin: 0 auto 48px;
  }

  .lp-eyebrow {
    font-size: 0.78rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    color: var(--lp-primary);
    margin: 0 0 10px;
  }

  .lp-section-head h2 {
    font-size: 2.05rem;
    line-height: 1.2;
    letter-spacing: -0.02em;
    margin: 0 0 12px;
    color: var(--lp-navy);
    font-weight: 800;
  }

  .lp-section-head p {
    color: var(--lp-muted);
    font-size: 1.03rem;
    margin: 0;
  }

  /* Section C: 6 Feature Cards */
  .lp-features-grid {
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 24px;
  }

  .lp-feature-card {
    background: var(--lp-white);
    border: 1px solid var(--lp-border);
    border-radius: 14px;
    padding: 26px;
    box-shadow: 0 2px 10px rgba(15, 23, 42, 0.03);
    transition: transform 0.18s ease, box-shadow 0.18s ease, border-color 0.18s ease;
    display: flex;
    flex-direction: column;
  }

  .lp-feature-card:hover {
    transform: translateY(-3px);
    border-color: #BFDBFE;
    box-shadow: 0 14px 28px rgba(37, 99, 235, 0.09);
  }

  .lp-icon-box {
    width: 44px;
    height: 44px;
    border-radius: 11px;
    background: var(--lp-light-blue);
    color: var(--lp-primary);
    display: inline-flex;
    align-items: center;
    justify-content: center;
    font-size: 1.25rem;
    margin-bottom: 16px;
  }

  .lp-feature-card h3 {
    font-size: 1.08rem;
    font-weight: 700;
    margin: 0 0 8px;
    color: var(--lp-navy);
  }

  .lp-feature-card p {
    font-size: 0.93rem;
    color: var(--lp-muted);
    margin: 0;
  }

  /* Section D: 5-Step Timeline */
  .lp-timeline {
    display: grid;
    grid-template-columns: repeat(5, 1fr);
    gap: 18px;
    position: relative;
  }

  .lp-step-card {
    background: var(--lp-white);
    border: 1px solid var(--lp-border);
    border-radius: 14px;
    padding: 22px 18px;
    position: relative;
    box-shadow: 0 2px 10px rgba(15, 23, 42, 0.03);
  }

  .lp-step-num {
    width: 34px;
    height: 34px;
    border-radius: 50%;
    background: var(--lp-primary);
    color: var(--lp-white);
    font-weight: 700;
    font-size: 0.9rem;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    margin-bottom: 14px;
  }

  .lp-step-card h3 {
    font-size: 1rem;
    font-weight: 700;
    margin: 0 0 8px;
    color: var(--lp-navy);
  }

  .lp-step-card p {
    font-size: 0.88rem;
    color: var(--lp-muted);
    margin: 0;
  }

  /* Section E: Scorecard Preview */
  .lp-scorecard {
    background: var(--lp-white);
    border: 1px solid var(--lp-border);
    border-radius: 18px;
    padding: 32px;
    box-shadow: 0 16px 40px rgba(15, 23, 42, 0.06);
  }

  .lp-scorecard-top {
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 16px;
    padding-bottom: 22px;
    border-bottom: 1px solid var(--lp-border);
    margin-bottom: 24px;
  }

  .lp-sample-pill {
    display: inline-block;
    background: var(--lp-light-blue);
    color: var(--lp-primary);
    border: 1px solid #BFDBFE;
    font-size: 0.78rem;
    font-weight: 600;
    padding: 4px 12px;
    border-radius: 999px;
    margin-bottom: 6px;
  }

  .lp-overall-box {
    background: var(--lp-light-blue);
    border: 2px solid var(--lp-primary);
    border-radius: 14px;
    padding: 14px 24px;
    text-align: center;
  }

  .lp-overall-box .num {
    font-size: 2.1rem;
    font-weight: 800;
    color: var(--lp-primary);
    line-height: 1;
  }

  .lp-overall-box .lbl {
    font-size: 0.8rem;
    color: var(--lp-muted);
    font-weight: 600;
  }

  .lp-metrics-grid {
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 16px;
    margin-bottom: 26px;
  }

  .lp-metric-card {
    background: var(--lp-bg-soft);
    border: 1px solid var(--lp-border);
    border-radius: 12px;
    padding: 14px;
  }

  .lp-metric-head {
    display: flex;
    justify-content: space-between;
    font-size: 0.86rem;
    font-weight: 600;
    margin-bottom: 8px;
  }

  .lp-bar-track {
    height: 8px;
    background: #E2E8F0;
    border-radius: 999px;
    overflow: hidden;
  }

  .lp-bar-fill {
    height: 100%;
    background: var(--lp-primary);
    border-radius: 999px;
  }

  .lp-insights-grid {
    display: grid;
    grid-template-columns: repeat(2, 1fr);
    gap: 18px;
  }

  .lp-insight-box {
    background: var(--lp-bg-soft);
    border: 1px solid var(--lp-border);
    border-radius: 12px;
    padding: 18px;
  }

  .lp-insight-box h4 {
    margin: 0 0 10px;
    font-size: 0.96rem;
    color: var(--lp-navy);
  }

  .lp-insight-box ul {
    margin: 0;
    padding-left: 18px;
    color: var(--lp-muted);
    font-size: 0.9rem;
  }

  .lp-insight-box li {
    margin-bottom: 5px;
  }

  /* Section F: Benefits */
  .lp-benefits-grid {
    display: grid;
    grid-template-columns: repeat(2, 1fr);
    gap: 20px;
  }

  .lp-benefit-card {
    background: var(--lp-white);
    border: 1px solid var(--lp-border);
    border-radius: 14px;
    padding: 22px 24px;
    display: flex;
    align-items: flex-start;
    gap: 14px;
  }

  .lp-benefit-icon {
    width: 34px;
    height: 34px;
    flex-shrink: 0;
    border-radius: 9px;
    background: var(--lp-light-blue);
    color: var(--lp-primary);
    display: inline-flex;
    align-items: center;
    justify-content: center;
    font-weight: 800;
  }

  .lp-benefit-card p {
    margin: 0;
    font-size: 0.98rem;
    font-weight: 600;
    color: var(--lp-navy);
  }

  /* Section G: Final CTA */
  .lp-cta-banner {
    background: linear-gradient(135deg, #2563EB 0%, #1E40AF 100%);
    color: var(--lp-white);
    border-radius: 20px;
    padding: 56px 32px;
    text-align: center;
    box-shadow: 0 20px 44px rgba(37, 99, 235, 0.25);
  }

  .lp-cta-banner h2 {
    font-size: 2.2rem;
    margin: 0 0 12px;
    font-weight: 800;
    letter-spacing: -0.02em;
    color: var(--lp-white);
  }

  .lp-cta-banner p {
    font-size: 1.06rem;
    color: #DBEAFE;
    margin: 0 0 26px;
  }

  .lp-btn-white {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    background: var(--lp-white);
    color: var(--lp-primary) !important;
    text-decoration: none !important;
    font-weight: 700;
    font-size: 1rem;
    padding: 13px 28px;
    border-radius: 10px;
    box-shadow: 0 8px 20px rgba(15, 23, 42, 0.18);
    transition: transform 0.15s ease, background 0.15s ease;
  }

  .lp-btn-white:hover {
    background: var(--lp-light-blue);
    transform: translateY(-1px);
  }

  /* Section H: Footer */
  .lp-footer {
    background: var(--lp-navy);
    color: #CBD5E1;
    padding: 48px 0 32px;
  }

  .lp-footer-inner {
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    flex-wrap: wrap;
    gap: 28px;
    padding-bottom: 28px;
    border-bottom: 1px solid rgba(255, 255, 255, 0.12);
  }

  .lp-footer-brand {
    color: var(--lp-white);
    font-weight: 700;
    font-size: 1.1rem;
    margin-bottom: 8px;
  }

  .lp-footer-desc {
    max-width: 380px;
    font-size: 0.9rem;
    color: #94A3B8;
    margin: 0;
  }

  .lp-footer-links {
    display: flex;
    gap: 24px;
    flex-wrap: wrap;
  }

  .lp-footer-links a {
    color: #CBD5E1;
    text-decoration: none;
    font-size: 0.92rem;
    font-weight: 500;
  }

  .lp-footer-links a:hover {
    color: var(--lp-white);
  }

  .lp-copyright {
    padding-top: 20px;
    font-size: 0.84rem;
    color: #94A3B8;
    display: flex;
    justify-content: space-between;
    flex-wrap: wrap;
    gap: 10px;
  }

  /* Responsive Breakpoints */
  @media (max-width: 960px) {
    .lp-hero-grid {
      grid-template-columns: 1fr;
    }
    .lp-features-grid {
      grid-template-columns: repeat(2, 1fr);
    }
    .lp-timeline {
      grid-template-columns: 1fr;
    }
    .lp-metrics-grid {
      grid-template-columns: repeat(2, 1fr);
    }
  }

  @media (max-width: 680px) {
    .lp-nav-links {
      display: none;
    }
    .lp-hero {
      padding: 44px 0 52px;
    }
    .lp-hero h1 {
      font-size: 2.15rem;
    }
    .lp-features-grid,
    .lp-mockup-panels,
    .lp-mock-bottom,
    .lp-insights-grid,
    .lp-benefits-grid,
    .lp-metrics-grid {
      grid-template-columns: 1fr;
    }
    .lp-section {
      padding: 54px 0;
    }
  }
</style>
"""

_LANDING_HTML = """
<div class="lp-root" id="home">
  <!-- Section A: Navigation Header -->
  <header class="lp-nav">
    <div class="lp-container lp-nav-inner">
      <a href="#home" class="lp-brand">
        <span class="lp-brand-mark">AI</span>
        <span>AI Interviewer</span>
      </a>
      <nav class="lp-nav-links" aria-label="Primary navigation">
        <a href="#home">Home</a>
        <a href="#features">Features</a>
        <a href="#how-it-works">How It Works</a>
        <a href="#benefits">Benefits</a>
        <a href="#about">About</a>
      </nav>
      <div class="lp-nav-actions">
        <a href="?action=demo" target="_self" class="lp-btn-secondary">Try Demo</a>
        <a href="?action=login" target="_self" class="lp-btn-ghost">Log In</a>
        <a href="?action=signup" target="_self" class="lp-btn-primary">Sign Up</a>
      </div>
    </div>
  </header>

  <!-- Section B: Hero Section -->
  <section class="lp-hero">
    <div class="lp-container lp-hero-grid">
      <div>
        <div class="lp-badge">Your Personal AI Interview Coach</div>
        <h1>Prepare Smarter. Interview Better. Get Hired.</h1>
        <p class="lp-hero-sub">
          Practice real-world job interviews with AI. Get personalized feedback, discover your
          skill gaps, and build the confidence you need to succeed.
        </p>
        <div class="lp-hero-ctas">
          <a href="?action=dashboard" target="_self" class="lp-btn-primary lp-btn-lg">
            Start Your Interview
          </a>
          <a href="?action=demo" target="_self" class="lp-btn-secondary lp-btn-lg">
            Try Demo
          </a>
          <a href="#features" class="lp-btn-secondary lp-btn-lg">
            Explore Features
          </a>
        </div>
        <div class="lp-trust-row">
          <span class="lp-trust-item"><span class="lp-check">&#10003;</span> AI-Powered Interview Practice</span>
          <span class="lp-trust-item"><span class="lp-check">&#10003;</span> Personalized Feedback</span>
          <span class="lp-trust-item"><span class="lp-check">&#10003;</span> Resume-Based Questions</span>
        </div>
      </div>

      <!-- Product Preview Mockup -->
      <div class="lp-mockup" aria-label="AI Interviewer product preview">
        <div class="lp-mockup-bar">
          <span class="lp-dots">
            <span class="lp-dot"></span>
            <span class="lp-dot"></span>
            <span class="lp-dot"></span>
          </span>
          <span>AI Interviewer &middot; Live Practice Session</span>
          <span>04:15</span>
        </div>
        <div class="lp-mockup-body">
          <div class="lp-mockup-top">
            <span class="lp-pill-blue">Target Role: Python Backend Developer</span>
            <span class="lp-pill-dark">Question 3 of 6</span>
          </div>
          <div class="lp-mockup-panels">
            <div class="lp-mock-card">
              <div class="lp-mock-label">AI Interviewer</div>
              <div class="lp-mock-avatar">
                <div class="lp-avatar-circle">AI</div>
                <div style="font-size:0.8rem;font-weight:600;">Interviewer Avatar</div>
                <div style="font-size:0.7rem;color:#93C5FD;">Video &amp; Text Ready</div>
              </div>
              <p style="font-size:0.75rem;color:#64748B;margin:0;">
                Asking tailored follow-up based on your REST API project.
              </p>
            </div>
            <div class="lp-mock-card">
              <div class="lp-mock-label">Candidate Screen</div>
              <p class="lp-mock-question">
                "How did you handle validation and error states in your Task API project?"
              </p>
              <p class="lp-mock-answer">
                "I used Pydantic schemas for input validation and centralized exception handlers..."
              </p>
            </div>
          </div>
          <div class="lp-mock-bottom">
            <div class="lp-mock-card">
              <div class="lp-mock-label">Resume Analysis</div>
              <div class="lp-skill-tags">
                <span class="lp-tag">Python</span>
                <span class="lp-tag">FastAPI</span>
                <span class="lp-tag">SQL</span>
                <span class="lp-tag-warn">Gap: Docker</span>
              </div>
            </div>
            <div class="lp-mock-card">
              <div class="lp-mock-label">Scorecard Preview</div>
              <div class="lp-mini-score">
                <strong>82</strong>
                <span style="font-size:0.78rem;color:#64748B;">/ 100 &middot; Very Good</span>
              </div>
              <div style="font-size:0.72rem;color:#2563EB;margin-top:4px;font-weight:600;">
                +1 Recommended Project
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  </section>

  <!-- Section C: Features -->
  <section class="lp-section" id="features">
    <div class="lp-container">
      <div class="lp-section-head">
        <p class="lp-eyebrow">Features</p>
        <h2>Everything You Need to Crack Your Next Interview</h2>
        <p>One platform to practice, improve, and prepare for your dream role.</p>
      </div>
      <div class="lp-features-grid">
        <article class="lp-feature-card">
          <div class="lp-icon-box" aria-hidden="true">&#129302;</div>
          <h3>1. AI-Powered Interviews</h3>
          <p>Practice interviews with an intelligent AI interviewer.</p>
        </article>
        <article class="lp-feature-card">
          <div class="lp-icon-box" aria-hidden="true">&#128196;</div>
          <h3>2. Resume Analysis</h3>
          <p>Upload your resume and let AI identify your skills, experience, and areas for improvement.</p>
        </article>
        <article class="lp-feature-card">
          <div class="lp-icon-box" aria-hidden="true">&#127919;</div>
          <h3>3. Role-Based Questions</h3>
          <p>Get interview questions tailored to your selected job role.</p>
        </article>
        <article class="lp-feature-card">
          <div class="lp-icon-box" aria-hidden="true">&#127909;</div>
          <h3>4. Video &amp; Text Interviews</h3>
          <p>Choose the interview experience that works best for you.</p>
        </article>
        <article class="lp-feature-card">
          <div class="lp-icon-box" aria-hidden="true">&#9889;</div>
          <h3>5. Instant AI Feedback</h3>
          <p>Receive feedback on every answer, including strengths and improvement areas.</p>
        </article>
        <article class="lp-feature-card">
          <div class="lp-icon-box" aria-hidden="true">&#128200;</div>
          <h3>6. Personalized Skill Gap Analysis</h3>
          <p>Discover missing skills and get recommendations for what to learn next.</p>
        </article>
      </div>
    </div>
  </section>

  <!-- Section D: How It Works -->
  <section class="lp-section lp-section-alt" id="how-it-works">
    <div class="lp-container">
      <div class="lp-section-head">
        <p class="lp-eyebrow">How It Works</p>
        <h2>Your Interview Preparation in 5 Simple Steps</h2>
        <p>Go from uploading your resume to receiving a structured scorecard in minutes.</p>
      </div>
      <div class="lp-timeline">
        <div class="lp-step-card">
          <div class="lp-step-num">1</div>
          <h3>Enter Your Details</h3>
          <p>Provide your name and target job role.</p>
        </div>
        <div class="lp-step-card">
          <div class="lp-step-num">2</div>
          <h3>Upload Your Resume</h3>
          <p>Let AI understand your background and skills.</p>
        </div>
        <div class="lp-step-card">
          <div class="lp-step-num">3</div>
          <h3>Choose Interview Mode</h3>
          <p>Select video or text interview.</p>
        </div>
        <div class="lp-step-card">
          <div class="lp-step-num">4</div>
          <h3>Attend Your AI Interview</h3>
          <p>Answer questions in a 5-minute interview session.</p>
        </div>
        <div class="lp-step-card">
          <div class="lp-step-num">5</div>
          <h3>Get Your Scorecard</h3>
          <p>Receive your score, detailed feedback, skill gaps, and a recommended project.</p>
        </div>
      </div>
    </div>
  </section>

  <!-- Section E: Personalized Scorecard Preview -->
  <section class="lp-section" id="scorecard">
    <div class="lp-container">
      <div class="lp-section-head">
        <p class="lp-eyebrow">Scorecard Preview</p>
        <h2>Don't Just Practice. Understand Your Performance.</h2>
        <p>Every session ends with transparent metrics and clear, actionable next steps.</p>
      </div>

      <div class="lp-scorecard">
        <div class="lp-scorecard-top">
          <div>
            <span class="lp-sample-pill">Illustrative Sample Scorecard (Demo Data Only)</span>
            <h3 style="margin:4px 0 4px;font-size:1.25rem;">Target Role: Software Engineer Intern</h3>
            <p style="margin:0;color:#64748B;font-size:0.9rem;">
              Sample preview showing how your real interview scorecard is structured.
            </p>
          </div>
          <div class="lp-overall-box">
            <div class="num">82/100</div>
            <div class="lbl">Overall Score (Sample)</div>
          </div>
        </div>

        <div class="lp-metrics-grid">
          <div class="lp-metric-card">
            <div class="lp-metric-head"><span>Communication</span><span>85%</span></div>
            <div class="lp-bar-track"><div class="lp-bar-fill" style="width:85%;"></div></div>
          </div>
          <div class="lp-metric-card">
            <div class="lp-metric-head"><span>Technical Knowledge</span><span>78%</span></div>
            <div class="lp-bar-track"><div class="lp-bar-fill" style="width:78%;"></div></div>
          </div>
          <div class="lp-metric-card">
            <div class="lp-metric-head"><span>Answer Relevance</span><span>88%</span></div>
            <div class="lp-bar-track"><div class="lp-bar-fill" style="width:88%;"></div></div>
          </div>
          <div class="lp-metric-card">
            <div class="lp-metric-head"><span>Problem Solving</span><span>76%</span></div>
            <div class="lp-bar-track"><div class="lp-bar-fill" style="width:76%;"></div></div>
          </div>
        </div>

        <div class="lp-insights-grid">
          <div class="lp-insight-box">
            <h4>Strengths</h4>
            <ul>
              <li>Clear, structured explanations of past coursework and API projects.</li>
              <li>Strong alignment with core Python and database fundamentals.</li>
            </ul>
          </div>
          <div class="lp-insight-box">
            <h4>Areas to Improve</h4>
            <ul>
              <li>Include measurable outcomes (latency, test coverage) in project stories.</li>
              <li>Walk through edge cases earlier during problem-solving questions.</li>
            </ul>
          </div>
          <div class="lp-insight-box">
            <h4>Missing Skills</h4>
            <ul>
              <li>Containerization (Docker) &amp; CI/CD workflow basics.</li>
              <li>Query indexing and caching strategies for scale.</li>
            </ul>
          </div>
          <div class="lp-insight-box">
            <h4>Recommended Next Project</h4>
            <ul>
              <li>Build a Dockerized REST API with Redis caching, automated pytest suite, and a GitHub Actions pipeline.</li>
            </ul>
          </div>
        </div>
      </div>
    </div>
  </section>

  <!-- Section F: Benefits -->
  <section class="lp-section lp-section-alt" id="benefits">
    <div class="lp-container">
      <div class="lp-section-head">
        <p class="lp-eyebrow">Benefits</p>
        <h2>Why Choose AI Interviewer?</h2>
        <p>Built for students and job seekers who want focused, realistic practice.</p>
      </div>
      <div class="lp-benefits-grid">
        <div class="lp-benefit-card">
          <span class="lp-benefit-icon">&#10003;</span>
          <p>Practice anytime, without scheduling an interviewer.</p>
        </div>
        <div class="lp-benefit-card">
          <span class="lp-benefit-icon">&#10003;</span>
          <p>Prepare using questions relevant to your target role.</p>
        </div>
        <div class="lp-benefit-card">
          <span class="lp-benefit-icon">&#10003;</span>
          <p>Understand your weaknesses through detailed feedback.</p>
        </div>
        <div class="lp-benefit-card">
          <span class="lp-benefit-icon">&#10003;</span>
          <p>Get actionable recommendations for your next learning step.</p>
        </div>
      </div>
    </div>
  </section>

  <!-- Section G: Final Call to Action -->
  <section class="lp-section">
    <div class="lp-container">
      <div class="lp-cta-banner">
        <h2>Your Next Interview Could Be Your Best One.</h2>
        <p>Start practicing today and take one step closer to your dream job.</p>
        <div style="display:flex;justify-content:center;gap:14px;flex-wrap:wrap;">
          <a href="?action=dashboard" target="_self" class="lp-btn-white">Start Your Interview</a>
          <a href="?action=demo" target="_self" class="lp-btn-secondary lp-btn-lg" style="background:rgba(255,255,255,0.14);color:#FFFFFF !important;border-color:rgba(255,255,255,0.45);">Try Demo</a>
        </div>
      </div>
    </div>
  </section>

  <!-- Section H: Footer -->
  <footer class="lp-footer" id="about">
    <div class="lp-container">
      <div class="lp-footer-inner">
        <div>
          <div class="lp-footer-brand">AI Interviewer</div>
          <p class="lp-footer-desc">
            AI Interviewer helps students and job seekers practice resume-based mock interviews
            in text or video mode and receive transparent, actionable scorecards.
          </p>
        </div>
        <div class="lp-footer-links">
          <a href="#features">Features</a>
          <a href="#how-it-works">How It Works</a>
          <a href="#about">About</a>
          <a href="?action=dashboard" target="_self">Go to Dashboard</a>
        </div>
      </div>
      <div class="lp-copyright">
        <span>&copy; 2026 AI Interviewer. Practice aid for interview preparation.</span>
        <span>Built with Python &amp; Streamlit</span>
      </div>
    </div>
  </footer>
</div>
"""


def _flatten_html(raw: str) -> str:
    """Strip leading indentation and blank lines so CommonMark never parses HTML as a code block."""
    return "\n".join(line.strip() for line in raw.splitlines() if line.strip())


def render_landing_page(on_start: Callable[[], None] | None = None) -> None:
    """Render the SaaS landing page without altering existing interview state."""
    st.markdown(_flatten_html(_LANDING_CSS), unsafe_allow_html=True)
    st.markdown(_flatten_html(_LANDING_HTML), unsafe_allow_html=True)

    # Accessible native Streamlit fallback bar at the bottom if query-param link isn't used
    if on_start is not None:
        _, mid, _ = st.columns([2, 1, 2])
        with mid:
            if st.button("Open Interview Dashboard", type="primary", use_container_width=True):
                on_start()
