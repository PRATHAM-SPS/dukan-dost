# DukaanDost design system: "Chai" (v1)

A light, minimal, phone-first design language for a voice-first shop assistant used by Indian kirana owners.
It is a fresh system. It deliberately shares no colours, tokens or components with the previous dashboard.

## 1. Principles
1. **One thing per screen.** A shopkeeper in a hurry sees one clear action.
2. **Big, calm, warm.** Large touch targets (min 48px), generous whitespace, warm-white paper instead of cold grey.
3. **Say it plainly.** Short labels, no jargon. Devanagari and other Indic scripts must look as good as Latin.
4. **Trust is visible.** Privacy facts and consent are shown, not buried.
5. **Never colour alone.** Status always pairs colour with an icon or text.

## 2. Colour
| Role | Token | Hex |
|---|---|---|
| Page background | canvas | `#FBFAF7` |
| Cards, inputs | surface | `#FFFFFF` |
| Wells, tracks | sunken | `#F4F2EC` |
| Borders | hairline / strong | `#ECE9E1` / `#DDD9CE` |
| Text | ink-900 / 600 / 400 | `#1A1D1B` / `#5B615D` / `#8D928E` |
| Brand (tea green) | tea-700 / 600 / 100 / 50 | `#0B5D4F` / `#0F7461` / `#E3F1ED` / `#F1F8F6` |
| Accent (marigold, sparing) | gold-500 / 100 | `#E9A23B` / `#FCF1DC` |
| Success | ok / bg | `#1E8A4C` / `#E5F4EB` |
| Warning | warn / bg | `#A56608` / `#FCF1DC` |
| Error | bad / bg | `#C0392B` / `#FBEAE7` |

Contrast: ink-900 on canvas 16:1, white on tea-700 8.6:1, ink-600 on white 6.3:1 (all pass WCAG AA).
Use tea green for primary actions and selection only. Use marigold for one highlight per screen (e.g. wake word, save).

## 3. Typography
- Display and headings: **Plus Jakarta Sans** 700/800, tracking -0.02em.
- Body and UI: **Inter** 400/500/600. Fallback for Indic scripts: **Hind**.
- Scale: 30/22/18/16/15/13.5/12.5. Inputs are 16px (prevents iOS zoom). Line height 1.5 body, 1.1 display.

## 4. Shape, depth, spacing
- Radius: 10 (small) · 14 (inputs, buttons) · 20 (cards) · 28 (panels) · pill (chips, segmented controls).
- Shadow: `0 1px 2px rgba(26,29,27,.04), 0 2px 8px rgba(26,29,27,.04)` for cards; a larger soft shadow for floating bars only.
- Focus ring: `0 0 0 4px rgba(15,116,97,.16)` plus a tea border. Always visible.
- Spacing: 4px grid. Form gap 18, panel padding 22, page padding 18 (phone) / 40 (desktop).

## 5. Components
- **Input**: 52px, 1.5px border, leading icon or `+91` prefix, inline error text below, show/hide on passwords.
- **Button**: primary (filled tea), soft (tea-100), ghost (outlined), danger (outlined red). 48px; 54px full-width for the main CTA on auth screens.
- **Avatar uploader**: dashed drop zone, 84px circular preview, Upload / Take photo / Remove.
- **Panel**: icon tile + title + one-line description, then content. Used for every settings group.
- **Segmented control**: sunken track, white active pill.
- **Voice card**: play button, name, gender and style, radio. Whole card selects; play button only previews.
- **Phrase card**: dark ink card showing the live wake phrase with a marigold name and a gentle waveform.
- **Save bar**: floating dark bar that appears only when something changed (Discard / Save changes).
- **Callout**: tea (info) or gold (beta / caution).
- **Toast**: dark pill, bottom centre, `aria-live="polite"`.

## 6. Layout
- Phone (<860px): single column. Settings uses a horizontally scrolling section pill bar under a sticky header.
- Desktop (≥860px): auth screens split 50/50 (brand panel left, form right). Settings gets a sticky left section nav and a content column of max 820px.

## 7. Screens
### Login
Logo, "Welcome back", mobile number (+91), password (show/hide, "Forgot?"), keep-me-logged-in, **Log in**, link to Register.
### Register as shop owner
Profile picture (optional upload / camera), **Owner name**, **Shop name**, **Mobile number** (login ID), **Create password** (needed for the phone + password login), terms checkbox, **Create my shop**.
### Settings (redesigned)
Hero summary, then panels: **Shop & profile** · **Language** · **Wake phrase** (live preview, check phrase, mic test) · **Voice** (card picker with preview and filter) · **Privacy & your face** (photo, camera/upload/remove, privacy facts) · **About** (+ Log out). Edits are batched behind a floating Save bar instead of one Save button per card.

## 8. Motion and accessibility
- 150ms transitions on hover, focus and selection; 250ms for the save bar. Waveform respects `prefers-reduced-motion`.
- All controls are keyboard reachable; voice cards are a `radiogroup`; status text uses `aria-live`.
- Minimum touch target 44px (most are 48 to 54px).

## 9. Copy tone
Friendly and brief. "Welcome back", "Create my shop", "Saved. Applies from the next Start counter."
