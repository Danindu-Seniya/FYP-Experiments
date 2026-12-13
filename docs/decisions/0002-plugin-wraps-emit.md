# 0002: The plugin wraps rrweb's emit and holds whole movements

Date: 14 Dec 2026. Status: accepted.

## Context

rrweb offers `hooks` (observe only), `plugins` (add events) and `emit` (where
events leave the recorder). Re-synthesis needs a movement's end point before it
can draw the path, so positions cannot be rewritten one by one as they arrive.

## Decision

`createCursorPrivacy().wrap(emit)` sits between rrweb and the upload code. It
holds mouse-move events, and every event that arrives while they are held, until
the movement ends (mouse-down, 300 ms pause, or 5 s). It then filters the
positions and packs them back into the *same* rrweb events, with the same
timestamps. Each new position gets the node id of the nearest original position.

## Consequences

* Works with any rrweb setup and needs no change to rrweb or to the replayer.
* Event order, timestamps and batching are unchanged, so they reveal nothing new.
* Upload is delayed by at most one movement (usually under 1 s, 5 s cap).
  Call `flush()` on `pagehide`.
* Node ids along the regenerated path are approximate: hover analytics on
  elements crossed mid-movement may change. Click targets are exact.
* Drag and touch events pass through unfiltered for now.
