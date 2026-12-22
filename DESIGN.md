---
name: OJP Model
description: Visual identity for the OJP Model release repository and release assets — deep-space ink and navy fields with cyan telemetry accents from the OJP Applications corporate design system.
colors:
  ink: "#030b18"
  navy: "#081a33"
  navy-soft: "#0b2242"
  primary: "#007bff"
  cyan: "#00bfff"
  action: "#0062d6"
  action-hover: "#004fa3"
  white: "#ffffff"
  light: "#f5f8fc"
  text: "#1b2a3c"
  muted: "#52647a"
  line: "#dce6f2"
  on-dark: "#edf3fb"
  muted-dark: "#a8b8cc"
typography:
  display:
    fontFamily: Sora
    fontSize: 4.9rem
    fontWeight: 600
    lineHeight: 1.02
    letterSpacing: -0.04em
  heading:
    fontFamily: Sora
    fontSize: 1.3rem
    fontWeight: 600
    lineHeight: 1.25
    letterSpacing: -0.015em
  body-md:
    fontFamily: Inter
    fontSize: 1rem
    fontWeight: 400
    lineHeight: 1.65
  body-sm:
    fontFamily: Inter
    fontSize: 0.9rem
    fontWeight: 400
    lineHeight: 1.6
  eyebrow:
    fontFamily: Inter
    fontSize: 0.72rem
    fontWeight: 600
    lineHeight: 1.4
    letterSpacing: 0.16em
  label:
    fontFamily: Inter
    fontSize: 0.92rem
    fontWeight: 600
    lineHeight: 1.2
  caption:
    fontFamily: Inter
    fontSize: 0.78rem
    fontWeight: 500
    lineHeight: 1.5
rounded:
  sm: 12px
  md: 18px
  lg: 26px
  pill: 999px
spacing:
  xxs: 4px
  xs: 8px
  sm: 12px
  md: 16px
  lg: 24px
  xl: 32px
  2xl: 48px
  3xl: 64px
components:
  banner:
    backgroundColor: "{colors.ink}"
    textColor: "{colors.white}"
    typography: "{typography.display}"
    rounded: "{rounded.lg}"
  icon:
    backgroundColor: "{colors.navy}"
    textColor: "{colors.white}"
    typography: "{typography.heading}"
    rounded: "{rounded.lg}"
  badge-release:
    backgroundColor: "{colors.navy-soft}"
    textColor: "{colors.on-dark}"
    typography: "{typography.caption}"
    rounded: "{rounded.pill}"
  badge-telemetry:
    backgroundColor: "{colors.navy-soft}"
    textColor: "{colors.cyan}"
    typography: "{typography.eyebrow}"
    rounded: "{rounded.pill}"
  doc-surface:
    backgroundColor: "{colors.light}"
    textColor: "{colors.text}"
    typography: "{typography.body-md}"
    rounded: "{rounded.md}"
  doc-note:
    backgroundColor: "{colors.light}"
    textColor: "{colors.muted}"
    typography: "{typography.body-sm}"
    rounded: "{rounded.sm}"
  doc-rule:
    backgroundColor: "{colors.line}"
    textColor: "{colors.text}"
    typography: "{typography.caption}"
    rounded: "{rounded.sm}"
  doc-caption:
    backgroundColor: "{colors.navy}"
    textColor: "{colors.muted-dark}"
    typography: "{typography.caption}"
    rounded: "{rounded.sm}"
  link-action:
    backgroundColor: "{colors.action}"
    textColor: "{colors.white}"
    typography: "{typography.label}"
    rounded: "{rounded.pill}"
  link-action-hover:
    backgroundColor: "{colors.action-hover}"
    textColor: "{colors.white}"
    typography: "{typography.label}"
    rounded: "{rounded.pill}"
---

# OJP Model visual identity

OJP Model inherits the OJP Applications Ltd corporate identity: deep-space
engineering authority on ink and navy fields, with restrained cyan telemetry
accents and evidence-led clarity in documentation. This repository is a model
release project, so the visual output is limited to repository branding assets,
badges and documentation diagrams rather than a full product interface.

