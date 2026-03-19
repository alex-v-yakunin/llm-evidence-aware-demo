import { Component, type ErrorInfo, type ReactNode } from "react";

interface Props {
  children: ReactNode;
  fallback?: ReactNode;
}

interface State {
  error: Error | null;
}

export default class ErrorBoundary extends Component<Props, State> {
  state: State = { error: null };

  static getDerivedStateFromError(error: Error): State {
    return { error };
  }

  componentDidCatch(error: Error, info: ErrorInfo) {
    console.error("[ErrorBoundary] Render error:", error, info.componentStack);
  }

  handleReset = () => this.setState({ error: null });

  render() {
    const { error } = this.state;
    if (error) {
      return (
        this.props.fallback ?? (
          <div className="flex flex-col items-center justify-center min-h-[400px] gap-4 p-8">
            <div className="w-full max-w-2xl rounded-lg border border-demo-accent-red/40 bg-demo-accent-red/5 p-6 space-y-4">
              <div className="flex items-center gap-3">
                <span className="text-demo-accent-red text-xl">⚠</span>
                <h2 className="text-demo-lg font-bold text-demo-accent-red">
                  Render Error
                </h2>
              </div>
              <p className="text-demo-sm text-demo-text font-mono bg-demo-bg/60 rounded p-3 whitespace-pre-wrap break-words">
                {error.message}
              </p>
              {error.stack && (
                <details className="text-xs text-demo-text-muted">
                  <summary className="cursor-pointer hover:text-demo-text">
                    Stack trace
                  </summary>
                  <pre className="mt-2 overflow-auto bg-demo-bg/60 rounded p-3 text-[11px] leading-relaxed">
                    {error.stack}
                  </pre>
                </details>
              )}
              <button
                onClick={this.handleReset}
                className="px-4 py-2 rounded bg-demo-accent/20 text-demo-accent border border-demo-accent/40 text-demo-sm hover:bg-demo-accent/30 transition-colors"
              >
                Reset
              </button>
            </div>
          </div>
        )
      );
    }
    return this.props.children;
  }
}
