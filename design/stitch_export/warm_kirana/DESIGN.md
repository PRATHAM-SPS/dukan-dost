---
name: Warm Kirana
colors:
  surface: '#FFFFFF'
  surface-dim: '#dbdad7'
  surface-bright: '#faf9f6'
  surface-container-lowest: '#ffffff'
  surface-container-low: '#f4f3f1'
  surface-container: '#efeeeb'
  surface-container-high: '#e9e8e5'
  surface-container-highest: '#e3e2e0'
  on-surface: '#1a1c1a'
  on-surface-variant: '#3f4946'
  inverse-surface: '#2f312f'
  inverse-on-surface: '#f1f1ee'
  outline: '#6f7976'
  outline-variant: '#bec9c4'
  surface-tint: '#1f695b'
  primary: '#004439'
  on-primary: '#ffffff'
  primary-container: '#0b5d4f'
  on-primary-container: '#8dd3c1'
  inverse-primary: '#8ed4c2'
  secondary: '#845400'
  on-secondary: '#ffffff'
  secondary-container: '#ffb54d'
  on-secondary-container: '#714800'
  tertiary: '#612c1e'
  on-tertiary: '#ffffff'
  tertiary-container: '#7d4233'
  on-tertiary-container: '#ffb4a1'
  error: '#C0392B'
  on-error: '#ffffff'
  error-container: '#ffdad6'
  on-error-container: '#93000a'
  primary-fixed: '#a9f0de'
  primary-fixed-dim: '#8ed4c2'
  on-primary-fixed: '#00201a'
  on-primary-fixed-variant: '#005144'
  secondary-fixed: '#ffddb6'
  secondary-fixed-dim: '#ffb959'
  on-secondary-fixed: '#2a1800'
  on-secondary-fixed-variant: '#643f00'
  tertiary-fixed: '#ffdad2'
  tertiary-fixed-dim: '#ffb4a2'
  on-tertiary-fixed: '#380d04'
  on-tertiary-fixed-variant: '#6f3728'
  background: '#faf9f6'
  on-background: '#1a1c1a'
  surface-variant: '#e3e2e0'
  tea-600: '#0F7461'
  tea-100: '#E3F1ED'
  tea-50: '#F1F8F6'
  gold-100: '#FCF1DC'
  sunken: '#F4F2EC'
  hairline: '#ECE9E1'
  strong-border: '#DDD9CE'
  ink-900: '#1A1D1B'
  ink-600: '#5B615D'
  ink-400: '#8D928E'
  success: '#1E8A4C'
  success-bg: '#E5F4EB'
  warning: '#A56608'
  warning-bg: '#FCF1DC'
  error-bg: '#FBEAE7'
typography:
  display-lg:
    fontFamily: Plus Jakarta Sans
    fontSize: 30px
    fontWeight: '800'
    lineHeight: 33px
    letterSpacing: -0.02em
  headline-md:
    fontFamily: Plus Jakarta Sans
    fontSize: 22px
    fontWeight: '700'
    lineHeight: 26px
    letterSpacing: -0.02em
  title-sm:
    fontFamily: Plus Jakarta Sans
    fontSize: 18px
    fontWeight: '700'
    lineHeight: 24px
    letterSpacing: -0.01em
  body-lg:
    fontFamily: Inter
    fontSize: 16px
    fontWeight: '400'
    lineHeight: 24px
  body-md:
    fontFamily: Inter
    fontSize: 15px
    fontWeight: '400'
    lineHeight: 22.5px
  body-md-medium:
    fontFamily: Inter
    fontSize: 15px
    fontWeight: '500'
    lineHeight: 22.5px
  label-lg:
    fontFamily: Inter
    fontSize: 15px
    fontWeight: '600'
    lineHeight: 20px
  label-md:
    fontFamily: Inter
    fontSize: 13.5px
    fontWeight: '500'
    lineHeight: 18px
  label-sm:
    fontFamily: Inter
    fontSize: 12.5px
    fontWeight: '500'
    lineHeight: 16px
rounded:
  sm: 0.25rem
  DEFAULT: 0.5rem
  md: 0.75rem
  lg: 1rem
  xl: 1.5rem
  full: 9999px
spacing:
  gutter: 1.125rem
  margin: 1.125rem
  margin-desktop: 2.5rem
  space-xs: 0.25rem
  space-sm: 0.5rem
  space-md: 1.125rem
  space-lg: 1.375rem
  space-xl: 2.5rem
---

## Brand & Style

This design system is built for a voice-first shop assistant used by Indian kirana owners. The target audience consists of busy shopkeepers who need to complete tasks quickly on a phone, often in noisy or hurried environments. The UI must feel calm, warm, approachable, and trustworthy—evoking the familiarity of a neighbourhood counter rather than cold enterprise software.

The visual style combines **Minimalism** with **Tactile** warmth:
- **One thing per screen:** Generous whitespace and clear visual hierarchy ensure a shopkeeper in a hurry sees one obvious action at a time.
- **Warm, tactile surfaces:** Warm-white paper backgrounds, crisp white cards, and subtle hairline borders replace cold clinical greys.
- **Plain, inclusive language:** Short labels without jargon, with first-class support for Devanagari and other Indic scripts alongside Latin.
- **Visible trust:** Privacy facts, consent, and system status are presented upfront, never buried, and status is always paired with an icon or text rather than colour alone.

## Colors