## Overview

The primary assets are `assets/ojp-model-banner.png`, `assets/ojp-model-icon.png`,
`assets/ojp-model-banner.svg` and `assets/fox-tinted.png`. The banner pairs the
OJP fox mark in a navy plate, ringed by orbit geometry, with the OJP Model name,
the line "Locally deployable intelligence", and the OJP Applications Ltd and
ojpapps.com attribution. The icon uses the same mark on a rounded ink/navy tile.

The existing corporate fox mark is preserved in form and recoloured with a
cyan-to-white vertical tint so it reads on dark fields. No new animal mascot,
blob illustration or stock imagery is introduced.

## Colors

The palette comes directly from the OJP Applications corporate design system.
Ink `#030b18` and navy `#081a33` are the dark fields; navy-soft `#0b2242` is
used for subtle plates. Action blue `#007bff` and cyan `#00bfff` provide
accents and interaction states. On dark surfaces, body copy uses `on-dark`
`#edf3fb` and secondary copy uses `muted-dark` `#a8b8cc`. On light surfaces,
body copy uses `text` `#1b2a3c`, secondary copy uses `muted` `#52647a`, and
borders use `line` `#dce6f2`. Pure black, pure grey, purple gradients and neon
pink are not used.

## Typography

Display and heading text uses Sora with a 600 maximum weight; body, labels,
captions and eyebrows use Inter. Documentation headings follow sentence case.
Do not use serif fonts, italic display copy, all-caps headlines or weights above
600. In raster assets created where Sora is unavailable, use a geometric sans
fallback (Avenir Next or Helvetica Neue) and keep the same hierarchy.

## Layout

Banner artwork uses wide horizontal composition with the mark at left and the
lockup at right. Give assets generous clear space and preserve the rounded plate
radius. Documentation diagrams use simple flow boxes, directional arrows and
monospace identifiers, not decorative illustration.

## Elevation and depth

Depth comes from ink-to-navy gradients, translucent cyan hairlines and soft
radial atmosphere glows behind the mark. Avoid heavy drop shadows, glassmorphism
on light surfaces and multiple competing glows. Orbit rings remain low-opacity
telemetry motif elements and must never obscure the fox mark or text.

## Shapes and motion

Rounded corners follow the corporate scale: 12px for small surfaces, 18px for
cards, 26px for large panels and pill shapes for status badges. Interaction
feedback in any future web surface should stay at or below 300ms. Raster branding
assets are static; ambient orbit motion belongs only to optional web hero
treatments and must be slow and non-attention-seeking.

## Voice and content strategy

OJP writes like an engineer who owns the outcome: precise, measured and quietly
confident. Use British English spelling ("optimise", "behaviour", "licence").
Lead with concrete, verified evidence and state clearly what is shipped versus
what is research. OJP Model is always labelled an **experimental public
pre-release** and is never described as production-ready, v1.0.0 or
comprehensively independently validated. Do not use hype adjectives such as
"revolutionary", "world-class" or "cutting-edge". No exclamation marks.

## Components and documentation blocks

Shields-style badges use navy/blue/cyan accents with text labels; status is
always conveyed in text, not colour alone. Release badges must carry the
pre-release qualifier. Model-card tables stay plain and readable, with no
decorative imagery competing with evidence. Callouts that state limitations use
plain text rather than alarm colours.

## Do's and don'ts

- **Do** use the corporate ink, navy and cyan palette and the recoloured fox mark.
- **Do** keep the release classification visible in README, model card and release notes.
- **Do** keep branding assets in `assets/` and align any updates with the OJP Applications corporate design system.
- **Don't** use pure black or pure grey, serif fonts, purple gradients or neon pink.
- **Don't** present research directions or experimental results as released capabilities.
- **Don't** use imagery or claims that imply endorsement by Meta, PokeBench, Apple or Hugging Face.
