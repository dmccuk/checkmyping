# CLAUDE.md — checkmyping.io build rules

Guide for Claude Code (and any contributor) working on checkmyping.

## What we're building
A simple uptime + certificate monitor with alerts. Users add targets (a URL or
`host:port`), the app checks whether they're up and how fast, and notifies them
when something breaks. Free tier + paid tiers. A real product, built to be used.

## How we work
- **One shippable step at a time.** Each change is small, self-contained, and works.
- **Clarity over cleverness.** The code is meant to be read and followed by beginners;
  comments explain *why*, not just *what*.
- **Nothing ships untested.** Run it before calling it done.
- **Minimal dependencies.** Don't add a library unless it clearly earns its place.
- **Secrets never touch git.** Real keys live in `.env` (git-ignored) and host env
  settings; the repo ships `.env.example` with placeholders only.
- **Test mode for anything real.** Stripe test mode, Telegram/WhatsApp sandbox, no
  real customer data until a deliberate launch.

## Stack
| Concern         | Choice                                   |
|-----------------|------------------------------------------|
| App             | Python + FastAPI                         |
| Frontend        | Jinja2 templates + a little vanilla JS   |
| Local data      | SQLite (moves to Supabase/Postgres)      |
| Hosting         | Render (auto-deploy from GitHub)         |
| Auth + cloud DB | Supabase                                 |
| Scheduling      | Render Cron / GitHub Actions             |
| Payments        | Stripe (one-time, non-renewing plans)    |
| Email           | Resend                                   |
| Mobile alerts   | Telegram -> WhatsApp                      |

## Roadmap
P1 core monitor (local) · P2 Render deploy · P3 Supabase + auth ·
P4 scheduled checks + history · P5 Stripe plans (1 free / 10 / 100) ·
P6 email alerts · P7 cert-expiry monitoring · P8 Telegram alerts · P9 WhatsApp.

## How the checks work
- **HTTP:** GET the URL, UP if status < 400, record response time.
- **TCP:** open a socket to `host:port`, UP if it connects, record latency.
- No ICMP ping (needs root; won't run on managed hosts).