The design system defaults to **light mode**, anchored by a warm paper canvas (`#FBFAF7`), pure white elevated surfaces (`#FFFFFF`), and soft sunken wells (`#F4F2EC`).

- **Primary (`#0B5D4F`):** Deep tea green is reserved strictly for primary actions, active selections, and focus rings (`#0F7461` at 16% opacity). Lighter tints (`#E3F1ED`, `#F1F8F6`) support soft buttons and informational callouts.
- **Secondary (`#E9A23B`):** Marigold is used sparingly—limited to one highlight per screen, such as the live wake word or a primary save prompt, paired with `#FCF1DC` for subtle callout backgrounds.
- **Neutrals & Ink:** High-contrast ink (`#1A1D1B`) ensures a 16:1 contrast ratio on the canvas, while secondary (`#5B615D`) and muted (`#8D928E`) inks maintain legibility. Borders use `#ECE9E1` for hairlines and `#DDD9CE` for stronger dividers.
- **Semantic Status:** Success (`#1E8A4C` / `#E5F4EB`), Warning (`#A56608` / `#FCF1DC`), and Error (`#C0392B` / `#FBEAE7`) must always be paired with an icon or text label.

## Typography

**Plus Jakarta Sans** (700/800) drives display and heading levels with tight `-0.02em` tracking and a compact `1.1` line height for confident, approachable titles. **Inter** (400/500/600) handles all body copy, form inputs, and UI labels with a comfortable `1.5` line height.

- **Indic Script Support:** Include **Hind** in the font fallback stack so Devanagari and other Indic scripts render with balanced weight and proportion alongside Latin characters.
- **Input Sizing:** All text inputs must use `16px` (`body-lg`) to prevent automatic viewport zooming on iOS devices.

## Layout & Spacing

The layout follows a **phone-first fluid grid** built on a `4px` base unit, prioritizing generous touch targets (minimum `44px`, with most controls between `48px` and `54px`).

- **Phone (`< 860px`):** Single-column layout with `18px` (`1.125rem`) page margins. Settings screens use a horizontally scrolling section pill bar pinned beneath a sticky header.
- **Desktop (`>= 860px`):** Page margins expand to `40px` (`2.5rem`). Authentication screens split 50/50 with a brand panel on the left and the form on the right. Settings screens transition to a sticky left section navigation paired with a content column capped at `820px` max width.
- **Component Rhythm:** Form fields are separated by `18px` (`space-md`) gaps, and settings panels use `22px` (`space-lg`) internal padding.

## Elevation & Depth

Hierarchy relies on **tonal layers**, **hairline borders**, and **subtle ambient shadows** rather than heavy drop shadows.

- **Tonal & Border Separation:** Cards and inputs sit on pure white (`#FFFFFF`) against the warm paper canvas (`#FBFAF7`), framed by `1px` `#ECE9E1` hairline borders. Recessed tracks and wells use `#F4F2EC`.
- **Ambient Shadows:** Standard cards use a barely perceptible dual-layer shadow (`0 1px 2px rgba(26,29,27,0.04), 0 2px 8px rgba(26,29,27,0.04)`). Larger, softer shadows are reserved exclusively for floating elements such as the bottom Save bar and Toast notifications.
- **Focus & Motion:** Keyboard focus is always visible using a `0 0 0 4px rgba(15,116,97,0.16)` ring paired with a tea-green border. Interactive states transition in `150ms`, while the floating Save bar animates in `250ms`.

## Shapes

The design system uses a **rounded** shape language that feels friendly and tactile without losing structural clarity:
- **Small elements (badges, icon tiles):** `10px` radius.
- **Inputs & Buttons:** `14px` radius.
- **Cards:** `20px` radius.
- **Panels:** `28px` radius.
- **Pills (chips, segmented controls, toasts):** Full pill (`9999px`) radius.

## Components

- **Buttons:** `48px` height (`54px` full-width for primary authentication CTAs) with `14px` radius. Variants include **Primary** (filled tea green `#0B5D4F`, white text), **Soft** (`#E3F1ED` fill, tea-green text), **Ghost** (outlined `#DDD9CE`), and **Danger** (outlined `#C0392B`).
- **Input Fields:** `52px` height, `1.5px` border, `14px` radius, and `16px` text. Supports leading icons or a `+91` mobile prefix, inline error messages below, and a show/hide toggle for passwords.
- **Chips & Segmented Controls:** Pill-shaped. Segmented controls place a crisp white active pill inside a sunken `#F4F2EC` track.
- **Cards & Panels:** Panels group related settings using an icon tile, title, and one-line description above the content. **Voice cards** act as a `radiogroup` where clicking anywhere on the card selects the voice, while the embedded play button only previews audio.
- **Checkboxes & Radio Buttons:** Minimum `44px` touch target area with clear tea-green active states.
- **Phrase Card:** A dark ink (`#1A1D1B`) card displaying the live wake phrase with the shopkeeper's chosen name highlighted in marigold (`#E9A23B`) and a gentle waveform that respects `prefers-reduced-motion`.
- **Save Bar & Toast:** Edits are batched behind a floating dark Save bar (Discard / Save changes) that appears only when dirty. Toasts render as dark pills centred at the bottom with `aria-live="polite"`.
- **Avatar Uploader & Callouts:** The avatar uploader features a dashed drop zone, `84px` circular preview, and Upload / Take photo / Remove actions. Callouts use tea-green tints for information and marigold tints for beta or caution notices.