import { Component, type ReactNode } from "react";

interface Props {
  label: string;
  children: ReactNode;
}

interface State {
  message: string | null;
}

/** Keeps the rest of the desk alive if the pit map throws. */
export class ErrorBoundary extends Component<Props, State> {
  state: State = { message: null };

  static getDerivedStateFromError(error: unknown): State {
    const message = error instanceof Error ? error.message : "Something broke in this panel.";
    return { message };
  }

  render() {
    if (this.state.message) {
      return (
        <section className="panel" aria-label={this.props.label}>
          <p className="banner warn" role="alert">
            {this.props.label} hit a snag: {this.state.message}. Refresh the page.
          </p>
          <button className="button" type="button" onClick={() => this.setState({ message: null })}>
            Try again
          </button>
        </section>
      );
    }
    return this.props.children;
  }
}
