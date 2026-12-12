# ResolveOps visual system

## Direction

ResolveOps is a compact procurement operations console informed by financial audit working papers.
The interface should feel reviewed, traceable and calm under pressure—not futuristic or decorative.

## Tokens

- Canvas: warm paper `#f4f1ea`; primary surface `#fffdf8`; secondary surface `#e8edf0`.
- Navigation: deep navy `#102a36`; selected navy `#183f4d`.
- Action: teal `#00796b`; action hover `#005f55`; focus `#f2a65a`.
- Text: ink `#172126`; secondary `#526168`; border `#c6ced0`.
- Semantic colors are reserved for state: amber pending, red error, green completed, blue running.
- Typeface: system sans for interface and headings; system mono only for run IDs and measurements.
- Radius: 6 px controls, 10 px panels; shadows are rare and soft. Density uses a 4 px spacing base.

## Composition

A navy top bar names the product and synthetic-data boundary. The desktop workspace uses a narrow
case queue beside a flexible investigation column. Records, timeline, findings, proposal and audit
history are ordered by task rather than placed in equal dashboard cards. At narrow widths, the
queue becomes a horizontal selector and all work regions stack in reading order.

## Signature move

The persisted event sequence is drawn as an “evidence chain”: a vertical rule joins factual run
events, and each validated step receives a compact status stamp. Motion is limited to a short
state-change reveal and is disabled by `prefers-reduced-motion`.

## Controls and states

Use standard buttons, disclosure elements and semantic tables. Every action has hover, focus,
disabled and busy treatment. Loading uses skeleton blocks; errors name the recovery; cancelled,
rejected, awaiting approval and completed states always include text, never color alone.

## Accessibility and responsive rules

Maintain WCAG AA contrast, one `h1`, ordered heading levels, a skip link, visible focus, an
`aria-live` status region and keyboard-operable controls. Wide record tables scroll within their
region. Verify at 320, 768, 1024 and 1440 px.
