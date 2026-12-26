import { Component, type ErrorInfo, type ReactNode } from "react";

interface Props {
  children: ReactNode;
}
interface State {
  error: Error | null;
}

/**
 * Catches a render-time crash in its subtree and shows a recoverable fallback
 * instead of letting React unmount the whole app (the blank screen). Wraps the
 * app in App.tsx.
 *
 * Scope (React's contract): it catches errors thrown during **render / lifecycle**
 * of its descendants — the UI shell, screens, and detail panels. It does NOT catch
 * errors in event handlers, async code, or the canvas requestAnimationFrame + fixed
 * -timestep sim loops in useBattleEngine (those run in refs/callbacks, outside the
 * render path). Those are pure, deterministic engine code and the least likely to
 * throw; this boundary is the safety net for the React UI around them.
 *
 * Styling is inline and in plain system type: a dark iron plate like the menus',
 * but nothing of the pixel kit's, which may be the very thing that failed.
 */
export class ErrorBoundary extends Component<Props, State> {
  state: State = { error: null };

  static getDerivedStateFromError(error: Error): State {
    return { error };
  }

  componentDidCatch(error: Error, info: ErrorInfo): void {
    // Surface it for debugging; the fallback keeps the app recoverable.
    // eslint-disable-next-line no-console
    console.error("[ErrorBoundary] render crash:", error, info.componentStack);
  }

  render(): ReactNode {
    const { error } = this.state;
    if (!error) return this.props.children;

    return (
      <div
        role="alert"
        style={{
          minHeight: "100vh",
          boxSizing: "border-box",
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          padding: "1.5rem",
          background: "#08080c",
        }}
      >
        <div
          style={{
            maxWidth: "24rem",
            padding: "1.75rem 1.5rem",
            textAlign: "center",
            color: "#d9c9a3",
            background: "#1c2333",
            border: "2px solid #0b0b10",
            // The menus' iron frame: a light line, a dark one, no soft edges.
            boxShadow: "inset 2px 2px 0 #56617a, inset -2px -2px 0 #0f1420, 0 0 0 2px #3c465c, 0 0 0 4px #0b0b10",
          }}
        >
          <h1 style={{ margin: "0 0 0.75rem", font: "700 1.25rem/1.2 ui-monospace, Consolas, monospace", color: "#f0bf4c" }}>
            Something went wrong
          </h1>
          <p style={{ margin: "0 0 1.25rem", font: "400 0.9rem/1.5 ui-monospace, Consolas, monospace" }}>
            The arena hit an unexpected snag. Your collection is saved — reloading
            should get you back in.
          </p>
          <button
            type="button"
            onClick={() => window.location.reload()}
            style={{
              padding: "0.6rem 1.6rem",
              font: "700 1rem/1 ui-monospace, Consolas, monospace",
              cursor: "pointer",
              borderRadius: 0,
              color: "#14100a",
              background: "#d79a2b",
              border: "2px solid #0b0b10",
              boxShadow: "inset 2px 2px 0 #ffd978, inset -2px -2px 0 #8a5c18",
            }}
          >
            Reload
          </button>
        </div>
      </div>
    );
  }
}
