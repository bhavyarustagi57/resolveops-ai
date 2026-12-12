# ResolveOps AI frontend design system

**Introduced:** Phase 4 Part 1  
**Product:** ResolveOps AI: An Agentic AI Platform for Intelligent Procurement Exception
Management and Resolution

## Product character

The interface is a light-mode procurement operations product, not a chatbot. It prioritizes exact
financial data, evidence state and human authorization. The visual hierarchy separates source
records, model-supported recommendations and consequential actions so that a reviewer can tell
which layer owns each claim.

## Foundations

Reusable CSS custom properties in `frontend/src/styles.css` define the system:

| Token | Value | Use |
| --- | --- | --- |
| Navy | `#122238` | Branded navigation and high-trust surfaces |
| Action blue | `#2563EB` | Primary controls, active navigation and timeline markers |
| Canvas | `#F5F7FA` | Application background |
| Card | `#FFFFFF` | Content surfaces |
| Primary text | `#142238` | Headings and business data |
| Secondary text | `#64748B` | Metadata and explanatory copy |
| Border | `#E2E8F0` | Tables and card separation |
| Success | `#15803D` | Completed and executed states |
| Warning | `#A54B0B` | Cancellation, rejection and evidence warnings |
| Critical | `#B91C1C` | Failed, expired and destructive controls |

Spacing uses a compact four-pixel-derived rhythm. Cards use a consistent 10-pixel radius, subtle
border and low-elevation shadow. Headings remain deliberately modest; financial values use
tabular numerals and Indian currency grouping.

## Shared interaction patterns

- `Icon` provides one consistent outline SVG system for navigation, activity, search, security
  and disclosure affordances without adding a dependency.
- Status badges pair color with readable text and never rely on color alone.
- `ConfirmDialog` is an accessible modal for approval, rejection and execution. It focuses the
  safe cancel control, supports Escape and names its title and description.
- Primary, secondary and danger buttons have consistent size, focus and disabled states.
- Empty states name the current condition and next safe step. Failed decisions do not expose a
  generic retry that could be confused with starting a new investigation.
- Tables use semantic headers and a contained horizontal scroll area when their business columns
  cannot fit. The page itself does not overflow horizontally.

## Financial and risk language

- Currency is formatted through `Intl.NumberFormat("en-IN")`, for example `₹5,00,000`.
- `null` amount is “Exposure unknown”; it is never displayed as zero.
- Quantity and price findings remain separate components. A proposal-backed combined exposure is
  labeled as the overall total and is not added to the components again.
- A bank-fingerprint mismatch is “Unquantified banking risk.” A zero reconciliation discrepancy
  is explicitly not described as zero banking risk.
- Provider usage shows a complete reported total, a known partial subtotal, or unavailable and
  incomplete. Unknown provider usage is never rendered as confirmed zero.

## Responsive and accessible behavior

The layout has desktop, tablet and narrow-phone adaptations at 1180, 960, 720 and 480 pixels. The
decision rail becomes a two-column tablet region and then a single-column region. Navigation
becomes a compact horizontal bar. Wide record tables scroll inside their own region.

The implementation retains the skip link, semantic landmarks, labeled search/filter inputs,
visible keyboard focus, polite status announcements, accessible dialogs and reduced-motion
support. A 668-pixel live browser check confirmed document width equals viewport width. The live
accessibility tree exposed named navigation, headings, metrics, tables, expandable evidence and
timeline details.

No dark-mode toggle, decorative AI art, fake progress, excessive animation or marketing-only
surface was added.
